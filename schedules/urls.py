from django.urls import path
from .views import SchedulesView, ScheduleDetailView

urlpatterns = [
    path('', SchedulesView.as_view(), name='schedules-list'),
    path('/<str:schedule_id>', ScheduleDetailView.as_view(), name='schedule-detail'),
]
