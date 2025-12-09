from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import (
    CbtExamBasicSerializer, CbtExamRelationSerializer, CbtResultBasicSerializer,
    CbtResultRelationSerializer, CbtQuestionBasicSerializer, CbtQuestionRelationSerializer
)
from ulid import ULID
from .models import CbtResult, CbtExam, CbtQuestion
from api.helpers import ApiResponse, Authorization, Utils
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from notifications.models import Notification
from django.conf import settings

app_env = settings.APP_ENVIRONMENT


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
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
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
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            data = request.data.copy()
            serializer = CbtExamBasicSerializer(data=data)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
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
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(cbt_exam_id.upper())
            cbt_exam = CbtExam.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = CbtExamBasicSerializer(cbt_exam, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data)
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
            if request.user.role == 'admin':
                cbt_exam.delete()
            else:
                if cbt_exam.is_deleted:
                    return ApiResponse.error(
                        error='Cbt Exam already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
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
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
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
            if request.user.role != 'admin' and not is_valid_subscription:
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
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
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
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(cbt_result_id.upper())
            cbt_result = CbtResult.objects.get(id=str(ulid_obj))
            data = request.data.copy()
            serializer = CbtResultBasicSerializer(cbt_result, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data)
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
            if request.user.role == 'admin':
                cbt_result.delete()
            else:
                if cbt_result.is_deleted:
                    return ApiResponse.error(
                        error='Cbt Result already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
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


class CbtQuestionsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = CbtQuestionRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = CbtQuestion.objects.all()
        else:
            if self.request.user.school_id:
                queryset = CbtQuestion.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = CbtQuestion.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Cbt Questions Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Cbt Questions Retrieved Successfully'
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
            serializer = CbtQuestionBasicSerializer(data=data)
            if serializer.is_valid():
                data['school_id'] = data.get('school_id', request.user.school_id)
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Cbt Question Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating cbt question: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CbtQuestionDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, cbt_question_id):
        try:
            ulid_obj = ULID.from_str(cbt_question_id.upper())
            cbt_question = CbtQuestion.objects.get(id=str(ulid_obj))
            if not cbt_question:
                return ApiResponse.error(
                    error='Cbt Question Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            if cbt_question.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Cbt Question already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            serializer = CbtQuestionRelationSerializer(cbt_question)
            return ApiResponse.success(
                data=serializer.data,
                message='Cbt Question Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Cbt Question Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving cbt question: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, cbt_question_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(cbt_question_id.upper())
            cbt_question = CbtQuestion.objects.get(id=str(ulid_obj))
            if cbt_question.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Cbt Question already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()
            serializer = CbtQuestionBasicSerializer(cbt_question, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Cbt Question Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Cbt Question Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating cbt question: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, cbt_question_id):
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(cbt_question_id.upper())
            cbt_question = CbtQuestion.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                cbt_question.delete()
            else:
                if cbt_question.is_deleted:
                    return ApiResponse.error(
                        error='Cbt Question already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                cbt_question.soft_delete()
            return ApiResponse.success(
                message='Cbt Question Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Cbt Question Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting cbt question: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
