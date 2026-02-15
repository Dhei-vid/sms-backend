from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.generics import ListCreateAPIView
from ulid import ULID
from django.core.exceptions import ObjectDoesNotExist

from .models import PersonalTask
from .serializers import PersonalTaskBasicSerializer, PersonalTaskRelationSerializer
from api.helpers import ApiResponse, Authorization, Utils
from api.filters import QueryFilter
from api.pagination import CustomPagination
from schools.models import School
from users.models import CustomUser


class PersonalTasksView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = PersonalTaskRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        user = self.request.user
        user_id = self.request.query_params.get('user_id') or self.request.query_params.get('studentId')

        if user.role in ['admin', 'moderator']:
            queryset = PersonalTask.objects.all()
            if user_id:
                queryset = queryset.filter(user_id=user_id)
        elif user.role == 'student':
            queryset = PersonalTask.objects.filter(user_id=user.id)
        else:
            queryset = PersonalTask.objects.none()

        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset().filter(is_deleted=False)

        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Personal tasks retrieved successfully',
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data=serializer.data,
            message='Personal tasks retrieved successfully',
        )

    def post(self, request):
        try:
            data = request.data.copy()
            user_id = data.get('user_id') or data.get('studentId') or request.user.id

            if request.user.role == 'student':
                user_id = request.user.id
            elif request.user.role not in ['admin', 'moderator'] and user_id != str(request.user.id):
                return ApiResponse.error(
                    error='You can only create tasks for yourself',
                    http_status=status.HTTP_403_FORBIDDEN,
                )

            user = CustomUser.objects.filter(id=user_id).first()
            if not user:
                return ApiResponse.error(
                    error='Invalid user ID',
                    http_status=status.HTTP_400_BAD_REQUEST,
                )

            data['user_id'] = user_id
            school_id = user.school_id or request.user.school_id
            data['school_id'] = school_id

            serializer = PersonalTaskBasicSerializer(data=data)
            if serializer.is_valid():
                task = serializer.save(
                    user_id=user_id,
                    school_id=school_id,
                    creator_id=request.user.id,
                )
                return ApiResponse.success(
                    data=PersonalTaskRelationSerializer(task).data,
                    message='Personal task created successfully',
                    http_status=status.HTTP_201_CREATED,
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as e:
            return ApiResponse.error(
                error=str(e),
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class PersonalTaskDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, task_id):
        try:
            task = PersonalTask.objects.get(id=task_id, is_deleted=False)
            if request.user.role not in ['admin', 'moderator'] and task.user_id != request.user.id:
                return ApiResponse.error(
                    error='Not found',
                    http_status=status.HTTP_404_NOT_FOUND,
                )
            serializer = PersonalTaskRelationSerializer(task)
            return ApiResponse.success(
                data=serializer.data,
                message='Personal task retrieved successfully',
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Task not found',
                http_status=status.HTTP_404_NOT_FOUND,
            )

    def put(self, request, task_id):
        try:
            task = PersonalTask.objects.get(id=task_id, is_deleted=False)
            if request.user.role not in ['admin', 'moderator'] and task.user_id != request.user.id:
                return ApiResponse.error(
                    error='Not found',
                    http_status=status.HTTP_404_NOT_FOUND,
                )
            serializer = PersonalTaskBasicSerializer(task, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return ApiResponse.success(
                    data=PersonalTaskRelationSerializer(task).data,
                    message='Personal task updated successfully',
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Task not found',
                http_status=status.HTTP_404_NOT_FOUND,
            )

    def patch(self, request, task_id):
        return self.put(request, task_id)

    def delete(self, request, task_id):
        try:
            task = PersonalTask.objects.get(id=task_id)
            if request.user.role not in ['admin', 'moderator'] and task.user_id != request.user.id:
                return ApiResponse.error(
                    error='Not found',
                    http_status=status.HTTP_404_NOT_FOUND,
                )
            if request.user.role == 'admin':
                task.delete()
            else:
                task.soft_delete()
            return ApiResponse.success(
                message='Personal task deleted successfully',
                http_status=status.HTTP_204_NO_CONTENT,
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Task not found',
                http_status=status.HTTP_404_NOT_FOUND,
            )
