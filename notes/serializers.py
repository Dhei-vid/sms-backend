from rest_framework import serializers
from .models import Note
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from users.models import CustomUser


class NoteBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Note
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'user_id',
            'title',
            'description',
            'type',
            'users_favorite',
            'duration',
            'learning_objectives',
            'instructional_materials',
            'teaching_activities',
            'assessment',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class NoteRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    user = UserBasicSerializer(read_only=True)
    users_favorite_details = serializers.SerializerMethodField()

    class Meta:
        model = Note
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'user_id',
            'title',
            'description',
            'type',
            'users_favorite',
            'duration',
            'learning_objectives',
            'instructional_materials',
            'teaching_activities',
            'assessment',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'user',
            'users_favorite_details',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_users_favorite_details(self, obj):
        user_ids = obj.users_favorite or []
        users = CustomUser.objects.filter(id__in=user_ids)
        return UserBasicSerializer(users, many=True).data
