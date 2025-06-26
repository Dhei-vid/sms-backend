from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import WalletBasicSerializer, WalletRelationSerializer
from ulid import ULID
from .models import Wallet
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from django.core.exceptions import ValidationError
from users.models import CustomUser


# Create your views here.
class WalletsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = WalletRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        user = self.request.user
        if user.role == 'moderator':
            queryset = Wallet.objects.filter(school_id=user.school_id)
        elif user.role == 'admin':
            queryset = Wallet.objects.all()
        else:
            queryset = Wallet.objects.none()  # No access for other roles
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if not queryset.exists() and request.user.role not in ['moderator', 'admin']:
            return ApiResponse.error(
                error='Forbidden: You do not have permission to access this resource.',
                http_status=status.HTTP_403_FORBIDDEN
            )

        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data={'data': serializer.data},
                message='Wallet Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Wallet Retrieved Successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = WalletBasicSerializer(data=data)
            school_id = data['school_id'] if 'school_id' in data else None
            user_id = data.get('user_id')
            if not user_id:
                raise ValidationError("User ID is required.")

            # Fetch the user instance
            user = CustomUser.objects.filter(id=user_id).first()
            if not user:
                raise ValidationError(f"User with ID {user_id} does not exist.")

            if serializer.is_valid():
                if serializer.is_valid():
                    if school_id:
                        found_school = School.objects.filter(id=school_id).first()
                        if not found_school:
                            return ApiResponse.error(
                                error='School does not exist',
                                http_status=status.HTTP_400_BAD_REQUEST
                            )
                        serializer.save(
                            creator_id=request.user.id,  # Set creator directly here
                            school_id=school_id,
                            user_id=user.id  # Set user_id directly here
                        )
                    else:
                        serializer.save(
                            creator_id=request.user.id,  # Set creator directly here
                            user_id=user.id  # Set user_id directly here
                        )
                    response_data = serializer.data

                    return ApiResponse.success(
                        data=response_data,
                        message='Wallet Created Successfully',
                        http_status=status.HTTP_201_CREATED
                    )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating wallet: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class WalletDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, wallet_id):
        try:
            ulid_obj = ULID.from_str(wallet_id.upper())
            wallet = Wallet.objects.get(id=str(ulid_obj))
            if not wallet:
                return ApiResponse.error(
                    error='Wallet Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = WalletRelationSerializer(wallet)
            return ApiResponse.success(
                data=serializer.data,
                message='Wallet Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Wallet Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving wallet: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, wallet_id):
        try:
            ulid_obj = ULID.from_str(wallet_id.upper())
            wallet = Wallet.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            school_id = data['school_id'] if 'school_id' in data else None
            serializer = WalletBasicSerializer(wallet, data=data, partial=True)
            if serializer.is_valid():
                if school_id:
                    found_school = School.objects.filter(id=school_id).first()
                    if not found_school:
                        return ApiResponse.error(
                            error='School does not exist',
                            http_status=status.HTTP_400_BAD_REQUEST
                        )
                    serializer.save(updated_by_id=request.user.id, school_id=school_id)  # Set updated_by
                else:
                    serializer.save(updated_by_id=request.user.id)  # Set updated_by
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Wallet Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Wallet Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating wallet: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, wallet_id):
        try:
            ulid_obj = ULID.from_str(wallet_id.upper())
            wallet = Wallet.objects.get(id=str(ulid_obj))
            wallet.delete()
            return ApiResponse.success(
                message='Wallet Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Wallet Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting wallet: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AccountBalanceView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            wallet = Wallet.objects.get(user_id=str(request.user.id))
            if not wallet:
                return ApiResponse.error(
                    error='Wallet Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            return ApiResponse.success(
                data={'balance': wallet.balance, 'currency': wallet.currency},
                message='Account Balance Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Wallet Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving account balance: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class FundWalletView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data.copy()
            wallet_id = data.get('wallet_id')
            amount = data.get('amount')

            wallet = Wallet.objects.get(user_id=str(request.user.id))
            if not wallet:
                return ApiResponse.error(
                    error='Wallet Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )

            if not amount or amount < 100:
                return ApiResponse.error(
                    error='Amount must be at least 100',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            # Update the wallet balance
            wallet.balance += amount
            wallet.save()

            return ApiResponse.success(
                data={'balance': wallet.balance, 'currency': wallet.currency},
                message='Wallet Funded Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Wallet Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error funding wallet: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
