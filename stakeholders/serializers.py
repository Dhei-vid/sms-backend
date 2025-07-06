from rest_framework import serializers
from .models import Stakeholder
from schools.serializers import SchoolBasicSerializer
from users.serializers import UserBasicSerializer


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
            'subjects',
            'class_assigned',
            'qualification',
            'salary',
            'business',
            'services',
            'contracts',
            'grade',
            'age',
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
    user = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    guardian = StakeholderBasicSerializer(read_only=True)
    children_details = serializers.SerializerMethodField()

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
            'subjects',
            'class_assigned',
            'qualification',
            'salary',
            'business',
            'services',
            'contracts',
            'grade',
            'age',
            'performance',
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
