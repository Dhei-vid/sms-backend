from django.urls import path
from users.views import LoginView, UsersView, UserDetailView

urlpatterns = [
    path('auth/login', LoginView.as_view(), name='login'),
    path('users', UsersView.as_view(), name='users-list'),
    # path('users/<int:user_id>', UserDetailView.as_view(), name='user-detail'),
    path('users/<str:user_id>', UserDetailView.as_view(), name='user-detail'),
]
