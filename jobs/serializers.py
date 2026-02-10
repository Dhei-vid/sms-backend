from rest_framework import serializers
from .models import Job, JobApplication, JobAttachment
from schools.serializers import SchoolBasicSerializer
from users.serializers import UserBasicSerializer


class JobBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'title',
            'category',
            'employment_type',
            'expiry_date',
            'summary',
            'description',
            'requirements',
            'qualifications',
            'salary_range',
            'allowances',
            'budget',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class JobRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    job_applications = serializers.SerializerMethodField()
    """
    Serializer for the CustomUser model.
    """

    class Meta:
        model = Job
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'title',
            'category',
            'employment_type',
            'expiry_date',
            'summary',
            'description',
            'requirements',
            'qualifications',
            'salary_range',
            'allowances',
            'budget',
            'status',
            'job_applications',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_job_applications(self, obj):
        """Retrieve job applications created by the user being serialized."""
        applications = JobApplication.objects.filter(job=obj)
        return JobApplicationRelationSerializer(applications, many=True).data


class JobApplicationBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobApplication
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'job_id',
            'applied_date',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class JobApplicationRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    job = JobBasicSerializer(read_only=True)
    job_attachments = serializers.SerializerMethodField()

    class Meta:
        model = JobApplication
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'job_id',
            'applied_date',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'job',
            'job_attachments',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_job_attachments(self, obj):
        """Retrieve job applications created by the user being serialized."""
        attachments = JobAttachment.objects.filter(job_application=obj)
        return JobAttachmentRelationSerializer(attachments, many=True).data


class JobAttachmentBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobAttachment
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'job_application_id',
            'name',
            'type',
            'file',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')

    def validate_file(self, value):
        """Optional: restrict file size or type"""
        max_size = 5 * 1024 * 1024  # 5 MB
        if value.size > max_size:
            raise serializers.ValidationError("File size must not exceed 5 MB.")
        return value


class JobAttachmentRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    job_application = JobApplicationBasicSerializer(read_only=True)

    class Meta:
        model = JobAttachment
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'job_application_id',
            'file',
            'name',
            'type',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'job_application',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']