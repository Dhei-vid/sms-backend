from rest_framework import serializers
from .models import Stakeholder
from schools.serializers import SchoolBasicSerializer
from users.serializers import UserBasicSerializer


class StakeholderBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stakeholder
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'type',
            'phone',
            'status',
            'position',
            'subjects',
            'class_assigned',
            'qualification',
            'salary',
            'business',
            'services',
            'contracts',
            'grade',
            'age',
            'guardian',
            'performance',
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
    school = SchoolBasicSerializer(read_only=True)

    class Meta:
        model = Stakeholder
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'type',
            'phone',
            'status',
            'position',
            'subjects',
            'class_assigned',
            'qualification',
            'salary',
            'business',
            'services',
            'contracts',
            'grade',
            'age',
            'guardian',
            'performance',
            'children',
            'relationship_to_student',
            'occupation',
            'address',
            'date_joined',
            'creator',  # Nested creator object
            'updated_by',  # Nested creator object
            'school',  # Nested school object
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'created_at', 'updated_at']
