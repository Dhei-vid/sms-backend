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
            'phone',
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
            'children',
            'relationship_to_student',
            'occupation',
            'stage',
            'performance_highlights',
            'common_exam_score',
            'last_grade_completed',
            'current_previous_school',
            'transfer_reason',
            'residential_address',
            'admin_notes',
            'initial_status',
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
    primary_contact = StakeholderBasicSerializer(read_only=True)
    emergency_contact = StakeholderBasicSerializer(read_only=True)
    children_details = serializers.SerializerMethodField()
    hostel_details = SerializerMethodField()
    transport_details = SerializerMethodField()
    attachments = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()
    stage_text = SerializerMethodField()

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
            'phone',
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
            'children',
            'children_details',
            'relationship_to_student',
            'occupation',
            'residential_address',
            'stage',
            'stage_text',
            'performance_highlights',
            'common_exam_score',
            'last_grade_completed',
            'current_previous_school',
            'transfer_reason',
            'admin_notes',
            'initial_status',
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
        attachments = Attachment.objects.filter(user_id=obj.user_id)
        return AttachmentRelationSerializer(attachments, many=True).data

    def get_notes(self, obj):
        notes = Note.objects.filter(user_id=obj.user_id)
        return NoteRelationSerializer(notes, many=True).data

    def get_stage_text(self, obj):
        text = Utils.get_stakeholder_stage(obj.stage)
