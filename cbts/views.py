from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import CbtExamBasicSerializer, CbtExamRelationSerializer, CbtResultBasicSerializer, CbtResultRelationSerializer
from ulid import ULID
from .models import CbtResult, CbtExam
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from stakeholders.models import Stakeholder
from users.models import CustomUser
from notifications.models import Notification
from django.conf import settings

app_env = settings.APP_ENVIRONMENT


def verify_ids(request, data, state='update'):
    school_id = data.get('school_id')
    user_id = data.get('user_id')
    exam_id = data.get('exam_id')
    stakeholder_id = data.get('stakeholder_id')

    save_params = {}

    if school_id:
        found_school = School.objects.filter(id=school_id).first()
        if not found_school:
            return False, 'School does not exist'
        save_params['school_id'] = school_id

    if stakeholder_id:
        found_stakeholder = Stakeholder.objects.filter(id=stakeholder_id).first()
        if not found_stakeholder:
            return False, 'Stakeholder does not exist'
        save_params['stakeholder_id'] = stakeholder_id

    if user_id:
        found_user = CustomUser.objects.filter(id=user_id).first()
        if found_user:
            save_params['user_id'] = user_id
        else:
            save_params['user_id'] = request.user.id

    if exam_id:
        found_exam = CbtExam.objects.filter(id=exam_id).first()
        if not found_exam:
            return False, 'Cbt Exam does not exist'
        save_params['exam_id'] = exam_id

    if state == 'create':
        save_params['creator_id'] = request.user.id
    else:
        save_params['updated_by_id'] = request.user.id

    return True, save_params


# Create your views here.
class CbtExamsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = CbtExamRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        # queryset = CbtExam.objects.all()
        if self.request.user.role in ['admin', 'moderator']:
            queryset = CbtExam.objects.all()
        else:
            if self.request.user.school_id:
                queryset = CbtExam.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = CbtExam.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Cbt Exams Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Cbt Exams Retrieved Successfully'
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
            serializer = CbtExamBasicSerializer(data=data)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data, state='create')
                if not is_valid:
                    if app_env == 'development':
                        print(f"Error creating cbt exam: {result}")
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Cbt Exam Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            if app_env == 'development':
                print(f"Error creating cbt exam: {str(error)}")
            return ApiResponse.error(
                error=f'Error creating cbt exam: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CbtExamDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, cbt_exam_id):
        try:
            ulid_obj = ULID.from_str(cbt_exam_id.upper())
            cbt_exam = CbtExam.objects.get(id=str(ulid_obj))
            if not cbt_exam:
                if app_env == 'development':
                    print(f"Cbt Exam with ID {cbt_exam_id} does not exist.")
                return ApiResponse.error(
                    error='Cbt Exam Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = CbtExamRelationSerializer(cbt_exam)
            return ApiResponse.success(
                data=serializer.data,
                message='Cbt Exam Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            if app_env == 'development':
                print(f"Cbt Exam with ID {cbt_exam_id} does not exist.")
            return ApiResponse.error(
                error='Cbt Exam Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            if app_env == 'development':
                print(f"Error retrieving cbt exam: {str(error)}")
            return ApiResponse.error(
                error=f'Error retrieving cbt exam: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, cbt_exam_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(cbt_exam_id.upper())
            cbt_exam = CbtExam.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = CbtExamBasicSerializer(cbt_exam, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data)
                if not is_valid:
                    if app_env == 'development':
                        print(f"Error updating cbt exam: {result}")
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Cbt Exam Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Cbt Exam Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            if app_env == 'development':
                print(f"Error updating cbt exam: {str(error)}")
            return ApiResponse.error(
                error=f'Error updating cbt exam: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, cbt_exam_id):
        try:
            ulid_obj = ULID.from_str(cbt_exam_id.upper())
            cbt_exam = CbtExam.objects.get(id=str(ulid_obj))
            cbt_exam.delete()
            return ApiResponse.success(
                message='Cbt Exam Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            if app_env == 'development':
                print(f"Cbt Exam with ID {cbt_exam_id} does not exist.")
            return ApiResponse.error(
                error='Cbt Exam Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            if app_env == 'development':
                print(f"Error deleting cbt exam: {str(error)}")
            return ApiResponse.error(
                error=f'Error deleting cbt exam: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CbtResultsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = CbtResultRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = CbtResult.objects.all()
        else:
            if self.request.user.school_id:
                queryset = CbtResult.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = CbtResult.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Cbt Results Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Cbt Results Retrieved Successfully'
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
            serializer = CbtResultBasicSerializer(data=data)
            found_exam = CbtExam.objects.filter(id=data.get('exam_id')).first()
            if not found_exam:
                if app_env == 'development':
                    print(f"Cbt Exam with ID {data.get('exam_id')} does not exist.")
                return ApiResponse.error(
                    error='Cbt Exam does not exist',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data, state='create')
                if not is_valid:
                    if app_env == 'development':
                        print(f"Error creating cbt result: {result}")
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                found_exam.completed = True
                found_exam.save()

                Notification.objects.create(
                    creator_id=request.user.id,
                    title='Cbt Result Completed',
                    content=f'Cbt Result for {found_exam.title} has been completed. And the score is {result.get("score")}. Please review the result.',
                    type='info',
                    users=[str(data.get('user_id'))],
                )

                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Cbt Result Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            if app_env == 'development':
                print(f"Error creating cbt result: {str(error)}")
            return ApiResponse.error(
                error=f'Error creating cbt result: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CbtResultDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, cbt_result_id):
        try:
            ulid_obj = ULID.from_str(cbt_result_id.upper())
            cbt_result = CbtResult.objects.get(id=str(ulid_obj))
            if not cbt_result:
                if app_env == 'development':
                    print(f"Cbt Result with ID {cbt_result_id} does not exist.")
                return ApiResponse.error(
                    error='Cbt Result Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = CbtResultRelationSerializer(cbt_result)
            return ApiResponse.success(
                data=serializer.data,
                message='Cbt Result Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            if app_env == 'development':
                print(f"Cbt Result with ID {cbt_result_id} does not exist.")
            return ApiResponse.error(
                error='Cbt Result Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            if app_env == 'development':
                print(f"Error retrieving cbt result: {str(error)}")
            return ApiResponse.error(
                error=f'Error retrieving cbt result: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, cbt_result_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(cbt_result_id.upper())
            cbt_result = CbtResult.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = CbtResultBasicSerializer(cbt_result, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = verify_ids(request, data)
                if not is_valid:
                    if app_env == 'development':
                        print(f"Error updating cbt result: {result}")
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                return ApiResponse.success(
                    data=serializer.data,
                    message='Cbt Result Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Cbt Result Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            if app_env == 'development':
                print(f"Error updating cbt result: {str(error)}")
            return ApiResponse.error(
                error=f'Error updating cbt result: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, cbt_result_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(cbt_result_id.upper())
            cbt_result = CbtResult.objects.get(id=str(ulid_obj))
            cbt_result.delete()
            return ApiResponse.success(
                message='Cbt Result Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            if app_env == 'development':
                print(f"Cbt Result with ID {cbt_result_id} does not exist.")
            return ApiResponse.error(
                error='Cbt Result Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            if app_env == 'development':
                print(f"Error deleting cbt result: {str(error)}")
            return ApiResponse.error(
                error=f'Error deleting cbt result: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
