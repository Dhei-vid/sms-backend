from django.urls import path
from .views import UserRequestsView, UserRequestDetailView, LeavePoliciesView, LeavePolicyDetailView

urlpatterns = [
    path('', UserRequestsView.as_view(), name='user-requests-list'),
    path('/<str:user_request_id>', UserRequestDetailView.as_view(), name='user-request-detail'),
    path('/leave/policies', LeavePoliciesView.as_view(), name='leave-polices-list'),
    path('/leave/policies/<str:leave_policy_id>', LeavePolicyDetailView.as_view(), name='leave-policy-detail'),
]
