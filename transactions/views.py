from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import TransactionBasicSerializer, TransactionRelationSerializer
from ulid import ULID
from .models import Transaction
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from users.models import CustomUser
from wallets.models import Wallet
from transactions.services import PaymentService
from django.http import HttpResponseRedirect
from django.conf import settings
from notifications.models import Notification
from decimal import Decimal
from api.permissions import HasPermission
from stakeholders.models import Stakeholder

frontend_url = settings.FRONTEND_URL


def _parent_ward_user_ids(request):
    """Return user IDs of the parent's children (wards). Empty if not a parent."""
    if request.user.role != 'parent':
        return []
    parent = Stakeholder.objects.filter(user_id=request.user.id, type='parent').first()
    if not parent or not parent.children:
        return []
    wards = Stakeholder.objects.filter(id__in=parent.children, type='student')
    return list(wards.values_list('user_id', flat=True))


def verify_ids(request, data, state='update'):
    school_id = data.get('school_id')
    wallet_id = data.get('wallet_id')
    receiver_id = data.get('receiver_id')

    save_params = {}

    if state == 'create':
        save_params['creator_id'] = request.user.id
    else:
        save_params['updated_by_id'] = request.user.id

    if school_id:
        found_school = School.objects.filter(id=school_id).first()
        if not found_school:
            return False, 'School does not exist'
        save_params['school_id'] = school_id

    if wallet_id:
        found_wallet = Wallet.objects.filter(id=wallet_id).first()
        if not found_wallet:
            return False, 'Wallet does not exist'
        save_params['wallet_id'] = wallet_id

    if receiver_id:
        found_receiver = CustomUser.objects.filter(id=receiver_id).first()
        if not found_receiver:
            return False, 'Receiver User does not exist'
        save_params['receiver_id'] = receiver_id

    return True, save_params


