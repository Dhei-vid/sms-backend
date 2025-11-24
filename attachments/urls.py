from django.urls import path
from .views import AttachmentsView, AttachmentDetailView

urlpatterns = [
    path('', AttachmentsView.as_view(), name='attachments-list'),
    path('/<str:attachment_id>', AttachmentDetailView.as_view(), name='attachment-detail'),
]
