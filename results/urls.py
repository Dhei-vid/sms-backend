from django.urls import path
from .views import ExamResultView, ExamResultDetailView, RecordExamResultView

urlpatterns = [
    path('', ExamResultView.as_view(), name='exam-results-list'),
    path('/<str:exam_result_id>', ExamResultDetailView.as_view(), name='exam-result-detail'),
    path('/record/results', RecordExamResultView.as_view(), name='exam-result-record'),
]