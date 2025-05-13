from django.urls import path
from users.views import UsersView, UserDetailView
from .views import LoginView, LogoutView, ChangePasswordView, ForgotPasswordView

urlpatterns = [
    path('auth/login', LoginView.as_view(), name='login'),
    path('users', UsersView.as_view(), name='users-list'),
    # path('users/<int:user_id>', UserDetailView.as_view(), name='user-detail'),
    path('users/<str:user_id>', UserDetailView.as_view(), name='user-detail'),
    path('change-password', ChangePasswordView.as_view(), name='change-password'),
    path('logout', LogoutView.as_view(), name='logout'),
    path('auth/forgot-password', ForgotPasswordView.as_view(), name='forgot-password'),
]
