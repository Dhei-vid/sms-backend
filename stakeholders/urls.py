from django.urls import path
from .views import StakeholdersView, StakeholderDetailView, AssignDutyView, StudentMetricsView

urlpatterns = [
    path('', StakeholdersView.as_view(), name='stakeholders-list'),
    path('/metrics', StudentMetricsView.as_view(), name='student-metrics'),
    path('/assign/duty', AssignDutyView.as_view(), name='stakeholder-assign-duty'),
    path('/<str:stakeholder_id>', StakeholderDetailView.as_view(), name='stakeholder-detail'),
]