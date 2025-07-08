from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import TransportBasicSerializer, TransportRelationSerializer
from ulid import ULID
from .models import Transport
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from stakeholders.models import Stakeholder


def verify_ids(request, data, state='update'):
    school_id = data.get('school_id')
    driver_id = data.get('driver_id')

    if state == 'create' and not school_id:
        return False, 'School is required for creating transport'

    save_params = {}

    if school_id:
        found_school = School.objects.filter(id=school_id).first()
        if not found_school:
            return False, 'School does not exist'
        save_params['school_id'] = school_id

    if driver_id:
        found_driver = Stakeholder.objects.filter(id=driver_id, type='staff').first()
        if not found_driver:
            return False, 'Driver Staff does not exist'
        save_params['driver_id'] = driver_id

    if state == 'create':
        save_params['creator_id'] = request.user.id
    else:
        save_params['updated_by_id'] = request.user.id

    return True, save_params


# Create your views here.
class TransportsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = TransportRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = Transport.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Transports Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Transports Retrieved Successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = TransportBasicSerializer(data=data)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data, state='create')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Transport Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating transport: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TransportDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, transport_id):
        try:
            ulid_obj = ULID.from_str(transport_id.upper())
            transport = Transport.objects.get(id=str(ulid_obj))
            if not transport:
                return ApiResponse.error(
                    error='Transport Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = TransportRelationSerializer(transport)
            return ApiResponse.success(
                data=serializer.data,
                message='Transport Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Transport Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving transport: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, transport_id):
        try:
            ulid_obj = ULID.from_str(transport_id.upper())
            transport = Transport.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = TransportBasicSerializer(transport, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Transport Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Transport Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating transport: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, transport_id):
        try:
            ulid_obj = ULID.from_str(transport_id.upper())
            transport = Transport.objects.get(id=str(ulid_obj))
            transport.delete()
            return ApiResponse.success(
                message='Transport Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Transport Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting transport: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
