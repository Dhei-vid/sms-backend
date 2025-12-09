from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import UserRequestBasicSerializer, UserRequestRelationSerializer, LeavePolicyBasicSerializer, LeavePolicyRelationSerializer
from ulid import ULID
from .models import UserRequest, LeavePolicy
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from api.helpers import Utils


# Create your views here.
class UserRequestsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = UserRequestRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = UserRequest.objects.all()
        else:
            if self.request.user.school_id:
                queryset = UserRequest.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = UserRequest.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='User Requests Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='User Requests Retrieved Successfully'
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
            data = request.data.copy()
            serializer = UserRequestBasicSerializer(data=data)
            if serializer.is_valid():
                data['school_id'] = data.get('school_id', request.user.school_id)
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='User Request Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating user request: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class UserRequestDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, user_request_id):
        try:
            ulid_obj = ULID.from_str(user_request_id.upper())
            user_request = UserRequest.objects.get(id=str(ulid_obj))
            if not user_request:
                return ApiResponse.error(
                    error='User Request Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            if user_request.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='User Request already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            serializer = UserRequestRelationSerializer(user_request)
            return ApiResponse.success(
                data=serializer.data,
                message='User Request Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='User Request Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving user request: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, user_request_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(user_request_id.upper())
            user_request = UserRequest.objects.get(id=str(ulid_obj))
            if user_request.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='User Request already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()
            serializer = UserRequestBasicSerializer(user_request, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='User Request Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='User Request Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating user request: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, user_request_id):
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(user_request_id.upper())
            user_request = UserRequest.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                user_request.delete()
            else:
                if user_request.is_deleted:
                    return ApiResponse.error(
                        error='User Request already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                user_request.soft_delete()
            return ApiResponse.success(
                message='User Request Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='User Request Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting user request: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class LeavePoliciesView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = LeavePolicyRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = LeavePolicy.objects.all()
        else:
            if self.request.user.school_id:
                queryset = LeavePolicy.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = LeavePolicy.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Leave Policies Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Leave Policies Retrieved Successfully'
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
            data = request.data.copy()
            serializer = LeavePolicyBasicSerializer(data=data)
            if serializer.is_valid():
                data['school_id'] = data.get('school_id', request.user.school_id)
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Leave Policy Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating leave policy: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class LeavePolicyDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, leave_policy_id):
        try:
            ulid_obj = ULID.from_str(leave_policy_id.upper())
            leave_policy = LeavePolicy.objects.get(id=str(ulid_obj))
            if not leave_policy:
                return ApiResponse.error(
                    error='Leave Policy Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            if leave_policy.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Leave Policy already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            serializer = LeavePolicyRelationSerializer(leave_policy)
            return ApiResponse.success(
                data=serializer.data,
                message='Leave Policy Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Leave Policy Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving leave policy: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, leave_policy_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(leave_policy_id.upper())
            leave_policy = LeavePolicy.objects.get(id=str(ulid_obj))
            if leave_policy.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Leave Policy already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()
            serializer = LeavePolicyBasicSerializer(leave_policy, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Leave Policy Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Leave Policy Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating leave policy: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, leave_policy_id):
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(leave_policy_id.upper())
            leave_policy = UserRequest.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                leave_policy.delete()
            else:
                if leave_policy.is_deleted:
                    return ApiResponse.error(
                        error='Leave Policy already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                leave_policy.soft_delete()
            return ApiResponse.success(
                message='Leave Policy Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Leave Policy Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting leave policy: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
