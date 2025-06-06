from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import StakeholderBasicSerializer, StakeholderRelationSerializer
from ulid import ULID
from .models import Stakeholder
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter


# Create your views here.
class StakeholdersView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = StakeholderRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = Stakeholder.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data={'data': serializer.data},
                message='Stakeholders Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Stakeholders Retrieved Successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            school_id = data['school_id'] if 'school_id' in data else None
            serializer = StakeholderBasicSerializer(data=data)
            if serializer.is_valid():
                if school_id:
                    serializer.save(creator_id=request.user.id, school_id=school_id)
                else:
                    serializer.save(creator_id=request.user.id)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Stakeholder Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class StakeholderDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, stakeholder_id):
        try:
            ulid_obj = ULID.from_str(stakeholder_id.upper())
            stakeholder = Stakeholder.objects.get(id=str(ulid_obj))
            if not stakeholder:
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = StakeholderRelationSerializer(stakeholder)
            return ApiResponse.success(
                data=serializer.data,
                message='Stakeholder Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Stakeholder Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, stakeholder_id):
        try:
            ulid_obj = ULID.from_str(stakeholder_id.upper())
            stakeholder = Stakeholder.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            school_id = data['school_id'] if 'school_id' in data else None
            serializer = StakeholderBasicSerializer(stakeholder, data=data, partial=True)
            if serializer.is_valid():
                if school_id:
                    serializer.save(updated_by_id=request.user.id, school_id=school_id)
                else:
                    serializer.save(updated_by_id=request.user.id)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Stakeholder Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Stakeholder Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, stakeholder_id):
        try:
            ulid_obj = ULID.from_str(stakeholder_id.upper())
            stakeholder = Stakeholder.objects.get(id=str(ulid_obj))
            stakeholder.delete()
            return ApiResponse.success(
                message='Stakeholder Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Stakeholder Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
