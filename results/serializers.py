from rest_framework import serializers
from .models import ExamResult, SubjectResult
from stakeholders.models import Stakeholder
from django.core.exceptions import ObjectDoesNotExist
from stakeholders.serializers import StakeholderRelationSerializer
from schools.serializers import SchoolRelationSerializer
from schools.models import School


class SubjectResultSerializer(serializers.ModelSerializer):
    teacher_id = serializers.CharField(write_only=True)

    class Meta:
        model = SubjectResult
        fields = [
            'id',
            'teacher_id',
            'subject',
            'class_score',
            'exam_score',
            'first_ca',
            'second_ca',
            'total_score',
            'grade',
            'remarks',
            'teacher',
            'created_at',
            'updated_at'
        ]
        extra_kwargs = {
            'teacher': {'read_only': True},
            'created_at': {'read_only': True},
            'updated_at': {'read_only': True},
        }

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['teacher_id'] = str(instance.teacher.id) if instance.teacher else None
        representation['teacher'] = StakeholderRelationSerializer(instance.teacher).data if instance.teacher else None
        representation['class_score'] = int(instance.class_score)
        representation['exam_score'] = int(instance.exam_score)
        representation['first_ca'] = int(instance.first_ca)
        representation['second_ca'] = int(instance.second_ca)
        representation['total_score'] = int(instance.total_score)
        return representation

    def to_internal_value(self, data):
        if not data:
            raise serializers.ValidationError('Invalid data provided.')

        teacher_id = data.get('teacher_id')
        if not teacher_id:
            raise serializers.ValidationError({'teacher_id': 'This field is required.'})
        try:
            teacher = Stakeholder.objects.get(id=teacher_id, type='teacher')
            data['teacher'] = teacher
        except ObjectDoesNotExist:
            raise serializers.ValidationError({'teacher_id': 'Invalid teacher ID or not a teacher.'})

        return super().to_internal_value(data)

    def validate(self, data):
        teacher_id = data.get('teacher_id')
        if not teacher_id:
            raise serializers.ValidationError({'teacher_id': 'This field is required.'})
        teacher = Stakeholder.objects.filter(id=teacher_id, type='teacher').first()
        if not teacher:
            raise serializers.ValidationError({'teacher_id': 'Invalid teacher ID or teacher does not exist.'})
        data['teacher'] = teacher  # Ensure teacher is added to validated data
        return data


class ExamResultSerializer(serializers.ModelSerializer):
    subject_results = SubjectResultSerializer(many=True)
    student_id = serializers.CharField(write_only=True)

    class Meta:
        model = ExamResult
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'student_id',
            'exam_id',
            'term',
            'session',
            'class_name',
            'grade',
            'subject_results',
            'total_score',
            'average_score',
            'position',
            'teacher_remarks',
            'principal_remarks',
            'creator',
            'updated_by',
            'school',
            'student',
            'created_at',
            'updated_at'
        ]
        extra_kwargs = {
            'student': {'read_only': True},
            'school': {'read_only': True},
            'creator': {'read_only': True},
            'updated_by': {'read_only': True},
        }

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['student_id'] = str(instance.student.id) if instance.student else None
        representation['student'] = StakeholderRelationSerializer(instance.student).data if instance.student else None
        representation['school_id'] = str(instance.school.id) if instance.school else None
        representation['school'] = SchoolRelationSerializer(instance.school).data if instance.school else None
        return representation

    def to_internal_value(self, data):
        if not data:
            raise serializers.ValidationError('Invalid data provided.')

        # Validate and map `student_id` to `student`
        student_id = data.get('student_id')
        if not student_id:
            raise serializers.ValidationError({'student_id': 'This field is required.'})
        try:
            student = Stakeholder.objects.get(id=student_id, type='student')
            data['student'] = student
            data['school_id'] = student.school_id
            data['school'] = School.objects.get(id=student.school_id)
        except ObjectDoesNotExist:
            raise serializers.ValidationError({'student_id': 'Invalid student ID or not a student.'})

        return super().to_internal_value(data)

    def validate(self, data):
        student_id = data.get('student_id')
        if not student_id:
            raise serializers.ValidationError({'student_id': 'This field is required.'})
        student = Stakeholder.objects.filter(id=student_id, type='student').first()
        if not student:
            raise serializers.ValidationError({'student_id': 'Invalid student ID or student does not exist.'})

        return data

    def create(self, validated_data):
        subject_results_data = validated_data.pop('subject_results')

        # Check if an ExamResult with the same student_id, class_name, term, and session exists
        student_id = validated_data.get('student_id')
        class_name = validated_data.get('class_name')
        term = validated_data.get('term')
        session = validated_data.get('session')

        exam_result = ExamResult.objects.filter(
            student_id=student_id,
            class_name=class_name,
            term=term,
            session=session
        ).first()

        if exam_result:
            # Update existing ExamResult
            for attr, value in validated_data.items():
                setattr(exam_result, attr, value)
            exam_result.updated_by_id = self.context['request'].user.id
            exam_result.save()

            # Delete all existing SubjectResults
            exam_result.subject_results.all().delete()
        else:
            # Create new ExamResult
            exam_result = ExamResult.objects.create(**validated_data)

        # Create new SubjectResults from the request payload
        new_subject_results = []
        for subject_result_data in subject_results_data:
            teacher = subject_result_data.pop('teacher')  # Extract teacher object
            subject_result = SubjectResult.objects.create(**subject_result_data, teacher=teacher)
            new_subject_results.append(subject_result)

        # Update the relationship
        exam_result.subject_results.set(new_subject_results)
        return exam_result
