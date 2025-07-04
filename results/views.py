from rest_framework.views import APIView
from rest_framework import status
from .models import ExamResult
from .serializers import ExamResultSerializer
from api.helpers import ApiResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from api.pagination import CustomPagination
from api.filters import QueryFilter
from rest_framework.generics import ListCreateAPIView


class ExamResultView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = ExamResultSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = ExamResult.objects.all()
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
        serializer = ExamResultSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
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
        exam_result = ExamResult.objects.filter(id=exam_result_id).first()
        if not exam_result:
            return ApiResponse.error(error='Exam result not found', http_status=status.HTTP_404_NOT_FOUND)
        serializer = ExamResultSerializer(exam_result, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save(updated_by=request.user)
            return ApiResponse.success(
                data=serializer.data,
                message='Exam result updated successfully',
                http_status=status.HTTP_200_OK
            )
        return ApiResponse.error(http_data=serializer.errors, http_status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, exam_result_id):
        exam_result = ExamResult.objects.filter(id=exam_result_id).first()
        if not exam_result:
            return ApiResponse.error(error='Exam result not found', http_status=status.HTTP_404_NOT_FOUND)
        exam_result.delete()
        return ApiResponse.success(
            message='Exam result deleted successfully'
        )


class RecordExamResultView(APIView):
    def post(self, request):
        data = request.data.copy()
        exam_results = data.get('results')
        successful_results = []

        # Check if exam_results is empty or None
        if not exam_results:
            return ApiResponse.error(
                http_status=status.HTTP_400_BAD_REQUEST,
                error='No exam results provided'
            )

        for result in exam_results:
            try:
                serializer = ExamResultSerializer(data=result, context={'request': request})
                if serializer.is_valid():
                    serializer.save(creator=request.user)
                    successful_results.append(serializer.data)
            except Exception as e:
                print(f'Record exam result error: {str(e)}')

        return ApiResponse.success(
            data=successful_results,
            message='Exam results recorded successfully',
            http_status=status.HTTP_201_CREATED
        )

