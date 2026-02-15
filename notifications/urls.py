from django.urls import path
from .views import (
    NotificationsView,
    NotificationDetailView,
    NotificationMarkReadView,
)

urlpatterns = [
    path("", NotificationsView.as_view(), name="notifications-list"),
    path(
        "<str:notification_id>/mark-read/",
        NotificationMarkReadView.as_view(),
        name="notification-mark-read",
    ),
    path(
        "<str:notification_id>",
        NotificationDetailView.as_view(),
        name="notification-detail",
    ),
]
