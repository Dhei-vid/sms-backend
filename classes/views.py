from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import ClassBasicSerializer, ClassRelationSerializer
from ulid import ULID
from .models import Class
from api.helpers import ApiResponse, Authorization, Utils
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School


# Create your views here.
class ClassesView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = ClassRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        """
        Get queryset following the same pattern as StakeholdersView.
        School_id affects what data is returned, but doesn't prevent the call.
        """
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Class.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Class.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Class.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Classes Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Classes Retrieved Successfully'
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
            serializer = ClassBasicSerializer(data=data)
            if serializer.is_valid():
                data['school_id'] = data.get('school_id', request.user.school_id)
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Class Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating class: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ClassDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, class_id):
        try:
            ulid_obj = ULID.from_str(class_id.upper())
            class_obj = Class.objects.get(id=str(ulid_obj))
            
            if class_obj.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Class Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check school permissions (unless admin/moderator)
            if request.user.role not in ['admin', 'moderator']:
                if not request.user.school_id:
                    return ApiResponse.error(
                        error='Class Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                if not class_obj.school_id or str(class_obj.school_id) != str(request.user.school_id):
                    return ApiResponse.error(
                        error='Class Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            
            serializer = ClassRelationSerializer(class_obj)
            return ApiResponse.success(
                data=serializer.data,
                message='Class Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Class Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving class: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, class_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            
            ulid_obj = ULID.from_str(class_id.upper())
            class_obj = Class.objects.get(id=str(ulid_obj))
            
            # Check school permissions (unless admin/moderator)
            if request.user.role not in ['admin', 'moderator']:
                if not request.user.school_id:
                    return ApiResponse.error(
                        error='Class Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                if str(class_obj.school_id) != str(request.user.school_id):
                    return ApiResponse.error(
                        error='Class Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            
            data = request.data.copy()
            serializer = ClassBasicSerializer(class_obj, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Class Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Class Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating class: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, class_id):
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(class_id.upper())
            class_obj = Class.objects.get(id=str(ulid_obj))
            
            # Check school permissions for moderators
            if request.user.role == 'moderator':
                if not request.user.school_id:
                    return ApiResponse.error(
                        error='Class Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                if str(class_obj.school_id) != str(request.user.school_id):
                    return ApiResponse.error(
                        error='Class Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            
            if request.user.role == 'admin':
                class_obj.delete()
            else:
                if class_obj.is_deleted:
                    return ApiResponse.error(
                        error='Class already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                class_obj.soft_delete()
            return ApiResponse.success(
                message='Class Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Class Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting class: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
