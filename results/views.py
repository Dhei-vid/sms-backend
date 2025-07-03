from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import ExamResult
from .serializers import ExamResultSerializer

class ExamResultView(APIView):
    def get(self, request):
        exam_results = ExamResult.objects.all()
        serializer = ExamResultSerializer(exam_results, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = ExamResultSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(creator=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ExamResultDetailView(APIView):
    def get(self, request, exam_result_id):
        exam_result = ExamResult.objects.filter(id=exam_result_id).first()
        if not exam_result:
            return Response({'error': 'Exam result not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = ExamResultSerializer(exam_result)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, exam_result_id):
        exam_result = ExamResult.objects.filter(id=exam_result_id).first()
        if not exam_result:
            return Response({'error': 'Exam result not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = ExamResultSerializer(exam_result, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save(updated_by=request.user)
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, exam_result_id):
        exam_result = ExamResult.objects.filter(id=exam_result_id).first()
        if not exam_result:
            return Response({'error': 'Exam result not found'}, status=status.HTTP_404_NOT_FOUND)
        exam_result.delete()
        return Response({'message': 'Exam result deleted successfully'}, status=status.HTTP_200_OK)