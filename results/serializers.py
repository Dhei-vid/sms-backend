from rest_framework import serializers
from .models import ExamResult, SubjectResult

class SubjectResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubjectResult
        fields = '__all__'

class ExamResultSerializer(serializers.ModelSerializer):
    subject_results = SubjectResultSerializer(many=True)

    class Meta:
        model = ExamResult
        fields = '__all__'

    def create(self, validated_data):
        subject_results_data = validated_data.pop('subject_results')
        exam_result = ExamResult.objects.create(**validated_data)
        for subject_result_data in subject_results_data:
            subject_result = SubjectResult.objects.create(**subject_result_data)
            exam_result.subject_results.add(subject_result)
        return exam_result