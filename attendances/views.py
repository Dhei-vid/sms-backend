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
from api.helpers import ApiResponse
from api.pagination import CustomPagination
from django.core.exceptions import ObjectDoesNotExist

from .models import Attendance
from .serializers import (
    AttendanceBasicSerializer,
    AttendanceRelationSerializer,
    MarkAttendanceSerializer,
)


class AttendancesView(
    JWTAuthMixin,
    SchoolFilterQuerysetMixin,
    StandardListCreateMixin,
    SoftDeleteListMixin,
    ListCreateAPIView,
):
    serializer_class = AttendanceRelationSerializer
    pagination_class = CustomPagination
    list_message = "Attendances retrieved successfully"

    def get_queryset(self):
        queryset = self.get_queryset_base(Attendance, self.request)
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def post(self, request):
        err = require_subscription(request)
        if err is not None:
            return err
        try:
            data = request.data.copy()
            serializer = AttendanceBasicSerializer(data=data)
            if not serializer.is_valid():
                return ApiResponse.error(http_data=serializer.errors)
            school_id = data.get("school_id")
            stakeholder_id = data.get("stakeholder_id")
            serializer.save(
                creator_id=request.user.id,
                school_id=school_id,
                stakeholder_id=stakeholder_id,
            )
            return ApiResponse.success(
                data=serializer.data,
                message="Attendance created successfully",
                http_status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            return ApiResponse.error(
                error=f"Error creating attendance: {str(e)}",
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class AttendanceDetailView(JWTAuthMixin, APIView):
    NOT_FOUND = "Attendance not found"

    def _get_attendance(self, attendance_id):
        pk_str, err = parse_ulid_id(attendance_id, self.NOT_FOUND)
        if err is not None:
            return None, err
        try:
            return Attendance.objects.get(id=pk_str), None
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

    def get(self, request, attendance_id):
        attendance, err = self._get_attendance(attendance_id)
        if err is not None:
            return err
        serializer = AttendanceRelationSerializer(attendance)
        return ApiResponse.success(
            data=serializer.data,
            message="Attendance retrieved successfully",
        )

    def put(self, request, attendance_id):
        err = require_subscription(request)
        if err is not None:
            return err
        attendance, err = self._get_attendance(attendance_id)
        if err is not None:
            return err
        data = request.data.copy()
        serializer = AttendanceBasicSerializer(
            attendance, data=data, partial=True
        )
        if not serializer.is_valid():
            return ApiResponse.error(http_data=serializer.errors)
        school_id = data.get("school_id")
        stakeholder_id = data.get("stakeholder_id")
        serializer.save(
            updated_by_id=request.user.id,
            school_id=school_id,
            stakeholder_id=stakeholder_id,
        )
        return ApiResponse.success(
            data=serializer.data,
            message="Attendance updated successfully",
        )

    def delete(self, request, attendance_id):
        if request.user.role != "admin":
            return ApiResponse.error(
                error="You do not have permission to delete this resource",
                http_status=status.HTTP_403_FORBIDDEN,
            )
        attendance, err = self._get_attendance(attendance_id)
        if err is not None:
            return err
        attendance.delete()
        return ApiResponse.success(
            message="Attendance deleted successfully",
            http_status=status.HTTP_204_NO_CONTENT,
        )


class MarkAttendanceView(JWTAuthMixin, APIView):
    serializer_class = MarkAttendanceSerializer

    def post(self, request):
        serializer = MarkAttendanceSerializer(
            data=request.data, context={"request": request}
        )
        if not serializer.is_valid():
            return ApiResponse.error(
                http_data=serializer.errors,
                error="Invalid data provided",
                http_status=status.HTTP_400_BAD_REQUEST,
            )
        attendance_records = serializer.save()
        return ApiResponse.success(
            data=[
                AttendanceRelationSerializer(record).data
                for record in attendance_records
            ],
            message="Attendance marked successfully",
            http_status=status.HTTP_200_OK,
        )
