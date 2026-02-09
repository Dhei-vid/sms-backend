from rest_framework import serializers
from .models import Class
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer


class ClassBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Class
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'name',
            'code',
            'level',
            'capacity',
            'current_enrollment',
            'class_teacher_id',
            'description',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class ClassRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)

    class Meta:
        model = Class
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'name',
            'code',
            'level',
            'capacity',
            'current_enrollment',
            'class_teacher_id',
            'description',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator_id', 'updated_by_id', 'created_at', 'updated_at', 'is_deleted', 'deleted_at']
