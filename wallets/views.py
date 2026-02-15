from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import WalletBasicSerializer, WalletRelationSerializer
from ulid import ULID
from .models import Wallet
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from django.core.exceptions import ValidationError
from users.models import CustomUser
from transactions.models import Transaction
from stakeholders.models import Stakeholder
from transactions.serializers import TransactionRelationSerializer
from notifications.models import Notification
from subscriptions.models import Subscription
import datetime as default_datetime
from dateutil.relativedelta import relativedelta
from products.models import Order


# Create your views here.
class WalletsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = WalletRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Wallet.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Wallet.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Wallet.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if not queryset.exists() and request.user.role not in ['moderator', 'admin']:
            return ApiResponse.error(
                error='Forbidden: You do not have permission to access this resource.',
                http_status=status.HTTP_403_FORBIDDEN
            )

        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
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
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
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
            if wallet.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Wallet already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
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
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(wallet_id.upper())
            wallet = Wallet.objects.get(id=str(ulid_obj))
            if wallet.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Wallet already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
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
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(wallet_id.upper())
            wallet = Wallet.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                wallet.delete()
            else:
                if wallet.is_deleted:
                    return ApiResponse.error(
                        error='Wallet already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                wallet.soft_delete()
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


def _parent_ward_user_ids(request):
    """Return user IDs of the parent's children (wards). Empty if not a parent."""
    if request.user.role != 'parent':
        return []
    parent = Stakeholder.objects.filter(user_id=request.user.id, type='parent').first()
    if not parent or not parent.children:
        return []
    wards = Stakeholder.objects.filter(id__in=parent.children, type='student')
    return [str(uid) for uid in wards.values_list('user_id', flat=True) if uid]


class AccountBalanceView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id', request.user.id)
            user_id = str(user_id)
            if request.user.role == 'parent' and user_id != str(request.user.id):
                ward_ids = _parent_ward_user_ids(request)
                if user_id not in ward_ids:
                    return ApiResponse.error(
                        error='You can only view your ward\'s wallet balance.',
                        http_status=status.HTTP_403_FORBIDDEN
                    )
            wallet = Wallet.objects.get(user_id=user_id)
            if not wallet:
                return ApiResponse.error(
                    error='Wallet Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            return ApiResponse.success(
                data=WalletRelationSerializer(wallet).data,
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
            amount = data.get('amount')
            receiver_id = data.get('receiver_id', request.user.id)
            school_id = data.get('school_id')

            if request.user.role != 'admin':
                return ApiResponse.error(
                    error='You do not have permission to perform this operation',
                    http_status=status.HTTP_403_FORBIDDEN
                )

            if not receiver_id:
                receiver_id = request.user.id

            wallet = Wallet.objects.get(user_id=str(receiver_id))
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

            # Send Notification to the User
            Notification.objects.create(
                creator_id=request.user.id,
                title='Transaction Alert',
                content=f'Your account wallet has been funded with: {wallet.currency} {amount}',
                type='success',
                users=[str(receiver_id)],  # Store user ID as a string
            )

            response = Transaction.objects.create(
                creator_id=request.user.id,
                receiver_id=receiver_id,
                payment_type='deposit',
                payment_method='fund',
                amount=amount,
                status='completed',
                wallet_id=wallet.id,
                transaction_type='income',
                description='Internal Wallet Funding'
            )

            if not school_id:
                school_id = request.user.school_id

            school = School.objects.filter(id=school_id).first()
            if school:
                response.school_id = school.id
                response.save()

            return ApiResponse.success(
                message='Wallet Funded Successfully',
                data=TransactionRelationSerializer(response).data,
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


class TransferFundsView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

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
            sender_id = data.get('sender_id', request.user.id)
            receiver_id = data.get('receiver_id')
            school_id = data.get('school_id')
            amount = data.get('amount')

            if request.user.role != 'admin' and request.user.id != sender_id:
                return ApiResponse.error(
                    error='You do not have permission to perform this operation',
                    http_status=status.HTTP_403_FORBIDDEN
                )

            if not sender_id:
                sender_id = request.user.id

            if not receiver_id or not amount:
                return ApiResponse.error(
                    error='Receiver ID and amount are required.',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            if amount <= 0:
                return ApiResponse.error(
                    error='Amount must be greater than 0.',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            sender_wallet = Wallet.objects.filter(user_id=sender_id).first()
            receiver_wallet = Wallet.objects.filter(user_id=receiver_id).first()

            if not sender_wallet:
                return ApiResponse.error(
                    error='Sender wallet not found.',
                    http_status=status.HTTP_404_NOT_FOUND
                )

            if not receiver_wallet:
                return ApiResponse.error(
                    error='Receiver wallet not found.',
                    http_status=status.HTTP_404_NOT_FOUND
                )

            if sender_wallet.balance < amount:
                return ApiResponse.error(
                    error='Insufficient balance in sender\'s wallet.',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            # Perform the transfer
            sender_wallet.balance -= amount
            receiver_wallet.balance += amount
            sender_wallet.save()
            receiver_wallet.save()

            # Create transaction record
            transaction = Transaction.objects.create(
                creator_id=sender_id,
                receiver_id=receiver_id,
                payment_type='payment',
                payment_method='transfer',
                amount=amount,
                status='completed',
                wallet_id=sender_wallet.id,
                transaction_type='expense',
                description='Internal Wallet Transfer'
            )

            if not school_id:
                school_id = request.user.school_id

            school = School.objects.filter(id=school_id).first()
            if school:
                transaction.school_id = school.id
                transaction.save()

            receiver = CustomUser.objects.get(id=receiver_id)
            sender = CustomUser.objects.get(id=sender_id)

            # Send notifications
            Notification.objects.create(
                creator_id=sender_id,
                title='Funds Transfer',
                content=f'You have successfully transferred {sender_wallet.currency} {amount} to {receiver.first_name} {receiver.last_name}.',
                type='success',
                users=[str(sender_id)],
            )

            Notification.objects.create(
                creator_id=sender_id,
                title='Funds Received',
                content=f'You have received {receiver_wallet.currency} {amount} from {sender.first_name} {sender.last_name}.',
                type='success',
                users=[str(receiver_id)],
            )

            return ApiResponse.success(
                message='Funds transferred successfully.',
                data=TransactionRelationSerializer(transaction).data,
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Wallet not found.',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error transferring funds: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class MakePaymentView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data.copy()
            payer_id = data.get('user_id', request.user.id)
            receiver_id = data.get('receiver_id')
            amount = data.get('amount')
            school_id = data.get('school_id')
            duration = data.get('duration')
            payment_type = data.get('payment_type')
            subscription_id = data.get('subscription_id')
            fees_type = data.get('fees_type')
            order_id = data.get('order_id')

            transaction = {
                'creator_id': request.user.id,
                'payment_method': 'manual',
                'transaction_type': 'expense',
            }

            if not payer_id:
                payer_id = request.user.id
            transaction['creator_id'] = payer_id

            payer = CustomUser.objects.filter(id=payer_id).first()
            if not payer and payer.role != 'admin':
                return ApiResponse.error(
                    error='Payer not found.',
                    http_status=status.HTTP_404_NOT_FOUND
                )

            if not amount or amount < 100:
                return ApiResponse.error(
                    error='Amount must not be less than 100.',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            transaction['amount'] = amount

            payer_wallet = Wallet.objects.filter(user_id=payer_id).first()

            if not payer_wallet:
                return ApiResponse.error(
                    error='Payer wallet not found.',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            if request.user.role != 'admin' and payer_wallet.balance < amount:
                return ApiResponse.error(
                    error='Insufficient balance in payer\'s wallet.',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            transaction['wallet_id'] = payer_wallet.id

            if payment_type == 'subscription':
                transaction['payment_type'] = payment_type
                transaction['description'] = f'Payment for {payment_type}'

                if not duration or duration not in [1, 4, 12]:
                    return ApiResponse.error(
                        error='Duration is required and must be in number of months either 1, 4, or 12.',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )

                school = School.objects.filter(id=school_id).first()
                if not school:
                    return ApiResponse.error(
                        error='School not found for subscription payment.',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                transaction['school_id'] = school_id
                subscription = Subscription.objects.filter(id=subscription_id).first()
                if not subscription:
                    return ApiResponse.error(
                        error='Subscription not found for payment.',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                school.subscription = {
                    'subscription_id': subscription.id,
                    'start_date': default_datetime.datetime.now().isoformat(),
                    'end_date': (default_datetime.datetime.now() + relativedelta(months=duration)).date().isoformat(),
                    'status': subscription.status,
                }
                school.save()
            elif payment_type == 'fees':
                transaction['payment_type'] = payment_type
                transaction['transaction_type'] = 'income'
                transaction['description'] = f'Payment for {fees_type}' if fees_type else f'Payment for {payment_type}'

                school = School.objects.filter(id=school_id).first()
                if not school:
                    return ApiResponse.error(
                        error='School not found for subscription payment.',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                transaction['school_id'] = school_id

                receiver = CustomUser.objects.filter(id=receiver_id).first()

                if not receiver_id or not receiver:
                    return ApiResponse.error(
                        error='Receiver not found.',
                        http_status=status.HTTP_404_NOT_FOUND
                    )

                stakeholder = Stakeholder.objects.filter(user_id=receiver_id).first()
                if not stakeholder:
                    return ApiResponse.error(
                        error='Student not found for fees payment.',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                transaction['receiver_id'] = receiver_id

                # Ensure school_fees exists and has default values
                if not hasattr(stakeholder, 'school_fees') or stakeholder.school_fees is None:
                    stakeholder.school_fees = {
                        'total_owed': 0,
                        'total_paid': 0,
                        'paid': 0,
                        'last_payment': None,
                        'discount': 0,
                        'total': 0
                    }

                # Initialize if missing
                # if not hasattr(stakeholder, 'school_fees') or stakeholder.school_fees is None:
                #     stakeholder.school_fees = {}

                # Update values (with null checks)
                stakeholder.school_fees = {
                    'paid': amount,
                    'total_owed': (stakeholder.school_fees.get('total_owed', 0) or 0) - ((stakeholder.school_fees.get('discount', 0) or 0) + amount),
                    'total_paid': (stakeholder.school_fees.get('total_paid', 0) or 0) + ((stakeholder.school_fees.get('discount', 0) or 0) + amount),
                    'last_payment': default_datetime.datetime.now().isoformat(),
                    'discount': (stakeholder.school_fees.get('discount', 0) or 0),
                    'total': (stakeholder.school_fees.get('total', 0) or 0),
                }
                stakeholder.save()
            elif payment_type == 'order':
                transaction['payment_type'] = payment_type
                transaction['transaction_type'] = 'income'

                order = Order.objects.filter(id=order_id, status='pending').first()
                if not order:
                    return ApiResponse.error(
                        error='Pending Order not found for payment.',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                order.status = 'completed'
                order.save()
                transaction['description'] = f'Payment for order {order.code}' if order_id else f'Payment for {payment_type}'
                school = School.objects.filter(id=school_id).first()
                if not school:
                    return ApiResponse.error(
                        error='School not found for order payment.',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                transaction['school_id'] = school_id
            else:
                return ApiResponse.error(
                    error='Invalid payment type',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            if request.user.role != 'admin':
                payer_wallet.balance -= amount
                payer_wallet.save()

            transaction['status'] = 'completed'

            # Create transaction record
            transaction_record = Transaction.objects.create(**transaction)

            # Send notifications
            Notification.objects.create(
                creator_id=request.user.id,
                title='Payment Alert',
                content=f'You have successfully made a payment of {payer_wallet.currency} {amount} for {payment_type}.',
                type='success',
                users=[str(payer_id)],
            )

            return ApiResponse.success(
                message=f'Payment {payment_type} made successfully.',
                data=TransactionRelationSerializer(transaction_record).data,
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error making payments: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

