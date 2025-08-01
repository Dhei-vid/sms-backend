from rest_framework import serializers
from .models import Stakeholder
from schools.serializers import SchoolBasicSerializer
from users.serializers import UserBasicSerializer
from rest_framework.fields import SerializerMethodField
from django.core.exceptions import ObjectDoesNotExist
from hostels.models import Hostel
from transports.models import Transport


class StakeholderBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stakeholder
        fields = [
            'id',
            'user_id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'guardian_id',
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
            'address',
            'date_joined',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'created_at', 'updated_at']


class StakeholderRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    user = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    guardian = StakeholderBasicSerializer(read_only=True)
    children_details = serializers.SerializerMethodField()
    hostel_details = SerializerMethodField()
    transport_details = SerializerMethodField()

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
            'guardian_id',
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
            'children_details',  # Nested children details
            'relationship_to_student',
            'occupation',
            'address',
            'date_joined',
            'user',  # Nested creator object
            'creator',  # Nested creator object
            'updated_by',  # Nested creator object
            'school',  # Nested school object
            'guardian',  # Nested guardian object
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'created_at', 'updated_at']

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
