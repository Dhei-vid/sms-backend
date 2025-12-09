from rest_framework import serializers
from .models import Subject
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from stakeholders.serializers import StakeholderRelationSerializer


class SubjectBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'head_of_department_id',
            'name',
            'code',
            'applicable_grade',
            'credit_units',
            'continuous_assessment',
            'final_exam',
            'curriculum_standard',
            'content_outline_table',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class SubjectRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    head_of_department = StakeholderRelationSerializer(read_only=True)
    """
    Serializer for the CustomUser model.
    """

    class Meta:
        model = Subject
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'head_of_department_id',
            'name',
            'code',
            'applicable_grade',
            'credit_units',
            'continuous_assessment',
            'final_exam',
            'curriculum_standard',
            'content_outline_table',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'head_of_department',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']
