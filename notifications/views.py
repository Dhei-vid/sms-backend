from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.views import APIView

from api.base_views import (
    JWTAuthMixin,
    StandardListCreateMixin,
    SoftDeleteListMixin,
    parse_ulid_id,
    require_subscription,
)
from api.filters import QueryFilter
from api.helpers import ApiResponse, Utils
from api.pagination import CustomPagination
from django.core.exceptions import ObjectDoesNotExist

from .models import Notification
from .serializers import NotificationBasicSerializer, NotificationRelationSerializer


class NotificationsView(
    JWTAuthMixin,
    StandardListCreateMixin,
    SoftDeleteListMixin,
    ListCreateAPIView,
):
    serializer_class = NotificationRelationSerializer
    pagination_class = CustomPagination
    list_message = "Notifications retrieved successfully"

    def get_queryset(self):
        queryset = Notification.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def post(self, request):
        err = require_subscription(request)
        if err is not None:
            return err
        try:
            data = request.data.copy()
            serializer = NotificationBasicSerializer(data=data)
            if not serializer.is_valid():
                return ApiResponse.error(http_data=serializer.errors)
            data["school_id"] = data.get("school_id", request.user.school_id)
            is_valid, result = Utils.verify_ids(
                request, data, state="create", school_required=True
            )
            if not is_valid:
                return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
            serializer.save(**result)
            return ApiResponse.success(
                data=serializer.data,
                message="Notification created successfully",
                http_status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            return ApiResponse.error(
                error=f"Error creating notification: {str(e)}",
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class NotificationDetailView(JWTAuthMixin, APIView):
    NOT_FOUND = "Notification not found"

    def _get_notification(self, notification_id):
        pk_str, err = parse_ulid_id(notification_id, self.NOT_FOUND)
        if err is not None:
            return None, err
        try:
            return Notification.objects.get(id=pk_str), None
        except ObjectDoesNotExist:
            return None, ApiResponse.error(
                error=self.NOT_FOUND,
                http_status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return None, ApiResponse.error(
                error=str(e),
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def get(self, request, notification_id):
        notification, err = self._get_notification(notification_id)
        if err is not None:
            return err
        serializer = NotificationRelationSerializer(notification)
        return ApiResponse.success(
            data=serializer.data,
            message="Notification retrieved successfully",
        )

    def put(self, request, notification_id):
        err = require_subscription(request)
        if err is not None:
            return err
        notification, err = self._get_notification(notification_id)
        if err is not None:
            return err
        data = request.data.copy()
        serializer = NotificationBasicSerializer(
            notification, data=data, partial=True
        )
        if not serializer.is_valid():
            return ApiResponse.error(http_data=serializer.errors)
        is_valid, result = Utils.verify_ids(request, data, state="update")
        if not is_valid:
            return ApiResponse.error(
                error=result, http_status=status.HTTP_400_BAD_REQUEST
            )
        serializer.save(**result)
        return ApiResponse.success(
            data=serializer.data,
            message="Notification updated successfully",
        )

    def delete(self, request, notification_id):
        if request.user.role not in ("admin", "moderator"):
            return ApiResponse.error(
                error="You do not have permission to delete this resource",
                http_status=status.HTTP_403_FORBIDDEN,
            )
        notification, err = self._get_notification(notification_id)
        if err is not None:
            return err
        if request.user.role == "admin":
            notification.delete()
        else:
            if notification.is_deleted:
                return ApiResponse.error(
                    error="Notification already deleted",
                    http_status=status.HTTP_400_BAD_REQUEST,
                )
            notification.soft_delete()
        return ApiResponse.success(
            message="Notification deleted successfully",
            http_status=status.HTTP_204_NO_CONTENT,
        )


class NotificationMarkReadView(JWTAuthMixin, APIView):
    """Mark a notification as read for the current user."""

    NOT_FOUND = "Notification not found"

    def _get_notification(self, notification_id):
        pk_str, err = parse_ulid_id(notification_id, self.NOT_FOUND)
        if err is not None:
            return None, err
        try:
            return Notification.objects.get(id=pk_str), None
        except ObjectDoesNotExist:
            return None, ApiResponse.error(
                error=self.NOT_FOUND,
                http_status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return None, ApiResponse.error(
                error=str(e),
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def patch(self, request, notification_id):
        notification, err = self._get_notification(notification_id)
        if err is not None:
            return err
        if notification.is_deleted:
            return ApiResponse.error(
                error="Notification is deleted",
                http_status=status.HTTP_404_NOT_FOUND,
            )
        user_id = str(request.user.id)
        read_users = list(notification.read_users or [])
        if user_id not in read_users:
            read_users.append(user_id)
            notification.read_users = read_users
            notification.save(update_fields=["read_users", "updated_at"])
        serializer = NotificationRelationSerializer(notification)
        return ApiResponse.success(
            data=serializer.data,
            message="Notification marked as read",
        )
