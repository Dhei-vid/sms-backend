from rest_framework import serializers
from .models import CbtExam, CbtResult
from schools.serializers import SchoolBasicSerializer
from users.serializers import UserBasicSerializer
from stakeholders.serializers import StakeholderBasicSerializer
from rest_framework.fields import SerializerMethodField
from django.core.exceptions import ObjectDoesNotExist


class CbtExamBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = CbtExam
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'user_id',
            'school_id',
            'title',
            'category',
            'subject',
            'questions',
            'duration',
            'total_questions',
            'completed',
            'status',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CbtExamRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    user = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)

    class Meta:
        model = CbtExam
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'user_id',
            'school_id',
            'title',
            'category',
            'subject',
            'questions',
            'duration',
            'total_questions',
            'completed',
            'status',
            'creator',
            'updated_by',
            'user',
            'school',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'created_at', 'updated_at', 'user', 'school']


class CbtResultBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = CbtResult
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'user_id',
            'school_id',
            'exam_id',
            'stakeholder_id',
            'answers',
            'percentage',
            'score',
            'total_time_spent',
            'completed_at',
            'term',
            'status',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CbtResultRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    user = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    exam = CbtExamBasicSerializer(read_only=True)
    stakeholder = StakeholderBasicSerializer(read_only=True)

    class Meta:
        model = CbtResult
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'user_id',
            'school_id',
            'exam_id',
            'stakeholder_id',
            'answers',
            'percentage',
            'score',
            'total_time_spent',
            'completed_at',
            'term',
            'status',
            'creator',
            'updated_by',
            'user',
            'school',
            'exam',
            'stakeholder',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'created_at', 'updated_at', 'user', 'school', 'exam', 'stakeholder',]