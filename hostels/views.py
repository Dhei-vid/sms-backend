from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import HostelBasicSerializer, HostelRelationSerializer
from ulid import ULID
from .models import Hostel
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from stakeholders.models import Stakeholder
from wallets.models import Wallet
from users.models import CustomUser
from datetime import datetime
from transactions.models import Transaction
from notifications.models import Notification


def verify_ids(request, data, state='update'):
    school_id = data.get('school_id')
    warden_id = data.get('warden_id')

    if state == 'create' and not school_id:
        return False, 'School is required for creating hostel'

    save_params = {}

    if school_id:
        found_school = School.objects.filter(id=school_id).first()
        if not found_school:
            return False, 'School does not exist'
        save_params['school_id'] = school_id

    if warden_id:
        found_warden = Stakeholder.objects.filter(id=warden_id, type='staff').first()
        if not found_warden:
            return False, 'Warden Staff does not exist'
        save_params['warden_id'] = warden_id

    if state == 'create':
        save_params['creator_id'] = request.user.id
    else:
        save_params['updated_by_id'] = request.user.id

    return True, save_params


# Create your views here.
class HostelsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = HostelRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        # queryset = Hostel.objects.all()
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Hostel.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Hostel.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Hostel.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Hostels Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Hostels Retrieved Successfully'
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
            serializer = HostelBasicSerializer(data=data)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data, state='create')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Hostel Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating hostel: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class HostelDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, hostel_id):
        try:
            ulid_obj = ULID.from_str(hostel_id.upper())
            hostel = Hostel.objects.get(id=str(ulid_obj))
            if not hostel:
                return ApiResponse.error(
                    error='Hostel Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = HostelRelationSerializer(hostel)
            return ApiResponse.success(
                data=serializer.data,
                message='Hostel Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Hostel Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving hostel: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, hostel_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(hostel_id.upper())
            hostel = Hostel.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = HostelBasicSerializer(hostel, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Hostel Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Hostel Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating hostel: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, hostel_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(hostel_id.upper())
            hostel = Hostel.objects.get(id=str(ulid_obj))
            hostel.delete()
            return ApiResponse.success(
                message='Hostel Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Hostel Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting hostel: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AssignHostelView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            stakeholder_id = data.get("stakeholder_id")
            hostel_id = data.get("hostel_id")
            room = data.get("room")
            payer_id = data.get('payer_id', request.user.id)
            amount = data.get('amount')

            if not stakeholder_id or not hostel_id or not room:
                return ApiResponse.error(
                    error='Enter value for all required fields: room, hostel and stakeholder',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            found_stakeholder = Stakeholder.objects.get(id=stakeholder_id)
            if not found_stakeholder:
                return ApiResponse.error(
                    error='Enter valid value for stakeholder',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            found_school = School.objects.filter(id=found_stakeholder.school_id).first()
            found_hostel = Hostel.objects.get(id=hostel_id, school_id=found_school.id)
            if not found_hostel:
                return ApiResponse.error(
                    error='Enter valid value for hostel',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            # Check if the seat is in found_transport.seats
            if room not in found_hostel.rooms:
                return ApiResponse.error(
                    error='The selected room is not available in this hostel',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            # Initialize assignees if not already done
            if not found_hostel.assignees:
                found_hostel.assignees = []

            # Check if the seat is already assigned
            if any(assignee.get('room') == room for assignee in found_hostel.assignees):
                return ApiResponse.error(
                    error='The selected room is already assigned to another stakeholder',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            if request.user.role != 'admin' and request.user.role != 'moderator':
                if not payer_id:
                    payer_id = request.user.id

                payer = CustomUser.objects.filter(id=payer_id).first()
                payer_wallet = Wallet.objects.filter(user_id=payer.id).first()

                if not payer and not payer_wallet:
                    return ApiResponse.error(
                        error='You are not authorized to assign hostel',
                        http_status=status.HTTP_403_FORBIDDEN
                    )
                if not amount:
                    return ApiResponse.error(
                        error='Amount is required for hostel assignment',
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
                    description='Hostel Assignment Fee',
                )

            # Update the stakeholder's hostel details
            found_stakeholder.hostel = {
                'hostel_id': found_hostel.id,
                'room': room,
                'amount_paid': '1500.00',
                'date_assigned': datetime.now().isoformat(),
            }
            found_stakeholder.save()

            # Add the room and stakeholder_id to found_hostel.assignees
            found_hostel.assignees.append({
                'room': room,
                'stakeholder_id': stakeholder_id
            })
            found_hostel.save()

            Notification.objects.create(
                creator_id=request.user.id,
                title='Hostel Room Assigned',
                content=f'You have been assigned room {room} in hostel {found_hostel.name}.',
                type='success',
                users=[str(found_stakeholder.user_id)],
            )

            return ApiResponse.success(
                data=HostelRelationSerializer(found_hostel).data,
                message='Hostel Room Assigned Successfully'
            )
        except Exception as error:
            print(f"Error assigning hostel room: {str(error)}")
            return ApiResponse.error(
                error=f'Error assigning hostel room: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

