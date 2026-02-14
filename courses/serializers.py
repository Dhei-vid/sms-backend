from rest_framework import serializers
from .models import Course, ContentSubmission
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from subjects.models import Subject
from stakeholders.models import Stakeholder


class SubjectMinimalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ['id', 'name']


class StakeholderMinimalSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = Stakeholder
        fields = ['id', 'display_name']

    def get_display_name(self, obj):
        if obj.user_id and getattr(obj, 'user', None):
            u = obj.user
            parts = [getattr(u, 'first_name', None), getattr(u, 'last_name', None)]
            name = ' '.join(filter(None, parts)).strip()
            return name or obj.id
        return obj.id


class CourseBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = [
            'id',
            'school_id',
            'subject_id',
            'creator_id',
            'updated_by_id',
            'lead_instructor_id',
            'title',
            'applicable_grade',
            'units',
            'topics',
            'content_approval',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CourseRelationSerializer(serializers.ModelSerializer):
    school = SchoolBasicSerializer(read_only=True)
    subject = SubjectMinimalSerializer(read_only=True)
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    lead_instructor = StakeholderMinimalSerializer(read_only=True)

    class Meta:
        model = Course
        fields = [
            'id',
            'school_id',
            'subject_id',
            'creator_id',
            'updated_by_id',
            'lead_instructor_id',
            'title',
            'applicable_grade',
            'units',
            'topics',
            'content_approval',
            'is_active',
            'is_deleted',
            'school',
            'subject',
            'creator',
            'updated_by',
            'lead_instructor',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ContentSubmissionBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentSubmission
        fields = [
            'id',
            'course_id',
            'submitted_by_id',
            'creator_id',
            'updated_by_id',
            'resource_name',
            'file_type',
            'file_url',
            'course_location',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ContentSubmissionRelationSerializer(serializers.ModelSerializer):
    course = CourseRelationSerializer(read_only=True)
    submitted_by = StakeholderMinimalSerializer(read_only=True)
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)

    class Meta:
        model = ContentSubmission
        fields = [
            'id',
            'course_id',
            'submitted_by_id',
            'creator_id',
            'updated_by_id',
            'resource_name',
            'file_type',
            'file_url',
            'course_location',
            'status',
            'is_deleted',
            'course',
            'submitted_by',
            'creator',
            'updated_by',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
