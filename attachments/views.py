from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from ulid import ULID
from api.helpers import ApiResponse, Authorization
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from schools.models import School
from api.helpers import Utils
from .models import Attachment
from .serializers import AttachmentRelationSerializer, AttachmentBasicSerializer
from rest_framework.parsers import MultiPartParser, FormParser


# Create your views here.
class AttachmentsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = AttachmentRelationSerializer
    pagination_class = CustomPagination
    parser_classes = [MultiPartParser, FormParser]  # 👈 Important for file uploads

    def get_queryset(self):
        queryset = Attachment.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if request.user.role == 'admin':
            queryset = self.get_queryset()
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Attachments Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Attachments Retrieved Successfully'
        )

    def post(self, request):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            data = request.data.copy()
            serializer = AttachmentBasicSerializer(data=data)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='create')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Attachment Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating attachment: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AttachmentDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, attachment_id):
        try:
            ulid_obj = ULID.from_str(attachment_id.upper())
            attachment = Attachment.objects.get(id=str(ulid_obj))
            if attachment.is_deleted:
                return ApiResponse.error(
                    error='Attachment already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            if not attachment:
                return ApiResponse.error(
                    error='Attachment Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = AttachmentRelationSerializer(attachment)
            return ApiResponse.success(
                data=serializer.data,
                message='Attachment Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Attachment Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving attachment: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AttachmentFileView(APIView):
    """
    View to serve attachment files with authentication.
    Returns a signed URL for S3 files or redirects to local file URL.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, attachment_id):
        from django.http import HttpResponseRedirect, FileResponse, HttpResponse
        from api.utils import get_file_url, generate_signed_url
        from django.conf import settings
        import os
        
        try:
            ulid_obj = ULID.from_str(attachment_id.upper())
            attachment = Attachment.objects.get(id=str(ulid_obj))
            
            if attachment.is_deleted:
                return ApiResponse.error(
                    error='Attachment already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check permissions - user must own the attachment or be admin/moderator
            if request.user.role not in ['admin', 'moderator']:
                if attachment.user_id != request.user.id:
                    # Check if user is viewing their own stakeholder's attachment
                    from stakeholders.models import Stakeholder
                    stakeholder = Stakeholder.objects.filter(user_id=attachment.user_id).first()
                    if not stakeholder or stakeholder.school_id != request.user.school_id:
                        return ApiResponse.error(
                            error='You do not have permission to access this file',
                            http_status=status.HTTP_403_FORBIDDEN
                        )
            
            if not attachment.file:
                return ApiResponse.error(
                    error='File not found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            
            # Check if using S3 (production) or local storage (development)
            if settings.APP_ENVIRONMENT == "production":
                # Generate signed URL for S3 (expires in 1 hour)
                try:
                    signed_url = generate_signed_url(attachment.file.name, expires_in=3600)
                    return HttpResponseRedirect(signed_url)
                except Exception as e:
                    # Fallback to regular URL
                    file_url = get_file_url(attachment.file.name)
                    return HttpResponseRedirect(file_url)
            else:
                # Local development - serve file directly or redirect
                file_url = get_file_url(attachment.file.name)
                if file_url.startswith('http'):
                    return HttpResponseRedirect(file_url)
                else:
                    # Serve file directly
                    if os.path.exists(attachment.file.path):
                        return FileResponse(open(attachment.file.path, 'rb'), content_type='application/octet-stream')
                    else:
                        return ApiResponse.error(
                            error='File not found on server',
                            http_status=status.HTTP_404_NOT_FOUND
                        )
            
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Attachment Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving file: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, attachment_id):
        try:
            school = School.objects.filter(id=request.user.school_id).first()
            is_valid_subscription = Authorization().subscription_verification(request.user, school)
            if request.user.role != 'admin' and not is_valid_subscription:
                return ApiResponse.error(
                    error='Your subscription plan has expired. Please contact the administrator.',
                    http_status=status.HTTP_403_FORBIDDEN
                )
            ulid_obj = ULID.from_str(attachment_id.upper())
            attachment = Attachment.objects.get(id=str(ulid_obj))
            if attachment.is_deleted:
                return ApiResponse.error(
                    error='Attachment already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()
            serializer = AttachmentBasicSerializer(attachment, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Attachment Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Attachment Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating attachment:  {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, attachment_id):
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(attachment_id.upper())
            attachment = Attachment.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                attachment.delete()
            else:
                if attachment.is_deleted:
                    return ApiResponse.error(
                        error='Attachment already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                attachment.soft_delete()
            return ApiResponse.success(
                message='Attachment Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Attachment Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting attachment: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
