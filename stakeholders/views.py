from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import StakeholderBasicSerializer, StakeholderRelationSerializer, TeachingDutySerializer, NonTeachingDutySerializer
from ulid import ULID
from .models import Stakeholder
from api.helpers import ApiResponse, Authorization, Utils
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School


# Create your views here.
class StakeholdersView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = StakeholderRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Stakeholder.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Stakeholder.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Stakeholder.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Stakeholders Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Stakeholders Retrieved Successfully'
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
            serializer = StakeholderBasicSerializer(data=data)
            if serializer.is_valid():
                data['school_id'] = data.get('school_id', request.user.school_id)
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Stakeholder Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class StakeholderDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, stakeholder_id):
        try:
            # Parse ULID - ULIDField stores as lowercase string
            try:
                ulid_obj = ULID.from_str(stakeholder_id.upper())
                stakeholder_id_str = str(ulid_obj).lower()  # Convert to lowercase to match ULIDField storage
            except (ValueError, TypeError):
                # Try direct lookup if ULID parsing fails
                stakeholder_id_str = stakeholder_id.lower()
            
            # First, try to get the stakeholder (will raise ObjectDoesNotExist if not found)
            try:
                stakeholder = Stakeholder.objects.get(id=stakeholder_id_str)
            except ObjectDoesNotExist:
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check if deleted (unless admin) - same logic as list view
            if stakeholder.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check school permissions (unless admin/moderator) - same logic as list view
            if request.user.role not in ['admin', 'moderator']:
                if not request.user.school_id:
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                # Check if stakeholder has a school_id and it matches user's school_id
                if not stakeholder.school_id or str(stakeholder.school_id) != str(request.user.school_id):
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            
            serializer = StakeholderRelationSerializer(stakeholder)
            return ApiResponse.success(
                data=serializer.data,
                message='Stakeholder Retrieved Successfully'
            )
        except (ValueError, TypeError) as error:
            # Handle invalid ULID format
            return ApiResponse.error(
                error='Invalid stakeholder ID format',
                http_status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, stakeholder_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            
            # Parse ULID - ULIDField stores as lowercase string
            try:
                ulid_obj = ULID.from_str(stakeholder_id.upper())
                stakeholder_id_str = str(ulid_obj).lower()
            except (ValueError, TypeError):
                stakeholder_id_str = stakeholder_id.lower()
            
            # Get stakeholder first
            try:
                stakeholder = Stakeholder.objects.get(id=stakeholder_id_str)
            except ObjectDoesNotExist:
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check school permissions (unless admin/moderator)
            if request.user.role not in ['admin', 'moderator']:
                if not request.user.school_id:
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                if str(stakeholder.school_id) != str(request.user.school_id):
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            
            data = request.data.copy()

            serializer = StakeholderBasicSerializer(stakeholder, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Stakeholder Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except (ValueError, TypeError) as error:
            # Handle invalid ULID format
            return ApiResponse.error(
                error='Invalid stakeholder ID format',
                http_status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, stakeholder_id):
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            # Parse ULID - ULIDField stores as lowercase string
            try:
                ulid_obj = ULID.from_str(stakeholder_id.upper())
                stakeholder_id_str = str(ulid_obj).lower()
            except (ValueError, TypeError):
                stakeholder_id_str = stakeholder_id.lower()
            
            # Get stakeholder first
            try:
                stakeholder = Stakeholder.objects.get(id=stakeholder_id_str)
            except ObjectDoesNotExist:
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check school permissions for moderators
            if request.user.role == 'moderator':
                if not request.user.school_id:
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                if str(stakeholder.school_id) != str(request.user.school_id):
                    return ApiResponse.error(
                        error='Stakeholder Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            
            if request.user.role == 'admin':
                stakeholder.delete()
            else:
                if stakeholder.is_deleted:
                    return ApiResponse.error(
                        error='Stakeholder already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                stakeholder.soft_delete()
            return ApiResponse.success(
                message='Stakeholder Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except (ValueError, TypeError) as error:
            # Handle invalid ULID format
            return ApiResponse.error(
                error='Invalid stakeholder ID format',
                http_status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AssignDutyView(APIView):
    def post(self, request):
        data = request.data.copy()
        duty_type = data.get('type', 'teaching')

        if duty_type not in ['teaching', 'non teaching']:
            return ApiResponse.error(error=f'{duty_type} is not a valid choice')

        serializer = TeachingDutySerializer(data=data)
        if duty_type == 'non teaching':
            serializer = NonTeachingDutySerializer(data=data)

        if serializer.is_valid():
            response_data = serializer.data
            response_data['creator_id'] = request.user.id

            found_stakeholder = Stakeholder.objects.get(id=response_data['stakeholder_id'])
            if not found_stakeholder:
                return ApiResponse.error(error='Stakeholder is not valid')

            if duty_type == 'teaching':
                found_stakeholder.teaching_duty = {
                    'creator_id': response_data['creator_id'] or None,
                    'class_grade': response_data['class_grade'] or None,
                    'subject': response_data['subject'] or None,
                    'day': response_data['date'] or None,
                    'period': response_data['period'] or None,
                    'classroom': response_data['classroom'] or None,
                    'created_at': response_data['created_at'] or None,
                }
            else:
                found_stakeholder.non_teaching_duty = {
                    'creator_id': response_data['creator_id'] or None,
                    'duty_type': response_data['duty_type'] or None,
                    'date': response_data['date'] or None,
                    'start_time': response_data['start_time'] or None,
                    'end_time': response_data['end_time'] or None,
                    'created_at': response_data['created_at'] or None,
                }
            found_stakeholder.save()

            return ApiResponse.success(
                data=StakeholderRelationSerializer(found_stakeholder).data,
                message='Duty Assigned Successfully'
            )
        return ApiResponse.error(http_data=serializer.errors)
