from django.urls import path
from .views import UserRequestsView, UserRequestDetailView

urlpatterns = [
    path('', UserRequestsView.as_view(), name='user-requests-list'),
    path('/<str:user_request_id>', UserRequestDetailView.as_view(), name='user-request-detail'),
]
