from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import CustomUserSerializer, UserBasicSerializer
from django.shortcuts import get_object_or_404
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
from api.permissions import HasPermission

bulk_default_password = settings.USER_PASSWORD


# Create your views here.
# class UsersView(APIView):
#     authentication_classes = [JWTAuthentication]
#     permission_classes = [IsAuthenticated]
#
#     def get(self, request):
#         users = CustomUser.objects.all()
#         serializer = CustomUserSerializer(users, many=True)
#         return ApiResponse.success(
#             data=serializer.data,
#             message='Users Retrieved Successfully'
#         )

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
        # return CustomUser.objects.all()
        # queryset = CustomUser.objects.all()
        if self.request.user.role in ['admin', 'moderator']:
            queryset = CustomUser.objects.all()
        else:
            if self.request.user.school_id:
                queryset = CustomUser.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = CustomUser.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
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

    # def post(self, request):
    #     try:
    #         # request.data.creator_id = request.user.id
    #         # serializer = CustomUserSerializer(data=request.data)
    #         data = request.data.copy()  # Make a mutable copy of the data
    #         data['creator_id'] = request.user.id  # Set creator_id from logged-in user
    #         data['password'] = "12345678"  # Set a default password
    #         serializer = CustomUserSerializer(data=data)
    #         if serializer.is_valid():
    #             serializer.save()
    #             return ApiResponse.success(
    #                 data=serializer.data,
    #                 message='User Created Successfully',
    #                 http_status=status.HTTP_201_CREATED
    #             )
    #         return ApiResponse.error(http_data=serializer.errors)
    #     except Exception as error:
    #         return ApiResponse.error(
    #             error=f'Error creating user: {str(error)}',
    #             http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
    #         )

    def post(self, request):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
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
            default_password = Utils.generate_random_password()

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
                Utils.send_password_email(user, default_password)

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

    # def get(self, request, user_id):
    #     user = get_object_or_404(CustomUser, id=user_id)
    #     serializer = CustomUserSerializer(user)
    #     return Response({
    #         'status': True,
    #         'message': 'User Retrieved Successfully',
    #         'data': serializer.data
    #     }, status=status.HTTP_200_OK)

    # def get(self, request, user_id):
    #     try:
    #         # Validate ULID string format
    #         print(user_id)
    #         ulid_obj = ULID.from_str(user_id)
    #         user = get_object_or_404(CustomUser, id=str(ulid_obj))
    #         serializer = CustomUserSerializer(user)
    #         return Response({
    #             'status': True,
    #             'message': 'User Retrieved Successfully',
    #             'data': serializer.data
    #         }, status=status.HTTP_200_OK)
    #     except ValueError:
    #         return Response({
    #             'status': False,
    #             'message': 'Invalid ULID format'
    #         }, status=status.HTTP_400_BAD_REQUEST)

    def get(self, request, user_id):
        try:
            ulid_obj = ULID.from_str(user_id.upper())
            user = CustomUser.objects.get(id=str(ulid_obj))
            if not user:
                return ApiResponse.error(
                    error='User Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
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
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(user_id.upper())
            user = CustomUser.objects.get(id=str(ulid_obj))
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
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(user_id.upper())
            user = CustomUser.objects.get(id=str(ulid_obj))
            user.delete()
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
                        saved_result.set_password(bulk_default_password)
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
                                creator_id=request.user.id,
                                title='Welcome to the System',
                                content=f'Your account has been created. Your default password is: {bulk_default_password}',
                                type='success',
                                users=[str(saved_result.id)],  # Store user ID as a string
                            )

                            # Send welcome email with password
                            # Utils.send_password_email(user, 'bulk_default_password')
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