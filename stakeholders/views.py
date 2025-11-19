from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import StakeholderBasicSerializer, StakeholderRelationSerializer
from ulid import ULID
from .models import Stakeholder
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from users.models import CustomUser


def verify_ids(request, data, state='update'):
    school_id = data.get('school_id')
    user_id = data.get('user_id')
    guardian_id = data.get('guardian_id')

    if state == 'create' and not user_id:
        return False, 'User ID is required for updating stakeholder'

    save_params = {}

    if user_id:
        found_user = CustomUser.objects.filter(id=user_id).first()
        if not found_user:
            return False, 'User does not exist'
        save_params['user_id'] = user_id

    if state == 'create':
        save_params['creator_id'] = request.user.id
    else:
        save_params['updated_by_id'] = request.user.id

    if school_id:
        found_school = School.objects.filter(id=school_id).first()
        if not found_school:
            return False, 'School does not exist'
        save_params['school_id'] = school_id

    if guardian_id:
        found_guardian = Stakeholder.objects.filter(id=guardian_id).first()
        if not found_guardian:
            return False, 'Guardian does not exist'
        if found_guardian.type != 'parent':
            return False, 'Guardian must be a parent type stakeholder'
        save_params['guardian_id'] = guardian_id

    return True, save_params


# Create your views here.
class StakeholdersView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = StakeholderRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        # queryset = Stakeholder.objects.all()
        if self.request.user.role in ['admin', 'moderator']:
            queryset = Stakeholder.objects.all()
        else:
            if self.request.user.school_id:
                queryset = Stakeholder.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = Stakeholder.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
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
                is_valid, result = verify_ids(request, data, state='create')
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
            ulid_obj = ULID.from_str(stakeholder_id.upper())
            stakeholder = Stakeholder.objects.get(id=str(ulid_obj))
            if not stakeholder:
                return ApiResponse.error(
                    error='Stakeholder Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = StakeholderRelationSerializer(stakeholder)
            return ApiResponse.success(
                data=serializer.data,
                message='Stakeholder Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Stakeholder Not Found',
                http_status=status.HTTP_404_NOT_FOUND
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
            ulid_obj = ULID.from_str(stakeholder_id.upper())
            stakeholder = Stakeholder.objects.get(id=str(ulid_obj))
            # if request.user.role not in ['admin', 'moderator'] and request.user.id != stakeholder.user_id:
            #     return ApiResponse.error(
            #         error='You do not have permission to update this resource',
            #         http_status=status.HTTP_403_FORBIDDEN
            #     )
            data = request.data.copy()

            serializer = StakeholderBasicSerializer(stakeholder, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Stakeholder Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Stakeholder Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, stakeholder_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(stakeholder_id.upper())
            stakeholder = Stakeholder.objects.get(id=str(ulid_obj))
            stakeholder.delete()
            return ApiResponse.success(
                message='Stakeholder Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Stakeholder Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting stakeholder: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
