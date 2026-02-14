from django.urls import path, re_path, include
from .views import LoginView, LogoutView, ChangePasswordView, ForgotPasswordView, GoogleView
from chats.views import EmbeddingView
from contact_us.views import RequestDemoView
from .views import (FileUploadView, FolderUploadView, FileDeleteView, PresignedUrlView)
from jobs.views import AllJobsView

urlpatterns = [
    path('auth/login', LoginView.as_view(), name='login'),
    path('auth/google', GoogleView.as_view(), name='google'),
    path('all-jobs', AllJobsView.as_view(), name='all-jobs'),
    path('users/', include('users.urls')),
    path('chats/', include('chats.urls')),
    path('canteens/', include('products.urls')),
    path('schools/', include('schools.urls')),
    path('stakeholders/', include('stakeholders.urls')),
    path('notifications/', include('notifications.urls')),
    path('schedules/', include('schedules.urls')),
    path('attendances/', include('attendances.urls')),
    path('wallets/', include('wallets.urls')),
    path('transactions/', include('transactions.urls')),
    path('subscriptions/', include('subscriptions.urls')),
    re_path(r'^results/?', include('results.urls')),
    path('transports/', include('transports.urls')),
    path('hostels/', include('hostels.urls')),
    path('cbts/', include('cbts.urls')),
    path('contact-us/', include('contact_us.urls')),
    path('notes/', include('notes.urls')),
    path('attachments/', include('attachments.urls')),
    path('user-requests/', include('user_requests.urls')),
    path('subjects/', include('subjects.urls')),
    path('jobs/', include('jobs.urls')),
    path('courses/', include('courses.urls')),
    path('change-password', ChangePasswordView.as_view(), name='change-password'),
    path('logout', LogoutView.as_view(), name='logout'),
    path('request-demo', RequestDemoView.as_view(), name='request-demo'),
    path('auth/forgot-password', ForgotPasswordView.as_view(), name='forgot-password'),
    path('embeddings', EmbeddingView.as_view(), name='users-embeddings'),
    path("upload/file/", FileUploadView.as_view(), name="upload-file"),
    path("upload/folder/", FolderUploadView.as_view(), name="upload-folder"),
    path("upload/presigned/", PresignedUrlView.as_view(), name="presigned-upload"),
    path("upload/delete/", FileDeleteView.as_view(), name="delete-file"),
]
