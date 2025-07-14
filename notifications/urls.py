from django.urls import path
from .views import NotificationsView, NotificationDetailView

urlpatterns = [
    path('', NotificationsView.as_view(), name='notifications-list'),
    path('/<str:notification_id>', NotificationDetailView.as_view(), name='notification-detail'),
]
