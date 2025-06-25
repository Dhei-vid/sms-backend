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
from api.helpers import Utils
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from stakeholders.models import Stakeholder
from notifications.models import Notification
from wallets.models import Wallet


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
    serializer_class = CustomUserSerializer
    pagination_class = CustomPagination

    def perform_create(self, serializer):
        serializer.save(
            creator=self.request.user,
            updated_by=self.request.user
        )

    def get_queryset(self):
        # return CustomUser.objects.all()
        queryset = CustomUser.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data={'data': serializer.data},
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
            data = request.data.copy()  # Make a mutable copy of the data
            data['creator_id'] = request.user.id  # Set creator_id from logged-in user
            school_id = data['school_id'] if 'school_id' in data else None

            # Remove password from data before serializer validation
            # default_password = "Benion@2024"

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
                    type='info',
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
        try:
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




