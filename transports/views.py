from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import TransportBasicSerializer, TransportRelationSerializer
from ulid import ULID
from .models import Transport
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from stakeholders.models import Stakeholder
from datetime import datetime
from wallets.models import Wallet
from users.models import CustomUser
from transactions.models import Transaction
from notifications.models import Notification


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
        # queryset = Transport.objects.all()
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Transport.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Transport.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Transport.objects.none()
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
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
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
            print(f"Error creating transport: {str(error)}")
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
            print(f"Error retrieving transport: {str(error)}")
            return ApiResponse.error(
                error=f'Error retrieving transport: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, transport_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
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
            print(f"Error updating transport: {str(error)}")
            return ApiResponse.error(
                error=f'Error updating transport: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, transport_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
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
            print(f"Error deleting transport: {str(error)}")
            return ApiResponse.error(
                error=f'Error deleting transport: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AssignTransportView(APIView):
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
            data = request.data
            stakeholder_id = data.get("stakeholder_id")
            transport_id = data.get("transport_id")
            seat = data.get("seat")
            payer_id = data.get('payer_id', request.user.id)
            amount = data.get('amount')

            if not stakeholder_id or not transport_id or not seat:
                return ApiResponse.error(
                    error='Enter value for all required fields: seat, bus and stakeholder',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            found_stakeholder = Stakeholder.objects.get(id=stakeholder_id)
            if not found_stakeholder:
                return ApiResponse.error(
                    error='Enter valid value for stakeholder',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            found_school = School.objects.filter(id=found_stakeholder.school_id).first()
            found_transport = Transport.objects.get(id=transport_id, school_id=found_school.id)
            if not found_transport:
                return ApiResponse.error(
                    error='Enter valid value for bus',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            # Check if the seat is in found_transport.seats
            if seat not in found_transport.seats:
                return ApiResponse.error(
                    error='The selected seat is not available in this transport means',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            # Initialize assignees if not already done
            if not found_transport.assignees:
                found_transport.assignees = []

            # Check if the seat is already assigned
            if any(assignee.get('seat') == seat for assignee in found_transport.assignees):
                return ApiResponse.error(
                    error='The selected seat is already assigned to another stakeholder',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            if request.user.role != 'admin' and request.user.role != 'moderator':
                if not payer_id:
                    payer_id = request.user.id

                payer = CustomUser.objects.filter(id=payer_id).first()
                payer_wallet = Wallet.objects.filter(user_id=payer.id).first()

                if not payer and not payer_wallet:
                    return ApiResponse.error(
                        error='You are not authorized to assign transport',
                        http_status=status.HTTP_403_FORBIDDEN
                    )
                if not amount:
                    return ApiResponse.error(
                        error='Amount is required for transport assignment',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                if not payer_wallet or payer_wallet.balance < amount:
                    return ApiResponse.error(
                        error='Insufficient balance in your wallet',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                payer_wallet.balance -= amount
                payer_wallet.save()

                # Create transaction record
                Transaction.objects.create(
                    creator_id=request.user.id,
                    receiver_id=payer_id,
                    payment_type='payment',
                    payment_method='manual',
                    amount=amount,
                    status='completed',
                    wallet_id=payer_wallet.id,
                    transaction_type='expense',
                    description='Bus Assignment Fee',
                )

            # Update the stakeholder's transport details
            found_stakeholder.transport = {
                'transport_id': found_transport.id,
                'seat': seat,
                'amount_paid': '1500.00',
                'date_assigned': datetime.now().isoformat(),
            }
            found_stakeholder.save()

            # Add the seat and stakeholder_id to found_transport.assignees
            found_transport.assignees.append({
                'seat': seat,
                'stakeholder_id': stakeholder_id
            })
            found_transport.save()

            Notification.objects.create(
                creator_id= request.user.id,
                title='Bus Seat Assigned',
                content=f'You have been assigned seat {seat} in bus {found_transport.number}.',
                type='success',
                users=[str(found_stakeholder.user_id)],
            )

            return ApiResponse.success(
                data=TransportRelationSerializer(found_transport).data,
                message='Bus Assigned Successfully'
            )
        except Exception as error:
            print(f"Error assigning bus seat: {str(error)}")
            return ApiResponse.error(
                error=f'Error assigning bus seat: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

