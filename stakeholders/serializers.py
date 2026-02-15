from rest_framework import serializers
from .models import Stakeholder
from schools.serializers import SchoolRelationSerializer
from users.serializers import CustomUserSerializer
from attachments.serializers import AttachmentRelationSerializer
from rest_framework.fields import SerializerMethodField
from django.core.exceptions import ObjectDoesNotExist
from hostels.models import Hostel
from transports.models import Transport
from attachments.models import Attachment
from notes.models import Note
from notes.serializers import NoteRelationSerializer
from api.helpers import Utils
from django.core.exceptions import ValidationError
from schools.models import School
from users.models import CustomUser
from notifications.serializers import NotificationRelationSerializer
from notifications.models import Notification
from django.utils import timezone


def validate_school(value):
    if not value:
        raise ValidationError('School ID is required')
    found_school = School.objects.filter(id=value).exists()
    if not found_school:
        raise ValidationError('School with ID does not exist')


def validate_stakeholder(value):
    if not value:
        raise ValidationError('Stakeholder ID is required')
    found_stakeholder = Stakeholder.objects.filter(id=value).exists()
    if not found_stakeholder:
        raise ValidationError('Stakeholder with ID does not exist')


def validate_stage(value):
    if value < 1:
        raise ValidationError('Stage must be 1 and above')


def validate_documents(value):
    if not isinstance(value, list):
        raise ValidationError('Documents must be a list of attachment')
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise ValidationError('Each document must be a dict')
        required_keys = ['name', 'type', 'file']
        for document in value:
            for key in required_keys:
                if key not in document:
                    raise ValidationError(f'Missing required key in document: {key} in index: {index}')
                max_size = 5 * 1024 * 1024  # 5 MB
                file = document.get('file')
                if file.size > max_size:
                    raise serializers.ValidationError("File size must not exceed 5 MB.")


def validate_permissions(value):
    if not isinstance(value, list):
        raise ValidationError('Permissions must be a list of strings')
    for item in value:
        if not isinstance(item, str):
            raise ValidationError('Each permission must be a string')


class StakeholderBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stakeholder
        fields = [
            'id',
            'user_id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'primary_contact_id',
            'emergency_contact_id',
            'type',
            'status',
            'position',
            'admission_number',
            'school_fees',
            'hostel',
            'transport',
            'subjects',
            'class_assigned',
            'assigned_classes',
            'qualification',
            'salary',
            'business',
            'services',
            'contracts',
            'grade',
            'age',
            'performance',
            'bank',
            'teaching_duty',
            'non_teaching_duty',
            'children',
            'relationship_to_student',
            'occupation',
            'stage',
            'performance_highlights',
            'common_exam_score',
            'last_grade_completed',
            'current_previous_school',
            'transfer_reason',
            'emergency_contact_and_phone',
            'employment_type',
            'contract_start_date',
            'contract_end_date',
            'annual_leave_entitlement',
            'school_email',
            'admin_notes',
            'initial_status',
            'parent_name',
            'parent_email',
            'date_joined',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'created_at', 'updated_at']


