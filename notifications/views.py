from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import NotificationBasicSerializer, NotificationRelationSerializer
from ulid import ULID
from .models import Notification
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School


# Create your views here.
class NotificationsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = Notification.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Notifications Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Notifications Retrieved Successfully'
        )

    def post(self, request):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            data = request.data.copy()
            serializer = NotificationBasicSerializer(data=data)
            school_id = data['school_id'] if 'school_id' in data else None
            if serializer.is_valid():
                if serializer.is_valid():
                    if school_id:
                        found_school = School.objects.filter(id=school_id).first()
                        if not found_school:
                            return ApiResponse.error(
                                error='School does not exist',
                                http_status=status.HTTP_400_BAD_REQUEST
                            )
                        serializer.save(
                            creator_id=request.user.id,  # Set creator directly here
                            school_id=school_id
                        )
                    else:
                        serializer.save(
                            creator_id=request.user.id,  # Set creator directly here
                        )
                    response_data = serializer.data

                    return ApiResponse.success(
                        data=response_data,
                        message='Notification Created Successfully',
                        http_status=status.HTTP_201_CREATED
                    )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating notification: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class NotificationDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, notification_id):
        try:
            ulid_obj = ULID.from_str(notification_id.upper())
            notification = Notification.objects.get(id=str(ulid_obj))
            if not notification:
                return ApiResponse.error(
                    error='Notification Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = NotificationRelationSerializer(notification)
            return ApiResponse.success(
                data=serializer.data,
                message='Notification Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Product Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving notification: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, notification_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(notification_id.upper())
            notification = Notification.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            school_id = data['school_id'] if 'school_id' in data else None
            serializer = NotificationBasicSerializer(notification, data=data, partial=True)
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
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Notification Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Notification Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating notification: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, notification_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(notification_id.upper())
            notification = Notification.objects.get(id=str(ulid_obj))
            notification.delete()
            return ApiResponse.success(
                message='Notification Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Notification Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting notification: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
