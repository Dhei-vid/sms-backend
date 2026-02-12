from django.urls import path
from .views import (
    JobsView, JobDetailView, JobApplicationsView, JobApplicationDetailView,
    JobAttachmentView, JobAttachmentDetailView
)

urlpatterns = [
    path('', JobsView.as_view(), name='jobs-list'),
    path('/<str:job_id>', JobDetailView.as_view(), name='job-detail'),
    path('/application/job-applications', JobApplicationsView.as_view(), name='job-applications-list'),
    path('/application/job-applications/<str:job_application_id>', JobApplicationDetailView.as_view(), name='job-application-detail'),
    path('/attachments/job-attachments', JobAttachmentView.as_view(), name='job-applications-list'),
    path('/attachments/job-attachments/<str:job_attachment_id>', JobAttachmentDetailView.as_view(), name='job-attachment-detail'),
]