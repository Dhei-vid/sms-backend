from django.urls import path
from .views import AttendancesView, AttendanceDetailView, MarkAttendanceView

urlpatterns = [
    path('', AttendancesView.as_view(), name='attendances-list'),
    path('/<str:attendance_id>', AttendanceDetailView.as_view(), name='attendance-detail'),
    path('/mark/attendance', MarkAttendanceView.as_view(), name='mark-attendance'),
]
