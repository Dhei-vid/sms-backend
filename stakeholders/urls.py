from django.urls import path
from .views import StakeholdersView, StakeholderDetailView, AssignDutyView, StudentMetricsView, StaffUtilizationView

urlpatterns = [
    path('', StakeholdersView.as_view(), name='stakeholders-list'),
    path('metrics', StudentMetricsView.as_view(), name='student-metrics'),
    path('staff-utilization', StaffUtilizationView.as_view(), name='staff-utilization'),
    path('assign/duty', AssignDutyView.as_view(), name='stakeholder-assign-duty'),
    path('<str:stakeholder_id>', StakeholderDetailView.as_view(), name='stakeholder-detail'),
]