from django.urls import path, re_path, include
from .views import (
    LoginView, LogoutView, ChangePasswordView, ForgotPasswordView, GoogleView,
    GradesProxyView, AssignmentsProxyView
)
from chats.views import EmbeddingView
from contact_us.views import RequestDemoView
from .views import (FileUploadView, FolderUploadView, FileDeleteView, PresignedUrlView)
from jobs.views import AllJobsView

urlpatterns = [
    path('auth/login', LoginView.as_view(), name='login'),
    path('grades', GradesProxyView.as_view(), name='grades-list'),
    path('assignments', AssignmentsProxyView.as_view(), name='assignments-list'),
    path('auth/google', GoogleView.as_view(), name='google'),
    path('all-jobs', AllJobsView.as_view(), name='all-jobs'),
    re_path(r'^users/?', include('users.urls')),
    re_path(r'^chats/?', include('chats.urls')),
    re_path(r'^canteens/?', include('products.urls')),
    re_path(r'^schools/?', include('schools.urls')),
    re_path(r'^stakeholders/?', include('stakeholders.urls')),
    re_path(r'^notifications/?', include('notifications.urls')),
    re_path(r'^schedules/?', include('schedules.urls')),
    re_path(r'^attendances/?', include('attendances.urls')),
    re_path(r'^wallets/?', include('wallets.urls')),
    re_path(r'^transactions/?', include('transactions.urls')),
    re_path(r'^subscriptions/?', include('subscriptions.urls')),
    re_path(r'^results/?', include('results.urls')),
    re_path(r'^transports/?', include('transports.urls')),
    re_path(r'^hostels/?', include('hostels.urls')),
    re_path(r'^cbts/?', include('cbts.urls')),
    re_path(r'^contact-us/?', include('contact_us.urls')),
    re_path(r'^notes/?', include('notes.urls')),
    re_path(r'^personal-tasks/?', include('personal_tasks.urls')),
    re_path(r'^attachments/?', include('attachments.urls')),
    re_path(r'^user-requests/?', include('user_requests.urls')),
    re_path(r'^subjects/?', include('subjects.urls')),
    re_path(r'^jobs/?', include('jobs.urls')),
    re_path(r'^courses/?', include('courses.urls')),
    path('change-password', ChangePasswordView.as_view(), name='change-password'),
    path('logout', LogoutView.as_view(), name='logout'),
    path('request-demo', RequestDemoView.as_view(), name='request-demo'),
    path('auth/forgot-password', ForgotPasswordView.as_view(), name='forgot-password'),
    path('embeddings', EmbeddingView.as_view(), name='users-embeddings'),
    path("upload/file", FileUploadView.as_view(), name="upload-file"),
    path("upload/folder", FolderUploadView.as_view(), name="upload-folder"),
    path("upload/presigned", PresignedUrlView.as_view(), name="presigned-upload"),
    path("upload/delete", FileDeleteView.as_view(), name="delete-file"),
]
