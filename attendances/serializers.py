from rest_framework import serializers
from .models import Attendance
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from stakeholders.serializers import StakeholderBasicSerializer


class AttendanceBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'stakeholder_id',
            'class_name',
            'date',
            'notes',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class AttendanceRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    stakeholder = StakeholderBasicSerializer(read_only=True)
    """
    Serializer for the CustomUser model.
    """

    class Meta:
        model = Attendance
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'stakeholder_id',
            'class_name',
            'date',
            'notes',
            'status',
            'creator',
            'updated_by',
            'school',
            'stakeholder',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator', 'school', 'created_at', 'updated_at']


