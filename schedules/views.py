from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.views import APIView

from api.base_views import (
    JWTAuthMixin,
    SchoolFilterQuerysetMixin,
    StandardListCreateMixin,
    SoftDeleteListMixin,
    parse_ulid_id,
    require_subscription,
)
from api.filters import QueryFilter
from api.helpers import ApiResponse, Utils
from api.pagination import CustomPagination
from django.core.exceptions import ObjectDoesNotExist
from notifications.models import Notification

from .models import Schedule
from .serializers import ScheduleBasicSerializer, ScheduleRelationSerializer


class SchedulesView(
    JWTAuthMixin,
    SchoolFilterQuerysetMixin,
    StandardListCreateMixin,
    SoftDeleteListMixin,
    ListCreateAPIView,
):
    serializer_class = ScheduleRelationSerializer
    pagination_class = CustomPagination
    list_message = "Schedules retrieved successfully"

    def get_queryset(self):
        queryset = self.get_queryset_base(Schedule, self.request)
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def post(self, request):
        err = require_subscription(request)
        if err is not None:
            return err
        try:
            data = request.data.copy()
            serializer = ScheduleBasicSerializer(data=data)
            if not serializer.is_valid():
                return ApiResponse.error(http_data=serializer.errors)
            data["school_id"] = data.get("school_id", request.user.school_id)
            is_valid, result = Utils.verify_ids(
                request, data, state="create", school_required=True
            )
            if not is_valid:
                return ApiResponse.error(
                    error=result, http_status=status.HTTP_400_BAD_REQUEST
                )
            serializer.save(**result)
            notification_data = {
                "creator_id": request.user.id,
                "school_id": data["school_id"],
                "title": data["title"],
                "content": data.get("description", ""),
                "type": "info",
            }
            if data.get("target_audience"):
                notification_data["target_audience"] = data["target_audience"]
            if data.get("specifics"):
                notification_data["specifics"] = data["specifics"]
            Notification.objects.create(**notification_data)
            return ApiResponse.success(
                data=serializer.data,
                message="Schedule created successfully",
                http_status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            return ApiResponse.error(
                error=f"Error creating schedule: {str(e)}",
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ScheduleDetailView(JWTAuthMixin, APIView):
    NOT_FOUND = "Schedule not found"

    def _get_schedule(self, schedule_id):
        pk_str, err = parse_ulid_id(schedule_id, self.NOT_FOUND)
        if err is not None:
            return None, err
        try:
            return Schedule.objects.get(id=pk_str), None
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

    def get(self, request, schedule_id):
        schedule, err = self._get_schedule(schedule_id)
        if err is not None:
            return err
        serializer = ScheduleRelationSerializer(schedule)
        return ApiResponse.success(
            data=serializer.data,
            message="Schedule retrieved successfully",
        )

    def put(self, request, schedule_id):
        err = require_subscription(request)
        if err is not None:
            return err
        schedule, err = self._get_schedule(schedule_id)
        if err is not None:
            return err
        data = request.data.copy()
        serializer = ScheduleBasicSerializer(
            schedule, data=data, partial=True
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
            message="Schedule updated successfully",
        )

    def delete(self, request, schedule_id):
        if request.user.role not in ("admin", "moderator"):
            return ApiResponse.error(
                error="You do not have permission to delete this resource",
                http_status=status.HTTP_403_FORBIDDEN,
            )
        schedule, err = self._get_schedule(schedule_id)
        if err is not None:
            return err
        if request.user.role == "admin":
            schedule.delete()
        else:
            if schedule.is_deleted:
                return ApiResponse.error(
                    error="Schedule already deleted",
                    http_status=status.HTTP_400_BAD_REQUEST,
                )
            schedule.soft_delete()
        return ApiResponse.success(
            message="Schedule deleted successfully",
            http_status=status.HTTP_204_NO_CONTENT,
        )
