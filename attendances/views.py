from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import AttendanceBasicSerializer, AttendanceRelationSerializer
from ulid import ULID
from .models import Attendance
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from .serializers import MarkAttendanceSerializer
from schools.models import School


# Create your views here.
class AttendancesView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = AttendanceRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        # queryset = Attendance.objects.all()
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Attendance.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Attendance.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Attendance.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Attendance Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Attendance Retrieved Successfully'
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
            serializer = AttendanceBasicSerializer(data=data)
            school_id = data['school_id'] if 'school_id' in data else None
            stakeholder_id = data['stakeholder_id'] if 'stakeholder_id' in data else None
            if serializer.is_valid():
                serializer.save(
                    creator_id=request.user.id,  # Set creator directly here
                    school_id=school_id,
                    stakeholder_id=stakeholder_id
                )
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Attendance Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating attendance: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AttendanceDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, attendance_id):
        try:
            ulid_obj = ULID.from_str(attendance_id.upper())
            notification = Attendance.objects.get(id=str(ulid_obj))
            if not notification:
                return ApiResponse.error(
                    error='Attendance Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = AttendanceRelationSerializer(notification)
            return ApiResponse.success(
                data=serializer.data,
                message='Attendance Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Attendance Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving attendance: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, attendance_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(attendance_id.upper())
            attendance = Attendance.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            school_id = data['school_id'] if 'school_id' in data else None
            stakeholder_id = data['stakeholder_id'] if 'stakeholder_id' in data else None
            serializer = AttendanceBasicSerializer(attendance, data=data, partial=True)
            if serializer.is_valid():
                serializer.save(updated_by_id=request.user.id, school_id=school_id, stakeholder_id=stakeholder_id)  # Set updated_by
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Attendance Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Attendance Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating attendance: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, attendance_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(attendance_id.upper())
            product = Attendance.objects.get(id=str(ulid_obj))
            product.delete()
            return ApiResponse.success(
                message='Attendance Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Attendance Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting attendance: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class MarkAttendanceView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = MarkAttendanceSerializer

    def post(self, request):
        serializer = MarkAttendanceSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            attendance_records = serializer.save()
            return ApiResponse.success(
                data=[AttendanceRelationSerializer(record).data for record in attendance_records],
                message="Attendance marked successfully",
                http_status=status.HTTP_200_OK
            )
        return ApiResponse.error(
            http_data=serializer.errors,
            error="Invalid data provided",
            http_status=status.HTTP_400_BAD_REQUEST
        )
