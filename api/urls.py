from django.urls import path, include
from .views import LoginView, LogoutView, ChangePasswordView, ForgotPasswordView
from chats.views import EmbeddingView

urlpatterns = [
    path('auth/login', LoginView.as_view(), name='login'),
    path('users', include('users.urls')),
    path('chats', include('chats.urls')),
    path('products', include('products.urls')),
    path('schools', include('schools.urls')),
    path('stakeholders', include('stakeholders.urls')),
    path('notifications', include('notifications.urls')),
    path('schedules', include('schedules.urls')),
    path('attendances', include('attendances.urls')),
    path('wallets', include('wallets.urls')),
    path('transactions', include('transactions.urls')),
    path('subscriptions', include('subscriptions.urls')),
    path('results', include('results.urls')),
    path('change-password', ChangePasswordView.as_view(), name='change-password'),
    path('logout', LogoutView.as_view(), name='logout'),
    path('auth/forgot-password', ForgotPasswordView.as_view(), name='forgot-password'),
    path('embeddings', EmbeddingView.as_view(), name='users-embeddings')
]
