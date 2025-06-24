from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import ProductBasicSerializer, ProductRelationSerializer
from django.shortcuts import get_object_or_404
from ulid import ULID
from .models import Product
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from api.helpers import Utils
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter


# Create your views here.
class ProductsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = ProductRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = Product.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data={'data': serializer.data},
                message='Products Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Products Retrieved Successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = ProductBasicSerializer(data=data)
            if serializer.is_valid():
                serializer.save(
                    creator_id=request.user.id,
                )
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Product Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating product: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ProductDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, product_id):
        try:
            ulid_obj = ULID.from_str(product_id.upper())
            product = Product.objects.get(id=str(ulid_obj))
            if not product:
                return ApiResponse.error(
                    error='Product Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = ProductRelationSerializer(product)
            return ApiResponse.success(
                data=serializer.data,
                message='Product Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Product Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving product: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, product_id):
        try:
            ulid_obj = ULID.from_str(product_id.upper())
            product = Product.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = ProductBasicSerializer(product, data=data, partial=True)
            if serializer.is_valid():
                serializer.save(updated_by_id=request.user.id)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Product Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Product Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating product: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, product_id):
        try:
            ulid_obj = ULID.from_str(product_id.upper())
            product = Product.objects.get(id=str(ulid_obj))
            product.delete()
            return ApiResponse.success(
                message='Product Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Product Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting product: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
