from django.urls import path
from .views import StakeholdersView, StakeholderDetailView, AssignDutyView

urlpatterns = [
    path('', StakeholdersView.as_view(), name='stakeholders-list'),
    path('/<str:stakeholder_id>', StakeholderDetailView.as_view(), name='stakeholder-detail'),
    path('/assign/duty', AssignDutyView.as_view(), name='stakeholder-assign-duty'),
]