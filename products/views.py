from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import ProductBasicSerializer, ProductRelationSerializer, OrderBasicSerializer, OrderRelationSerializer
from ulid import ULID
from .models import Product, Order
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from api.helpers import Utils, Authorization
from rest_framework.parsers import MultiPartParser, FormParser


# Create your views here.
class ProductsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = ProductRelationSerializer
    pagination_class = CustomPagination
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Product.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Product.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Product.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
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
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            data = request.data.copy()
            serializer = ProductBasicSerializer(data=data)
            if serializer.is_valid():
                data['school_id'] = data.get('school_id', request.user.school_id)
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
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
            if product.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Product already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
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
            if product.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Product already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()
            serializer = ProductBasicSerializer(product, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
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
            if request.user.role == 'admin':
                product.delete()
            else:
                if product.is_deleted:
                    return ApiResponse.error(
                        error='Note already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                product.soft_delete()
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


class OrdersView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = OrderRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Order.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Order.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Order.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Orders Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Orders Retrieved Successfully'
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
            serializer = OrderBasicSerializer(data=data)
            if serializer.is_valid():
                data['school_id'] = data.get('school_id', request.user.school_id)
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Order Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating order: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OrderDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        try:
            ulid_obj = ULID.from_str(order_id.upper())
            order = Order.objects.get(id=str(ulid_obj))
            if not order:
                return ApiResponse.error(
                    error='Order Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            if order.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Order already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            serializer = OrderRelationSerializer(order)
            return ApiResponse.success(
                data=serializer.data,
                message='Order Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Order Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving order: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, order_id):
        try:
            ulid_obj = ULID.from_str(order_id.upper())
            order = Order.objects.get(id=str(ulid_obj))
            if order.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Order already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()
            serializer = OrderBasicSerializer(order, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Order Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Order Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating order: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, order_id):
        try:
            ulid_obj = ULID.from_str(order_id.upper())
            order = Order.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                order.delete()
            else:
                if order.is_deleted:
                    return ApiResponse.error(
                        error='Oder already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                order.soft_delete()
            return ApiResponse.success(
                message='Order Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Order Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting order: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
