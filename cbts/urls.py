from django.urls import path
from .views import (
    CbtExamsView, CbtResultsView, CbtExamDetailView,
    CbtResultDetailView, CbtQuestionDetailView, CbtQuestionsView
)

urlpatterns = [
    path('/exams', CbtExamsView.as_view(), name='exams-list'),
    path('/exams/<str:cbt_exam_id>', CbtExamDetailView.as_view(), name='exam-detail'),
    path('/results', CbtResultsView.as_view(), name='results-list'),
    path('/results/<str:cbt_result_id>', CbtResultDetailView.as_view(), name='result-detail'),
    path('/questions', CbtQuestionsView.as_view(), name='questions-list'),
    path('/questions/<str:cbt_question_id>', CbtQuestionDetailView.as_view(), name='question-detail'),
]