# Create your views here.
class TransactionsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = TransactionRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        user_id = self.request.query_params.get('user_id')
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Transaction.objects.all()
            if user_id:
                wallet = Wallet.objects.filter(user_id=user_id).first()
                if wallet:
                    queryset = queryset.filter(wallet_id=wallet.id)
                else:
                    queryset = queryset.none()
        elif self.request.user.role == 'parent' and user_id:
            ward_user_ids = _parent_ward_user_ids(self.request)
            if user_id not in [str(uid) for uid in ward_user_ids if uid]:
                queryset = Transaction.objects.none()
            else:
                wallet = Wallet.objects.filter(user_id=user_id).first()
                if wallet:
                    queryset = Transaction.objects.filter(wallet_id=wallet.id)
                else:
                    queryset = Transaction.objects.none()
        else:
            school = School.objects.filter(id=self.request.user.school_id).first()
            if school and 'get' in HasPermission.TransactionView.__dict__ and HasPermission.TransactionView.get in self.request.user.permissions:
                queryset = Transaction.objects.filter(school_id=school.id)
            else:
                found_wallet = Wallet.objects.filter(user_id=self.request.user.id).first()
                if found_wallet:
                    queryset = Transaction.objects.filter(wallet_id=found_wallet.id)
                else:
                    queryset = Transaction.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Transaction Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data=serializer.data,
            message='Transaction Retrieved Successfully'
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
            serializer = TransactionBasicSerializer(data=data)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data, state='create')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Transaction Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating transaction: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TransactionDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, transaction_id):
        try:
            ulid_obj = ULID.from_str(transaction_id.upper())
            transaction = Transaction.objects.get(id=str(ulid_obj))
            if not transaction:
                return ApiResponse.error(
                    error='Transaction Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            if transaction.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Transaction already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            serializer = TransactionRelationSerializer(transaction)
            return ApiResponse.success(
                data=serializer.data,
                message='Transaction Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Transaction Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving transaction: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, transaction_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(transaction_id.upper())
            transaction = Transaction.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = TransactionBasicSerializer(transaction, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Transaction Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Transaction Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating transaction: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, transaction_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(transaction_id.upper())
            transaction = Transaction.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                transaction.delete()
            else:
                if transaction.is_deleted:
                    return ApiResponse.error(
                        error='Transaction already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                transaction.soft_delete()
            return ApiResponse.success(
                message='Transaction Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Transaction Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting transaction: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PaymentView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            amount = data.get("amount")
            school_id = data.get("school_id")
            receiver_id = data.get("receiver_id")
            sender_id = data.get("sender_id", request.user.id)
            payment_gateway = data.get("payment_gateway", "paystack")
            payment_type = data.get("payment_type", "payment")

            if not amount or amount < 100:
                return ApiResponse.error(
                    error="Amount should be a minimum of 100.",
                    http_status=400
                )

            transaction = {
                'creator_id': request.user.id,
                'payment_type': payment_type,
                'payment_method': 'online',
                'amount': amount,
                'transaction_type': 'income',
                'description': f'{payment_gateway} payment initialization',
                'status': "pending",
                'channel': payment_gateway
            }

            if not sender_id:
                sender_id = request.user.id

            sender = CustomUser.objects.filter(id=sender_id).first()
            sender_wallet = Wallet.objects.filter(user_id=sender.id).first()

            if sender_wallet:
                transaction['wallet_id'] = sender_wallet.id

            if receiver_id:
                transaction['receiver_id'] = receiver_id

            if not school_id:
                school_id = request.user.school_id

            school = School.objects.filter(id=school_id).first()
            if school:
                transaction['school_id'] = school.id

            # Initialize Payload
            payload = {
                "email": sender.email,
                "amount": int(amount * 100),  # Convert to kobo
                "payment_gateway": payment_gateway,
            }
            payment_service = PaymentService()
            payment_response = payment_service.initialize_transaction(payload)

            transaction['reference'] = payment_response["data"]["reference"]
            transaction['authorization_url'] = payment_response["data"]["authorization_url"]
            transaction['access_code'] = payment_response["data"]["access_code"]

            # Save transaction in the database
            transaction_record = Transaction.objects.create(**transaction)

            return ApiResponse.success(
                message="Transaction initialized successfully.",
                data=TransactionRelationSerializer(transaction_record).data,
            )
        except Exception as error:
            return ApiResponse.error(
                error=f"Error initializing payment: {str(error)}",
                http_status=500
            )


class PaymentCallbackView(APIView):
    def get(self, request):
        reference = request.query_params.get('reference')
        transaction_id = request.query_params.get('transaction_id')
        query_status = request.query_params.get('status')
        tx_ref = request.query_params.get('tx_ref ')
        data = {
            'transaction_id': transaction_id,
            'status': query_status,
            'tx_ref': tx_ref,
            'reference': reference
        }
        print(f'Callback Response: {data}')
        transaction = Transaction.objects.filter(reference=reference).first()
        if not transaction:
            print(f"Transaction not found.")
            return HttpResponseRedirect(f'{frontend_url}/verify-payment?reference=null')
        transaction.status = 'failed'
        transaction.save()
        try:
            payment_service = PaymentService()
            response = payment_service.verify_paystack_transaction(reference)
            if response:
                # print(f"Transaction verification response: {response}")
                actual_amount = response.get('data', {}).get('amount', 0) / 100  # Convert kobo to naira
                actual_currency = response.get('data', {}).get('currency', 'NGN')
                if transaction:
                    transaction.status = 'completed'
                    transaction.amount = actual_amount
                    transaction.currency = actual_currency
                    transaction.save()
                    wallet_user_id = transaction.receiver_id
                    if not wallet_user_id:
                        wallet_user_id = transaction.creator_id
                    wallet = Wallet.objects.filter(user_id=wallet_user_id).first()
                    if transaction.payment_type == 'deposit' and wallet:
                        wallet.balance += Decimal(actual_amount)
                        wallet.save()

                        # Send notifications
                        Notification.objects.create(
                            creator_id=transaction.creator_id,
                            title='Deposit Acknowledgment',
                            content=f"Your wallet has been credited with {actual_currency} {Decimal(actual_amount)} from transaction {transaction.reference}.",
                            type='success',
                            users=[str(wallet_user_id)],
                        )

                    return HttpResponseRedirect(f'{frontend_url}/verify-payment?reference={reference}')
        except Exception as error:
            print(f"Error verifying transaction: {str(error)}")
            return HttpResponseRedirect(f'{frontend_url}/verify-payment?reference=null')

    def post(self, request):
        try:
            data = request.data
            reference = data.get("reference")
            if not reference:
                return ApiResponse.error(
                    error=f"Transaction Reference is required.",
                    http_status=400
                )
            transaction = Transaction.objects.filter(reference=reference).first()
            if not transaction:
                return ApiResponse.error(
                    error=f"Transaction with reference {reference} not found.",
                    http_status=404
                )
            if transaction.status != "completed":
                return ApiResponse.error(
                    error="Transaction is not completed yet.",
                    http_status=400
                )
            return ApiResponse.success(
                message="Transaction verified successfully.",
                data=TransactionRelationSerializer(transaction).data,
            )
        except Exception as error:
            return ApiResponse.error(
                error=f"Error verifying transaction: {str(error)}",
                http_status=500
            )


class TransferMoneyView(APIView):
    def post(self, request):
        data = request.data
        name = data.get("name")
        account_number = data.get("account_number")
        bank_code = data.get("bank_code")
        amount = data.get("amount")
        reason = data.get("reason", "Salary payment")

        payment_service = PaymentService()

        recipient_data = payment_service.create_paystack_transfer_recipient(
            name=name,
            account_number=account_number,
            bank_code=bank_code,  # GTBank code (check Paystack docs)
        )

        if not recipient_data.get("status"):
            return ApiResponse.error(
                error="Failed to create transfer recipient",
                http_status=400,
                http_data=recipient_data
            )

        recipient_code = recipient_data["data"]["recipient_code"]

        # Now initiate transfer
        transfer_data = payment_service.initiate_paystack_transfer(
            amount=amount,
            recipient_code=recipient_code,
            reason=reason,
        )

        if not transfer_data.get("status"):
            return ApiResponse.error(
                error="Failed to initiate transfer",
                http_status=400,
                http_data=transfer_data
            )

        # If OTP is required, finalize transfer
        if transfer_data["data"]["requires_otp"]:
            otp = request.data.get("otp")  # Get OTP from user input
            finalize_data = PaymentService.finalize_transfer(
                transfer_code=transfer_data["data"]["transfer_code"],
                otp=otp,
            )

            if not finalize_data.get("status"):
                return ApiResponse.error(
                    error="Failed to finalize transfer",
                    http_status=400
                )

        return ApiResponse.success(
            message="Transfer initiated successfully",
            data=transfer_data["data"],
        )
