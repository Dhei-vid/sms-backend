from django.urls import path
from .views import PersonalTasksView, PersonalTaskDetailView

urlpatterns = [
    path('', PersonalTasksView.as_view(), name='personal-tasks-list'),
    path('<str:task_id>', PersonalTaskDetailView.as_view(), name='personal-task-detail'),
]
