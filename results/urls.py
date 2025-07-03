from django.urls import path
from .views import ExamResultView, ExamResultDetailView

urlpatterns = [
    path('', ExamResultView.as_view(), name='exam-results-list'),
    path('/<str:exam_result_id>', ExamResultDetailView.as_view(), name='exam-result-detail'),
]