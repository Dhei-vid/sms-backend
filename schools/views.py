from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import SchoolBasicSerializer, SchoolRelationSerializer
from ulid import ULID
from .models import School
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter


# Create your views here.
class SchoolsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = SchoolRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        # queryset = School.objects.all()
        if self.request.user.role in ['admin', 'moderator']:
            queryset = School.objects.all()
        else:
            if self.request.user.school_id:
                queryset = School.objects.filter(id=self.request.user.school_id)
            else:
                queryset = School.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Schools Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Schools Retrieved Successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = SchoolBasicSerializer(data=data)
            if serializer.is_valid():
                serializer.save(
                    creator_id=request.user.id,
                )
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='School Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating school: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SchoolDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, school_id):
        try:
            ulid_obj = ULID.from_str(school_id.upper())
            school = School.objects.get(id=str(ulid_obj))
            if not school:
                return ApiResponse.error(
                    error='School Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = SchoolRelationSerializer(school)
            return ApiResponse.success(
                data=serializer.data,
                message='School Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='School Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving school: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, school_id):
        try:
            ulid_obj = ULID.from_str(school_id.upper())
            school = School.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = SchoolBasicSerializer(school, data=data, partial=True)
            if serializer.is_valid():
                serializer.save(updated_by_id=request.user.id)
                return ApiResponse.success(
                    data=serializer.data,
                    message='School Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='School Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating school: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, school_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(school_id.upper())
            school = School.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                school.delete()
            else:
                if school.is_deleted:
                    return ApiResponse.error(
                        error='School already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                school.soft_delete()
            return ApiResponse.success(
                message='School Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='School Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting school: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
