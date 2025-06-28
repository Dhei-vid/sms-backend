from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import TransactionBasicSerializer, TransactionRelationSerializer
from ulid import ULID
from .models import Transaction
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from users.models import CustomUser
from wallets.models import Wallet
from django.db import transaction as db_transaction
from transactions.services import PaymentService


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
        user = self.request.user
        if user.role == 'moderator':
            queryset = Transaction.objects.filter(school_id=user.school_id)
        elif user.role == 'admin':
            queryset = Transaction.objects.all()
        else:
            found_wallet = Wallet.objects.filter(user_id=self.request.user.id).first()
            if not found_wallet:
                return ApiResponse.error(
                    error='No Wallet for the current user.',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            queryset = Transaction.objects.filter(wallet_id=found_wallet.id)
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
                message='Transaction Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Transaction Retrieved Successfully'
        )

    def post(self, request):
        try:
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
        try:
            ulid_obj = ULID.from_str(transaction_id.upper())
            transaction = Transaction.objects.get(id=str(ulid_obj))
            transaction.delete()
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

    def put(self, request, transaction_id):
        try:
            transaction = Transaction.objects.filter(id=transaction_id).first()
            if not transaction:
                return ApiResponse.error(
                    error="Transaction not found.",
                    http_status=404
                )

            paystack_service = PaymentService()
            paystack_response = paystack_service.verify_transaction(transaction.reference)

            if paystack_response["data"]["status"] == "success":
                with db_transaction.atomic():
                    transaction.status = "completed"
                    transaction.save()

                    # Wire transfer to school's bank details
                    school = transaction.school
                    if not school.bank_account or not school.bank_name:
                        return ApiResponse.error(
                            error="School bank details are missing.",
                            http_status=400
                        )

                    # Simulate wire transfer (replace with actual implementation)
                    # Example: WireTransferService.transfer(amount, school.bank_account, school.bank_name)

                return ApiResponse.success(
                    message="Transaction completed successfully.",
                    data={"transaction_id": transaction.id},
                )
            else:
                return ApiResponse.error(
                    error="Transaction verification failed.",
                    http_status=400
                )
        except Exception as error:
            return ApiResponse.error(
                error=f"Error completing payment: {str(error)}",
                http_status=500
            )
