from rest_framework import serializers
from .models import Schedule
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from stakeholders.serializers import StakeholderRelationSerializer


class ScheduleBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Schedule
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'invigilator_id',
            'title',
            'description',
            'type',
            'date',
            'start_time',
            'end_time',
            'location',
            'target_audience',
            'specifics',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class ScheduleRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    invigilator = StakeholderRelationSerializer(read_only=True)
    """
    Serializer for the CustomUser model.
    """

    class Meta:
        model = Schedule
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'invigilator_id',
            'title',
            'description',
            'type',
            'date',
            'start_time',
            'end_time',
            'location',
            'target_audience',
            'specifics',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'invigilator',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']
