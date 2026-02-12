from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .serializers import (
    JobBasicSerializer, JobRelationSerializer, JobApplicationRelationSerializer, JobApplicationBasicSerializer,
    JobAttachmentBasicSerializer, JobAttachmentRelationSerializer
)
from ulid import ULID
from .models import Job, JobApplication, JobAttachment
from api.helpers import ApiResponse, Utils
from django.core.exceptions import ObjectDoesNotExist
from api.pagination import CustomPagination
from rest_framework.generics import ListCreateAPIView
from api.filters import QueryFilter
from api.authentication import ApiKeyAuthentication
from django.utils import timezone
from django.conf import settings
from rest_framework.parsers import MultiPartParser, FormParser

app_env = settings.APP_ENVIRONMENT


# Create your views here.
class JobsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = JobRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = Job.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Jobs Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Jobs Retrieved Successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = JobBasicSerializer(data=data)
            if serializer.is_valid():
                data['school_id'] = data.get('school_id', request.user.school_id)
                is_valid, result = Utils.verify_ids(request, data, state='create', school_required=True)
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Job Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating job: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class JobDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, job_id):
        try:
            ulid_obj = ULID.from_str(job_id.upper())
            job = Job.objects.get(id=str(ulid_obj))
            if job.is_deleted:
                return ApiResponse.error(
                    error='Job already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            if not job:
                return ApiResponse.error(
                    error='Job Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = JobRelationSerializer(job)
            return ApiResponse.success(
                data=serializer.data,
                message='Job Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Job Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving job: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, job_id):
        try:
            ulid_obj = ULID.from_str(job_id.upper())
            job = Job.objects.get(id=str(ulid_obj))
            if job.is_deleted:
                return ApiResponse.error(
                    error='Job already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()
            company_id = data['company_id'] if 'company_id' in data else None
            serializer = JobBasicSerializer(job, data=data, partial=True)
            if serializer.is_valid():
                is_valid, result = Utils.verify_ids(request, data, state='update')
                if not is_valid:
                    return ApiResponse.error(error=result, http_status=status.HTTP_400_BAD_REQUEST)
                serializer.save(**result)

                return ApiResponse.success(
                    data=serializer.data,
                    message='Job Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Job Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating job: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, job_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(job_id.upper())
            job = Job.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                job.delete()
            else:
                if job.is_deleted:
                    return ApiResponse.error(
                        error='Job already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )

                job.soft_delete()
            return ApiResponse.success(
                message='Job Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Job Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting job: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AllJobsView(ListCreateAPIView):
    authentication_classes = [ApiKeyAuthentication]
    serializer_class = JobRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = Job.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='All Jobs Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='All Jobs Retrieved Successfully'
        )


class JobApplicationsView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = JobApplicationRelationSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = JobApplication.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Job Applications Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Job Applications Retrieved Successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            job_id = data['job_id'] if 'job_id' in data else None
            job_status = data['status'] if 'status' in data else None
            found_application = JobApplication.objects.filter(job_id=job_id, creator_id=request.user.id).first()
            if found_application:
                return ApiResponse.error(
                    error='You have already applied for this job',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            serializer = JobApplicationBasicSerializer(data=data)
            if serializer.is_valid():
                if job_id:
                    found_job = Job.objects.filter(id=job_id).first()
                    if not found_job:
                        return ApiResponse.error(
                            error='Job does not exist',
                            http_status=status.HTTP_400_BAD_REQUEST
                        )
                    serializer.save(creator_id=request.user.id,  job_id=job_id)
                else:
                    serializer.save(creator_id=request.user.id)
                if job_status == "applied":
                    serializer.save(applied_date=timezone.now())
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Job Application Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating job application: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class JobApplicationDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, job_application_id):
        try:
            ulid_obj = ULID.from_str(job_application_id.upper())
            job_application = JobApplication.objects.get(id=str(ulid_obj))
            if job_application.is_deleted:
                return ApiResponse.error(
                    error='Job Application already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            if not job_application:
                return ApiResponse.error(
                    error='Job Application Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = JobApplicationRelationSerializer(job_application)
            return ApiResponse.success(
                data=serializer.data,
                message='Job Application Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Job Application Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving job application: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, job_application_id):
        try:
            ulid_obj = ULID.from_str(job_application_id.upper())
            job_application = JobApplication.objects.get(id=str(ulid_obj))
            if job_application.is_deleted:
                return ApiResponse.error(
                    error='Job Application already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()
            job_status = data['status'] if 'status' in data else None
            serializer = JobApplicationBasicSerializer(job_application, data=data, partial=True)
            if serializer.is_valid():
                serializer.save(updated_by_id=request.user.id)  # Set updated_by
                if job_status == "applied" and not job_application.applied_date:
                    serializer.save(applied_date=timezone.now())
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Job Application Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Job Application Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating job: application  {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, job_application_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(job_application_id.upper())
            job_application = JobApplication.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                job_application.delete()
            else:
                if job_application.is_deleted:
                    return ApiResponse.error(
                        error='Job Application already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )

                job_application.soft_delete()
            return ApiResponse.success(
                message='Job Application Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Job Application Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting job application: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class JobAttachmentView(ListCreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = JobAttachmentRelationSerializer
    pagination_class = CustomPagination
    parser_classes = [MultiPartParser, FormParser]  # 👈 Important for file uploads

    def get_queryset(self):
        queryset = JobAttachment.objects.all()
        return QueryFilter.apply_filters(queryset, self.request.query_params)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_deleted=False)
        if '_all' in request.query_params:
            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data=serializer.data,
                message='Job Attachments Retrieved Successfully'
            )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return ApiResponse.success(
            data={'data': serializer.data},
            message='Job Attachments Retrieved Successfully'
        )

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = JobAttachmentBasicSerializer(data=data)
            job_application_id = data.get('job_application_id', None)
            if serializer.is_valid():
                if job_application_id:
                    found_job_application = JobApplication.objects.filter(id=job_application_id).first()
                    if not found_job_application:
                        return ApiResponse.error(
                            error='Job Application does not exist',
                            http_status=status.HTTP_400_BAD_REQUEST
                        )
                    serializer.save(creator_id=request.user.id,  job_application_id=job_application_id)
                else:
                    serializer.save(creator_id=request.user.id)
                response_data = serializer.data

                return ApiResponse.success(
                    data=response_data,
                    message='Job Attachment Created Successfully',
                    http_status=status.HTTP_201_CREATED
                )
            return ApiResponse.error(http_data=serializer.errors)
        except Exception as error:
            return ApiResponse.error(
                error=f'Error creating job attachment: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class JobAttachmentDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, job_attachment_id):
        try:
            ulid_obj = ULID.from_str(job_attachment_id.upper())
            job_attachment = JobAttachment.objects.get(id=str(ulid_obj))
            if job_attachment.is_deleted:
                return ApiResponse.error(
                    error='Job Attachment already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            if not job_attachment:
                return ApiResponse.error(
                    error='Job Attachment Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = JobAttachmentRelationSerializer(job_attachment)
            return ApiResponse.success(
                data=serializer.data,
                message='Job Attachment Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Job Attachment Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving job attachment: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, job_attachment_id):
        try:
            ulid_obj = ULID.from_str(job_attachment_id.upper())
            job_attachment = JobAttachment.objects.get(id=str(ulid_obj))
            if job_attachment.is_deleted:
                return ApiResponse.error(
                    error='Job Attachment already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            data = request.data.copy()
            job_application_id = data.get('job_application_id', None)
            serializer = JobAttachmentBasicSerializer(job_attachment, data=data, partial=True)
            if serializer.is_valid():
                if job_application_id:
                    found_job_application = JobApplication.objects.filter(id=job_application_id).first()
                    if not found_job_application:
                        return ApiResponse.error(
                            error='Job Application does not exist',
                            http_status=status.HTTP_400_BAD_REQUEST
                        )
                    serializer.save(updated_by_id=request.user.id,  job_application_id=job_application_id)
                else:
                    serializer.save(updated_by_id=request.user.id)  # Set updated_by
                response = serializer.data
                return ApiResponse.success(
                    data=response,
                    message='Job Attachment Updated Successfully'
                )
            return ApiResponse.error(http_data=serializer.errors)
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Job Attachment Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating job attachment:  {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, job_attachment_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        try:
            ulid_obj = ULID.from_str(job_attachment_id.upper())
            job_attachment = JobAttachment.objects.get(id=str(ulid_obj))
            if request.user.role == 'admin':
                job_attachment.delete()
            else:
                if job_attachment.is_deleted:
                    return ApiResponse.error(
                        error='Job Attachment already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )

                job_attachment.soft_delete()
            return ApiResponse.success(
                message='Job Attachment Deleted Successfully',
                http_status=status.HTTP_204_NO_CONTENT
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Job Attachment Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error deleting job attachment: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