class StakeholderRelationSerializer(serializers.ModelSerializer):
    creator = CustomUserSerializer(read_only=True)
    updated_by = CustomUserSerializer(read_only=True)
    user = CustomUserSerializer(read_only=True)
    school = SchoolRelationSerializer(read_only=True)
    primary_contact = SerializerMethodField()
    emergency_contact = SerializerMethodField()
    children_details = serializers.SerializerMethodField()
    hostel_details = SerializerMethodField()
    transport_details = SerializerMethodField()
    attachments = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()
    stage_text = SerializerMethodField()
    notifications = SerializerMethodField()
    teaching_duty_details = SerializerMethodField()
    non_teaching_duty_details = SerializerMethodField()

    def get_children_details(self, obj):
        if not obj.children:
            return []

        children = Stakeholder.objects.filter(
            id__in=obj.children,
            type='student'
        )
        return StakeholderBasicSerializer(children, many=True).data

    class Meta:
        model = Stakeholder
        fields = [
            'id',
            'user_id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'primary_contact_id',
            'emergency_contact_id',
            'type',
            'status',
            'position',
            'admission_number',
            'school_fees',
            'hostel',
            'hostel_details',
            'transport',
            'transport_details',
            'subjects',
            'class_assigned',
            'assigned_classes',
            'qualification',
            'salary',
            'business',
            'services',
            'contracts',
            'grade',
            'age',
            'performance',
            'bank',
            'teaching_duty',
            'non_teaching_duty',
            'teaching_duty_details',
            'non_teaching_duty_details',
            'children',
            'children_details',
            'relationship_to_student',
            'occupation',
            'stage',
            'stage_text',
            'notifications',
            'performance_highlights',
            'common_exam_score',
            'last_grade_completed',
            'current_previous_school',
            'transfer_reason',
            'admin_notes',
            'emergency_contact_and_phone',
            'employment_type',
            'contract_start_date',
            'contract_end_date',
            'annual_leave_entitlement',
            'school_email',
            'initial_status',
            'parent_name',
            'parent_email',
            'date_joined',
            'is_deleted',
            'user',
            'creator',
            'updated_by',
            'school',
            'primary_contact',
            'emergency_contact',
            'attachments',
            'notes',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_hostel_details(self, obj):
        from hostels.serializers import HostelBasicSerializer  # Local import
        if not obj.hostel:
            return None  # Return None if hostel is not set
        try:
            hostel = Hostel.objects.get(id=obj.hostel.get('hostel_id'))
            return {
                'hostel_id': obj.hostel.get('hostel_id'),
                'room': obj.hostel.get('room'),
                'amount_paid': obj.hostel.get('amount_paid'),
                'date_assigned': obj.hostel.get('date_assigned'),
                'hostel': HostelBasicSerializer(
                    hostel).data if 'hostel_id' in obj.hostel else None,
            }
        except ObjectDoesNotExist:
            return None

    def get_transport_details(self, obj):
        from transports.serializers import TransportBasicSerializer  # Local import
        if not obj.transport:
            return None  # Return None if transport is not set
        try:
            transport = Transport.objects.get(id=obj.transport.get('transport_id'))
            return {
                'transport_id': obj.transport.get('transport_id'),
                'seat': obj.transport.get('seat'),
                'amount_paid': obj.transport.get('amount_paid'),
                'date_assigned': obj.transport.get('date_assigned'),
                'transport': TransportBasicSerializer(
                    transport).data if 'transport_id' in obj.transport else None,
            }
        except ObjectDoesNotExist:
            return None

    def get_attachments(self, obj):
        if not obj.user_id:
            return []
        try:
            attachments = Attachment.objects.filter(user_id=obj.user_id, is_deleted=False)
            return AttachmentRelationSerializer(attachments, many=True).data
        except Exception as e:
            # Return empty list if there's any error fetching attachments
            return []

    def get_notes(self, obj):
        notes = Note.objects.filter(user_id=obj.user_id)
        return NoteRelationSerializer(notes, many=True).data

    def get_notifications(self, obj):
        notifications = Notification.objects.filter(creator_id=obj.user_id)
        return NotificationRelationSerializer(notifications, many=True).data

    def get_stage_text(self, obj):
        text = Utils.get_stakeholder_stage(obj.stage)
        return text

    def get_primary_contact(self, obj):
        if not obj.primary_contact:
            return None
        return StakeholderRelationSerializer(obj.primary_contact, context=self.context).data

    def get_emergency_contact(self, obj):
        if not obj.emergency_contact:
            return None
        return StakeholderRelationSerializer(obj.emergency_contact, context=self.context).data

    def get_teaching_duty_details(self, obj):
        if not obj.teaching_duty:
            return None  # Return None if teaching duty is not set
        try:
            creator = CustomUser.objects.get(id=obj.teaching_duty.get('creator_id'))
            return  {
                    'creator_id': obj.teaching_duty.get('creator_id'),
                    'class_grade': obj.teaching_duty.get('class_grade'),
                    'subject':obj.teaching_duty.get('subject'),
                    'day': obj.teaching_duty.get('day'),
                    'period': obj.teaching_duty.get('period'),
                    'classroom': obj.teaching_duty.get('classroom'),
                    'created_at': obj.teaching_duty.get('created_at'),
                    'creator': CustomUserSerializer(creator).data if 'creator_id' in obj.teaching_duty else None
                }
        except ObjectDoesNotExist:
            return None

    def get_non_teaching_duty_details(self, obj):
        if not obj.non_teaching_duty:
            return None  # Return None if teaching duty is not set
        try:
            creator = CustomUser.objects.get(id=obj.non_teaching_duty.get('creator_id'))
            return  {
                    'creator_id': obj.non_teaching_duty.get('creator_id'),
                    'duty_type': obj.non_teaching_duty.get('duty_type'),
                    'date': obj.non_teaching_duty.get('date'),
                    'start_time': obj.non_teaching_duty.get('start_time'),
                    'end_time': obj.non_teaching_duty.get('end_time'),
                    'created_at': obj.non_teaching_duty.get('created_at'),
                    'creator': CustomUserSerializer(creator).data if 'creator_id' in obj.non_teaching_duty else None
                }
        except ObjectDoesNotExist:
            return None


class AdmissionSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    middle_name = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    school_id = serializers.CharField(required=True, validators=[validate_school])
    username = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(required=True, choices=CustomUser.GENDER_CHOICES)
    class_assigned = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    admission_number = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    role = serializers.ChoiceField(required=True, choices=CustomUser.ROLE_CHOICES)
    password = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    parent_name = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    parent_email = serializers.EmailField(required=False, allow_null=True, allow_blank=True)
    stage = serializers.IntegerField(default=1, validators=[validate_stage])
    initial_status = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    admin_notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    date_joined = serializers.DateField(required=False, allow_null=True)
    documents = serializers.ListField(required=False, allow_null=True, validators=[validate_documents])
    emergency_contact_and_phone = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    position = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    employment_type = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    contract_start_date = serializers.DateField(required=False, allow_null=True)
    contract_end_date = serializers.DateField(required=False, allow_null=True)
    annual_leave_entitlement = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    school_email = serializers.EmailField(required=False, allow_null=True, allow_blank=True)
    # permissions = serializers.ListField(required=False, allow_null=True, validators=[validate_permissions])  # COMMENTED OUT


class TeachingDutySerializer(serializers.Serializer):
    stakeholder_id = serializers.CharField(required=True, validators=[validate_stakeholder])
    class_grade = serializers.CharField(max_length=20, required=False, allow_null=True, allow_blank=True)
    subject = serializers.CharField(max_length=20, required=False, allow_null=True, allow_blank=True)
    date = serializers.DateField(default=timezone.now().strftime('%Y-%m-%d'))
    period = serializers.CharField(max_length=20, required=False, allow_null=True, allow_blank=True)
    classroom = serializers.CharField(max_length=20, required=False, allow_null=True, allow_blank=True)
    created_at = serializers.DateTimeField(default=timezone.now())


class NonTeachingDutySerializer(serializers.Serializer):
    stakeholder_id = serializers.CharField(required=True, validators=[validate_stakeholder])
    date = serializers.DateField(default=timezone.now().strftime('%Y-%m-%d'))
    duty_type = serializers.CharField(max_length=20, required=False, allow_null=True, allow_blank=True)
    start_time = serializers.TimeField(required=False, allow_null=True)
    end_time = serializers.TimeField(required=False, allow_null=True)
    created_at = serializers.DateTimeField(default=timezone.now())
