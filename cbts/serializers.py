from rest_framework import serializers
from .models import CbtExam, CbtResult, CbtQuestion
from schools.serializers import SchoolBasicSerializer
from users.serializers import UserBasicSerializer
from stakeholders.serializers import StakeholderBasicSerializer
from rest_framework.fields import SerializerMethodField
from stakeholders.models import Stakeholder
from stakeholders.serializers import StakeholderRelationSerializer
from subjects.models import Subject
from subjects.serializers import SubjectRelationSerializer


class CbtQuestionBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = CbtQuestion
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'question',
            'answer_options',
            'explanation',
            'subject',
            'correct_answer',
            'topic_covered',
            'image',
            'question_type_covered',
            'type',
            'category',
            'tag',
            'instruction',
            'term',
            'status',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CbtQuestionRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)

    class Meta:
        model = CbtQuestion
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'question',
            'answer_options',
            'explanation',
            'subject',
            'correct_answer',
            'topic_covered',
            'image',
            'question_type_covered',
            'type',
            'category',
            'tag',
            'instruction',
            'term',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']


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
            'assessment_name',
            'assessment_type',
            'applicable_grades',
            'applicable_subjects',
            'applicable_subjects_ids',
            'total_marks_available',
            'type',
            'schedule_date',
            'schedule_time',
            'location_venue',
            'assigned_invigilators_ids',
            'question_ids',
            'paper_submission_date',
            'paper_submission_time',
            'score_submission_date',
            'score_submission_time',
            'final_grade',
            'scale_type',
            'question_shuffle',
            'answer_shuffle',
            'partial_credit',
            'max_attempt',
            'display_result',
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
    assigned_invigilators_details = serializers.SerializerMethodField()
    applicable_subjects_details = SerializerMethodField()
    questions_details = serializers.SerializerMethodField()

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
            'assessment_name',
            'assessment_type',
            'applicable_grades',
            'applicable_subjects',
            'applicable_subjects_ids',
            'question_ids',
            'total_marks_available',
            'type',
            'schedule_date',
            'schedule_time',
            'location_venue',
            'assigned_invigilators_ids',
            'paper_submission_date',
            'paper_submission_time',
            'score_submission_date',
            'score_submission_time',
            'final_grade',
            'scale_type',
            'question_shuffle',
            'answer_shuffle',
            'partial_credit',
            'max_attempt',
            'display_result',
            'is_deleted',
            'status',
            'creator',
            'updated_by',
            'user',
            'school',
            'assigned_invigilators_details',
            'applicable_subjects_details',
            'questions_details',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_assigned_invigilators_details(self, obj):
        invigilator_ids = obj.assigned_invigilators_ids or []
        invigilators = Stakeholder.objects.filter(id__in=invigilator_ids)
        return StakeholderRelationSerializer(invigilators, many=True).data

    def get_applicable_subjects_details(self, obj):
        subject_ids = obj.applicable_subjects_ids or []
        subjects = Subject.objects.filter(id__in=subject_ids)
        return SubjectRelationSerializer(subjects, many=True).data

    def get_questions_details(self, obj):
        question_ids = obj.question_ids or []
        questions = CbtQuestion.objects.filter(id__in=question_ids)
        return CbtQuestionRelationSerializer(questions, many=True).data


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
            'is_deleted',
            'creator',
            'updated_by',
            'user',
            'school',
            'exam',
            'stakeholder',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']
