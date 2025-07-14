from django.urls import path
from .views import StakeholdersView, StakeholderDetailView

urlpatterns = [
    path('', StakeholdersView.as_view(), name='stakeholders-list'),
    path('/<str:stakeholder_id>', StakeholderDetailView.as_view(), name='stakeholder-detail'),
]