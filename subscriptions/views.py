from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import SubscriptionBasicSerializer, SubscriptionRelationSerializer
from ulid import ULID
from .models import Subscription
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School


# Create your views here.
class SubscriptionsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = SubscriptionRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = Subscription.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Subscriptions Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Subscriptions Retrieved Successfully'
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
            serializer = SubscriptionBasicSerializer(data=data)
            if serializer.is_valid():
                serializer.save(
                    creator_id=request.user.id,
                )
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Subscription Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating subscription: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SubscriptionDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, subscription_id):
        try:
            ulid_obj = ULID.from_str(subscription_id.upper())
            subscription = Subscription.objects.get(id=str(ulid_obj))
            if not subscription:
                return ApiResponse.error(
                    error='Subscription Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = SubscriptionRelationSerializer(subscription)
            return ApiResponse.success(
                data=serializer.data,
                message='Subscription Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Subscription Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving subscription: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, subscription_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(subscription_id.upper())
            subscription = Subscription.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = SubscriptionBasicSerializer(subscription, data=data, partial=True)
            if serializer.is_valid():
                serializer.save(updated_by_id=request.user.id)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Subscription Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Subscription Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating subscription: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, subscription_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(subscription_id.upper())
            subscription = Subscription.objects.get(id=str(ulid_obj))
            subscription.delete()
            return ApiResponse.success(
                message='Subscription Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Subscription Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting subscription: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
