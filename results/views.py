from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .models import ExamResult
from .serializers import ExamResultSerializer
from api.helpers import ApiResponse, Authorization
from api.pagination import CustomPagination
from api.filters import QueryFilter
from rest_framework.generics import ListCreateAPIView
from schools.models import School
from stakeholders.models import Stakeholder


def _parent_ward_stakeholder_ids(request):
    """Return stakeholder IDs of the parent's children (wards). Empty if not a parent."""
    if request.user.role != 'parent':
        return []
    parent = Stakeholder.objects.filter(user_id=request.user.id, type='parent').first()
    if not parent or not parent.children:
        return []
    return list(parent.children)


class ExamResultView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = ExamResultSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        if self.request.user.role in ['admin', 'moderator']:
            queryset = ExamResult.objects.all()
        elif self.request.user.role == 'parent':
            ward_ids = _parent_ward_stakeholder_ids(self.request)
            if not ward_ids:
                queryset = ExamResult.objects.none()
            else:
                queryset = ExamResult.objects.filter(
                    school_id=self.request.user.school_id,
                    student_id__in=ward_ids
                )
        else:
            if self.request.user.school_id:
                queryset = ExamResult.objects.filter(school_id=self.request.user.school_id)
            else:
                queryset = ExamResult.objects.none()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Exam Results Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Exam Results Retrieved Successfully'
        )

    def post(self, request):
        school = School.objects.filter(id=request.user.school_id).first()
        is_valid_subscription = Authorization().subscription_verification(request.user, school)
        if not is_valid_subscription:
            return ApiResponse.error(
                error='Your subscription plan has expired. Please contact the administrator.',
                http_status=status.HTTP_403_FORBIDDEN
            )
        serializer = ExamResultSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            if request.data.get('school_id'):
                serializer.save(creator=request.user, school_id=request.data['school_id'])
            else:
                serializer.save(creator=request.user)
            return ApiResponse.success(
                data=serializer.data,
                message='Exam Result Submitted Successfully',
                http_status=status.HTTP_201_CREATED
            )
        return ApiResponse.error(http_data=serializer.errors, http_status=status.HTTP_400_BAD_REQUEST)


class ExamResultDetailView(APIView):
    def get(self, request, exam_result_id):
        exam_result = ExamResult.objects.filter(id=exam_result_id).first()
        if not exam_result:
            return ApiResponse.error(error='Exam result not found', http_status=status.HTTP_404_NOT_FOUND)
        serializer = ExamResultSerializer(exam_result)
        return ApiResponse.success(
            data=serializer.data,
            message='Exam Result Retrieved Successfully'
        )

    def put(self, request, exam_result_id):
        school = School.objects.filter(id=request.user.school_id).first()
        is_valid_subscription = Authorization().subscription_verification(request.user, school)
        if not is_valid_subscription:
            return ApiResponse.error(
                error='Your subscription plan has expired. Please contact the administrator.',
                http_status=status.HTTP_403_FORBIDDEN
            )
        exam_result = ExamResult.objects.filter(id=exam_result_id).first()
        if not exam_result:
            return ApiResponse.error(error='Exam result not found', http_status=status.HTTP_404_NOT_FOUND)
        serializer = ExamResultSerializer(exam_result, data=request.data, partial=True)
        if serializer.is_valid():
            if request.data.get('school_id'):
                serializer.save(updated_by=request.user, school_id=request.data['school_id'])
            else:
                serializer.save(updated_by=request.user)
            return ApiResponse.success(
                data=serializer.data,
                message='Exam result updated successfully',
                http_status=status.HTTP_200_OK
            )
        return ApiResponse.error(http_data=serializer.errors, http_status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, exam_result_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        exam_result = ExamResult.objects.filter(id=exam_result_id).first()
        if not exam_result:
            return ApiResponse.error(error='Exam result not found', http_status=status.HTTP_404_NOT_FOUND)
        exam_result.delete()
        return ApiResponse.success(
            message='Exam result deleted successfully'
        )


class RecordExamResultView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        school = School.objects.filter(id=request.user.school_id).first()
        is_valid_subscription = Authorization().subscription_verification(request.user, school)
        if not is_valid_subscription:
            return ApiResponse.error(
                error='Your subscription plan has expired. Please contact the administrator.',
                http_status=status.HTTP_403_FORBIDDEN
            )

        data = request.data.copy()
        exam_results = data.get('results')
        successful_results = []

        if not exam_results:
            return ApiResponse.error(
                http_status=status.HTTP_400_BAD_REQUEST,
                error='No exam results provided'
            )
        # print(f'Received {len(exam_results)} exam results for recording')

        for result in exam_results:
            try:
                # print(f'Recording exam result: {result}')
                serializer = ExamResultSerializer(data=result, context={'request': request})
                if serializer.is_valid():
                    if result['school_id']:
                        saved_result = serializer.save(creator=request.user, school_id=result['school_id'])
                    else:
                        saved_result = serializer.save(creator=request.user)
                    # print(f'Exam result saved: {saved_result}')
                    successful_results.append(serializer.data)
                else:
                    print(f'Serializer errors: {serializer.errors}')
            except Exception as e:
                print(f'Record exam result error: {str(e)}')

        # print(f'Successfully recorded {len(successful_results)} exam results out of {len(exam_results)} attempts')
        return ApiResponse.success(
            data=successful_results,
            message='Exam results recorded successfully',
            http_status=status.HTTP_201_CREATED
        )
