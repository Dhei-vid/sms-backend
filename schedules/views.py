from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import ScheduleBasicSerializer, ScheduleRelationSerializer
from ulid import ULID
from .models import Schedule
from api.helpers import ApiResponse, Authorization, Utils
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from notifications.models import Notification


# Create your views here.
class SchedulesView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = ScheduleRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Schedule.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Schedule.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Schedule.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Schedule Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Schedule Retrieved Successfully'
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
            serializer = ScheduleBasicSerializer(data=data)
            if serializer.is_valid():
                data['school_id'] = data.get('school_id', request.user.school_id)
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                notification = {
                    'creator_id': request.user.id,
                    'school_id': data['school_id'],
                    'title': data['title'],
                    'content': data['description'],
                    'type': 'info',
                }
                target_audience = data.get('target_audience', None)
                specifics = data.get('specifics', None)

                if target_audience:
                    notification['target_audience'] = target_audience

                if specifics:
                    notification['specifics'] = specifics

                Notification.objects.create(**notification)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Schedule Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating schedule: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ScheduleDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, schedule_id):
        try:
            ulid_obj = ULID.from_str(schedule_id.upper())
            schedule_id_str = str(ulid_obj).lower()  # Match ULIDField storage (lowercase)
            schedule = Schedule.objects.get(id=schedule_id_str)
            if not schedule:
                return ApiResponse.error(
                    error='Schedule Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = ScheduleRelationSerializer(schedule)
            return ApiResponse.success(
                data=serializer.data,
                message='Schedule Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Schedule Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving schedule: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, schedule_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(schedule_id.upper())
            schedule_id_str = str(ulid_obj).lower()  # Match ULIDField storage (lowercase)
            schedule = Schedule.objects.get(id=schedule_id_str)
            data = request.data.copy()
            serializer = ScheduleBasicSerializer(schedule, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Schedule Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Schedule Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating schedule: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, schedule_id):
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(schedule_id.upper())
            schedule_id_str = str(ulid_obj).lower()  # Match ULIDField storage (lowercase)
            schedule = Schedule.objects.get(id=schedule_id_str)
            if request.user.role == 'admin':
                schedule.delete()
            else:
                if schedule.is_deleted:
                    return ApiResponse.error(
                        error='Schedule already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                schedule.soft_delete()
            return ApiResponse.success(
                message='Schedule Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Schedule Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting schedule: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
