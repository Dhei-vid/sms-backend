from django.urls import path
from .views import UsersView, UserDetailView

urlpatterns = [
    path('', UsersView.as_view(), name='users-list'),
    # path('users/<int:user_id>', UserDetailView.as_view(), name='user-detail'),
    path('/<str:user_id>', UserDetailView.as_view(), name='user-detail'),
]
