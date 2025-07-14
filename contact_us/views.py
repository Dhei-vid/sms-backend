from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import ContactUsBasicSerializer, ContactUsRelationSerializer
from ulid import ULID
from .models import ContactUs
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from api.helpers import Utils
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from api.authentication import ApiKeyAuthentication
from rest_framework.permissions import AllowAny
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from api.permissions import HasPermission


# Create your views here.
class ContactUsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, HasPermission]
    serializer_class = ContactUsRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = ContactUs.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Contact Us Records Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Contact Us Records Retrieved Successfully'
        )


class ContactUsDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, HasPermission]

    def get(self, request, contact_us_id):
        try:
            ulid_obj = ULID.from_str(contact_us_id.upper())
            contact_us = ContactUs.objects.get(id=str(ulid_obj))
            if not contact_us:
                return ApiResponse.error(
                    error='Contact Us Record Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = ContactUsRelationSerializer(contact_us)
            return ApiResponse.success(
                data=serializer.data,
                message='Contact Us Record Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Contact Us Record Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving contact us record: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, contact_us_id):
        try:
            ulid_obj = ULID.from_str(contact_us_id.upper())
            contact_us = ContactUs.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = ContactUsBasicSerializer(contact_us, data=data, partial=True)
            if serializer.is_valid():
                serializer.save(updated_by_id=request.user.id)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Contact Us Record Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Contact Us Record Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating contact us record: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, contact_us_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(contact_us_id.upper())
            contact_us = ContactUs.objects.get(id=str(ulid_obj))
            contact_us.delete()
            return ApiResponse.success(
                message='Contact Us Record Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Contact Us Record Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting contact_us record: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@method_decorator(csrf_exempt, name='dispatch')
class RequestDemoView(APIView):
    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [AllowAny]  # Add this line

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = ContactUsBasicSerializer(data=data)
            if serializer.is_valid():
                if request.user:
                    serializer.save(
                        creator_id=request.user.id,
                    )
                else:
                    serializer.save()
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Message Sent Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error sending request: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
