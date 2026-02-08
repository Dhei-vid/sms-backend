from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import CustomUserSerializer, UserBasicSerializer
from ulid import ULID
from .models import CustomUser
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from api.helpers import Utils, Authorization
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from stakeholders.models import Stakeholder
from notifications.models import Notification
from wallets.models import Wallet
from django.conf import settings
from stakeholders.serializers import AdmissionSerializer, StakeholderBasicSerializer, StakeholderRelationSerializer
from attachments.serializers import AttachmentBasicSerializer
from attachments.models import Attachment
from rest_framework.parsers import MultiPartParser, FormParser

bulk_default_password = settings.USER_PASSWORD
app_env = settings.APP_ENVIRONMENT


class UsersView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    # permission_classes = [IsAuthenticated, HasPermission]
    serializer_class = CustomUserSerializer
    pagination_class = CustomPagination

    def perform_create(self, serializer):
        serializer.save(
            creator=self.request.user,
            updated_by=self.request.user
        )

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = CustomUser.objects.all()
        else:
            if self.request.user.school_id:
                queryset = CustomUser.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = CustomUser.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Users Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Users Retrieved Successfully'
        )

    def post(self, request):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            data = request.data.copy()  # Make a mutable copy of the data
            data['creator_id'] = request.user.id  # Set creator_id from logged-in user
            school_id = data['school_id'] if 'school_id' in data else None

            # Remove password from data before serializer validation
            # default_password = bulk_default_password

            # Generate random password
            default_password = data.get('password') or Utils.generate_random_password()

            serializer = UserBasicSerializer(data=data)
            if serializer.is_valid():
                # Create user instance but don't save password yet
                if school_id:
                    found_school = School.objects.filter(id=school_id).first()
                    if not found_school:
                        return ApiResponse.error(
                            error='School does not exist',
                            http_status=status.HTTP_400_BAD_REQUEST
                        )
                    user = serializer.save(
                        creator_id=request.user.id,  # Set creator directly here
                        school_id=school_id
                    )
                    if data['role'] == 'student' or data['role'] == 'parent' or data['role'] == 'teacher' or data['role'] == 'staff' or data['role'] == 'vendor':
                        Stakeholder.objects.create(
                            user_id=user.id,
                            creator_id=request.user.id,
                            school_id=school_id,
                            type=data['role'],
                            status='active',
                        )

                        Wallet.objects.create(
                            creator_id=request.user.id,
                            user_id=user.id,
                            school_id=school_id,
                            currency='NGN',
                        )
                else:
                    user = serializer.save(
                        creator_id=request.user.id,  # Set creator directly here
                    )

                    Wallet.objects.create(
                        creator_id=request.user.id,
                        user_id=user.id,
                        currency='NGN',
                    )

                # Set and hash password properly
                user.set_password(default_password)
                user.save()

                # Send notification to user
                Notification.objects.create(
                    creator_id=request.user.id,
                    title='Welcome to the System',
                    content=f'Your account has been created. Your default password is: {default_password}',
                    type='success',
                    users=[str(user.id)],  # Store user ID as a string
                )

                # Send welcome email with password
                # Utils.send_password_email(user, default_password)

                # Add default password to response
                response_data = serializer.data
                response_data['default_password'] = default_password

                return ApiResponse.success(
                    data=response_data,
                    message='User Created Successfully. Please change password on first login.',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating user: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class UserDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        try:
            ulid_obj = ULID.from_str(user_id.upper())
            user = CustomUser.objects.get(id=str(ulid_obj))
            if not user:
                return ApiResponse.error(
                    error='User Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            if user.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='User already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            serializer = CustomUserSerializer(user)
            return ApiResponse.success(
                data=serializer.data,
                message='User Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='User Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving user: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, user_id):
        if request.user.role not in ['admin', 'moderator'] and request.user.id != user_id:
            return ApiResponse.error(
                error='You do not have permission to update this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )

        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(user_id.upper())
            user = CustomUser.objects.get(id=str(ulid_obj))
            if user.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='User already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()  # Make a mutable copy of the data
            school_id = data['school_id'] if 'school_id' in data else None
            serializer = UserBasicSerializer(user, data=data, partial=True)
            # request.data.updated_by_id = request.user.id
            # serializer = CustomUserSerializer(user, data=request.data, partial=True)
            if serializer.is_valid():
                if school_id:
                    found_school = School.objects.filter(id=school_id).first()
                    if not found_school:
                        return ApiResponse.error(
                            error='School does not exist',
                            http_status=status.HTTP_400_BAD_REQUEST
                        )
                    serializer.save(updated_by_id=request.user.id, school_id=school_id)  # Set updated_by
                else:
                    serializer.save(updated_by_id=request.user.id)  # Set updated_by

                return ApiResponse.success(
                    data=serializer.data,
                    message='User Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='User Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating user: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, user_id):
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(user_id.upper())
            user = CustomUser.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                user.delete()
            else:
                if user.is_deleted and user:
                    return ApiResponse.error(
                        error='User already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                user.soft_delete()
            return ApiResponse.success(
                message='User Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='User Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting user: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BulkUsersAddView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data.copy()
        users = data.get('users')
        school_id = data.get('school_id')
        successful_results = []
        default_password = data.get('password') or bulk_default_password

        if not users:
            return ApiResponse.error(
                http_status=status.HTTP_400_BAD_REQUEST,
                error='No users provided'
            )
        # print(f'Received {len(users)} users for recording')

        for user in users:
            try:
                # print(f'Recording user: {record}')
                found_user = CustomUser.objects.filter(email=user['email']).first()
                if found_user:
                    serializer = UserBasicSerializer(found_user, data=user, partial=True)
                    if serializer.is_valid():
                        found_school = School.objects.filter(id=school_id).first()
                        if found_school:
                            saved_result = serializer.save(updated_by_id=request.user.id, school_id=found_school.id)
                            if not Stakeholder.objects.filter(user_id=saved_result.id).exists():
                                Stakeholder.objects.create(
                                    user_id=saved_result.id,
                                    creator_id=request.user.id,
                                    school_id=found_school.id,
                                    type=user['role'],
                                    status='active',
                                )
                            if not Wallet.objects.filter(user_id=saved_result.id, school_id=found_school.id).exists():
                                Wallet.objects.create(
                                    creator_id=request.user.id,
                                    user_id=saved_result.id,
                                    school_id=found_school.id,
                                    currency='NGN',
                                )
                        else:
                            saved_result = serializer.save(updated_by_id=request.user.id)
                        # print(f'User updated: {saved_result}')
                        successful_results.append(serializer.data)
                    else:
                        print(f'Update serializer errors: {serializer.errors}')
                else:
                    record = user
                    found_school = School.objects.filter(id=school_id).first()
                    serializer = UserBasicSerializer(data=record)
                    if serializer.is_valid():
                        saved_result = serializer.save(creator_id=request.user.id)
                        # Set and hash password properly
                        saved_result.set_password(default_password)
                        if found_school:
                            saved_result.school_id = found_school.id
                        saved_result.save()
                        # print(f'User saved: {saved_result}')
                        successful_results.append(serializer.data)
                        if user['role'] == 'student' or user['role'] == 'parent' or user['role'] == 'teacher' or user[
                            'role'] == 'staff' or user['role'] == 'vendor':
                            if found_school:
                                Stakeholder.objects.create(
                                    user_id=saved_result.id,
                                    creator_id=request.user.id,
                                    school_id=found_school.id,
                                    type=user['role'],
                                    status='active',
                                )

                                Wallet.objects.create(
                                    creator_id=request.user.id,
                                    user_id=saved_result.id,
                                    school_id=found_school.id,
                                    currency='NGN',
                                )
                        else:
                            Wallet.objects.create(
                                creator_id=request.user.id,
                                user_id=saved_result.id,
                                currency='NGN',
                            )

                            # Send notification to user
                            Notification.objects.create(
                                creator_id=saved_result.id,
                                updated_by_id=request.user.id,
                                title='Welcome to the System',
                                content=f'Your account has been created. Your default password is: {default_password}',
                                type='success',
                                users=[str(saved_result.id)],  # Store user ID as a string
                            )

                            # Send welcome email with password
                            # Utils.send_password_email(user, 'default_password')
                    else:
                        print(f'Create serializer errors: {serializer.errors}')
            except Exception as e:
                print(f'User result error: {str(e)}')

        # print(f'Successfully recorded {len(successful_results)} users out of {len(users)} attempts')
        return ApiResponse.success(
            data=successful_results,
            message='Users recorded successfully',
            http_status=status.HTTP_201_CREATED
        )


class AdmissionRegisterView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        data = request.data.copy()
        data['school_id'] = data.get('school_id') or request.user.school_id
        default_password = data.get('password') or bulk_default_password
        found_stakeholder = None
        state = 'create'
        
        # Handle permissions field - COMMENTED OUT
        # import json
        # if 'permissions' in data:
        #     try:
        #         perm_value = data['permissions']
        #         if app_env == 'development':
        #             print(f'Raw permissions value: {perm_value}, type: {type(perm_value)}')
        #         
        #         # Handle FormData - it might send as string "[]" or as list containing "[]"
        #         if isinstance(perm_value, str):
        #             # Try to parse JSON string
        #             if perm_value.strip() == '[]' or perm_value.strip() == '':
        #                 data['permissions'] = []
        #             else:
        #                 parsed = json.loads(perm_value)
        #                 if isinstance(parsed, list):
        #                     # Validate each item is a string and filter out empty/None values
        #                     data['permissions'] = [str(p).strip() for p in parsed if p and str(p).strip() and isinstance(p, (str, int, float))]
        #                 else:
        #                     data['permissions'] = []
        #         elif isinstance(perm_value, list):
        #             # Already a list - handle case where it might contain "[]" as a string
        #             cleaned_perms = []
        #             for item in perm_value:
        #                 if isinstance(item, str):
        #                     # If item is "[]", skip it (empty array)
        #                     if item.strip() == '[]' or item.strip() == '':
        #                         continue
        #                     # Try to parse if it's a JSON string
        #                     try:
        #                         parsed = json.loads(item)
        #                         if isinstance(parsed, list):
        #                             cleaned_perms.extend([str(p).strip() for p in parsed if p and str(p).strip()])
        #                         else:
        #                             cleaned_perms.append(str(item).strip())
        #                     except (json.JSONDecodeError, ValueError):
        #                         cleaned_perms.append(str(item).strip())
        #                 elif isinstance(item, (str, int, float)):
        #                     cleaned_perms.append(str(item).strip())
        #                 # Skip non-string items like lists, dicts, None, etc.
        #             data['permissions'] = cleaned_perms
        #         elif perm_value is None:
        #             data['permissions'] = []
        #         else:
        #             data['permissions'] = []
        #     except (json.JSONDecodeError, TypeError, ValueError) as e:
        #         if app_env == 'development':
        #             print(f'Error parsing permissions: {e}, value: {data.get("permissions")}')
        #         data['permissions'] = []
        # else:
        #     data['permissions'] = []
        # 
        # # Final validation - ensure permissions is always a list of strings
        # if not isinstance(data.get('permissions'), list):
        #     data['permissions'] = []
        # else:
        #     # Clean up the list - ensure all items are non-empty strings
        #     final_perms = []
        #     for p in data['permissions']:
        #         if isinstance(p, str) and p.strip():
        #             final_perms.append(p.strip())
        #         elif isinstance(p, (int, float)):
        #             final_perms.append(str(p))
        #     data['permissions'] = final_perms
        # 
        # if app_env == 'development':
        #     print(f'Final permissions value: {data.get("permissions")}, type: {type(data.get("permissions"))}')
        
        # Parse documents from FormData format (documents.0.name, documents.0.type, documents.0.file)
        # Django REST Framework's MultiPartParser doesn't automatically parse nested structures
        documents_list = []
        doc_index = 0
        while True:
            name_key = f'documents.{doc_index}.name'
            type_key = f'documents.{doc_index}.type'
            file_key = f'documents.{doc_index}.file'
            
            if name_key in data and type_key in data and file_key in data:
                file_obj = data[file_key]
                # Ensure file is a file-like object (not a string)
                if hasattr(file_obj, 'read') or hasattr(file_obj, 'size'):
                    documents_list.append({
                        'name': str(data[name_key]),
                        'type': str(data[type_key]),
                        'file': file_obj
                    })
                    if app_env == 'development':
                        print(f'Document {doc_index}: name={data[name_key]}, type={data[type_key]}, file={type(file_obj)}')
                else:
                    if app_env == 'development':
                        print(f'Warning: Document {doc_index} file is not a file object: {type(file_obj)}')
                # Remove from data to avoid serializer issues
                del data[name_key]
                del data[type_key]
                del data[file_key]
                doc_index += 1
            else:
                break
        
        # Store documents separately - don't pass to serializer as ListField doesn't handle file uploads well
        # We'll process documents after user/stakeholder creation
        parsed_documents = documents_list.copy() if documents_list else []
        
        # Remove documents from data to avoid serializer validation issues
        # The serializer's ListField validator doesn't work well with file objects from FormData
        if 'documents' in data:
            del data['documents']
        
        # Remove permissions from data to avoid validation errors
        if 'permissions' in data:
            del data['permissions']

        try:
            admission_serializer = AdmissionSerializer(data=data)
            if not admission_serializer.is_valid():
                if app_env == 'development':
                    print(f'Admission Serializer Errors: {admission_serializer.errors}')
                return ApiResponse.error(http_data=admission_serializer.errors)
            
            if admission_serializer.is_valid():
                admission_data = admission_serializer.data
                # Remove permissions from admission_data - will use model default
                if 'permissions' in admission_data:
                    del admission_data['permissions']
                admission_number = admission_data['admission_number']
                admission_data['school_id'] = data['school_id']
                if admission_number:
                    found_stakeholder = Stakeholder.objects.filter(admission_number=admission_data['admission_number']).first()
                if found_stakeholder:
                    found_user = CustomUser.objects.filter(id=found_stakeholder.user_id).first()
                    state = 'update'
                else:
                    found_user = CustomUser.objects.filter(email=admission_data['email']).first()
                if app_env == 'development':
                    print(f'Admission Serializer Passed: {admission_data}')
                if found_user:
                    user_serializer = UserBasicSerializer(found_user, data=admission_data, partial=True)
                else:
                    user_serializer = UserBasicSerializer(data=admission_data)
                if user_serializer.is_valid():
                    if app_env == 'development':
                        print(f'User Serializer Passed: {admission_data}')
                    is_valid, result = Utils.verify_ids(request, admission_data, state=state, school_required=True)
                    if not is_valid:
                        return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                    user_serializer.save(**result)
                    if not found_user:
                        found_user = CustomUser.objects.filter(email=user_serializer.data['email']).first()

                    user_role = admission_data['role']
                    if user_role in dict(Stakeholder.STAKEHOLDER_TYPES):
                        admission_data['type'] = user_serializer.data.get('role')
                        if found_stakeholder:
                            stakeholder_serializer = StakeholderBasicSerializer(found_stakeholder, data=admission_data, partial=True)
                        else:
                            stakeholder_serializer = StakeholderBasicSerializer(data=admission_data)
                        if stakeholder_serializer.is_valid():
                            if app_env == 'development':
                                print(f'Stakeholder Serializer Passed: {admission_data}')
                            if found_user:
                                admission_data['user_id'] = found_user.id
                                found_user.set_password(default_password)
                                found_wallet = Wallet.objects.filter(user_id=found_user.id).first()
                                if not found_wallet:
                                    Wallet.objects.create(
                                        creator_id=request.user.id,
                                        user_id=found_user.id,
                                        currency='NGN',
                                    )
                                    # Utils.send_password_email(user=found_user, password=default_password)
                                title = 'Welcome to the System'
                                found_notification = Notification.objects.filter(title=title, creator_id=found_user.id).first()
                                if not found_notification:
                                    Notification.objects.create(
                                        creator_id=found_user.id,
                                        updated_by_id=request.user.id,
                                        title=title,
                                        content=f'Your account and a wallet has been created. Your default password is: {default_password}',
                                        type='success',
                                        users=[str(found_user.id)],  # Store user ID as a string
                                    )
                            is_valid, result = Utils.verify_ids(request, admission_data, state=state, school_required=True)
                            if not is_valid:
                                return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                            stakeholder_serializer.save(**result)

                            # Process parsed documents (stored separately to avoid serializer issues)
                            documents = parsed_documents
                            if documents and isinstance(documents, list):
                                for document in documents:
                                    found_document = Attachment.objects.filter(user_id=found_user.id, type=document.get('type')).first()
                                    if found_document:
                                        if app_env == 'development':
                                            print(f'Found Document: {found_document}')
                                        # Update existing document
                                        attachment_serializer = AttachmentBasicSerializer(found_document, data=document, partial=True)
                                    else:
                                        # Create new document
                                        attachment_serializer = AttachmentBasicSerializer(data=document)
                                    if attachment_serializer.is_valid():
                                        document['user_id'] = found_user.id
                                        document['creator_id'] = request.user.id
                                        document['updated_by_id'] = request.user.id
                                        is_valid, result = Utils.verify_ids(request, document, state='create' if not found_document else 'update', school_required=False)
                                        if not is_valid:
                                            return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                                        attachment_serializer.save(**result)
                                    else:
                                        if app_env == 'development':
                                            print(f'Attachment Serializer Errors: {attachment_serializer.errors}')
                                        return ApiResponse.error(http_data=attachment_serializer.errors)
                                found_stakeholder = Stakeholder.objects.filter(user_id=found_user.id).first()
                                return ApiResponse.success(
                                    data=StakeholderRelationSerializer(found_stakeholder).data,
                                    message='Records Updated' if state == 'update' else 'Documents Uploaded and Admitted Successful',
                                    http_status=status.HTTP_201_CREATED
                                )
                            else:
                                return ApiResponse.success(
                                    data=admission_data,
                                    message='Admission Initiated Successful',
                                    http_status=status.HTTP_201_CREATED
                                )
                        return ApiResponse.error(http_data=stakeholder_serializer.errors)
                    return ApiResponse.success(
                        data=admission_data,
                        message='Admission Registration Initiated',
                        http_status=status.HTTP_201_CREATED
                    )
                return ApiResponse.error(http_data=user_serializer.errors)
            return ApiResponse.error(http_data=admission_serializer.errors)
        except Exception as error:
            print(f'Admission Error: {str(error)}')
            return ApiResponse.error(
                error=f'Admission Error: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
