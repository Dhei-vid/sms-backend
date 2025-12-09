from django.urls import path
from .views import SubjectsView, SubjectDetailView

urlpatterns = [
    path('', SubjectsView.as_view(), name='subjects-list'),
    path('/<str:subject_id>', SubjectDetailView.as_view(), name='subject-detail'),
]
