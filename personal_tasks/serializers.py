from rest_framework import serializers
from .models import PersonalTask
from users.serializers import UserBasicSerializer


class PersonalTaskBasicSerializer(serializers.ModelSerializer):
    user_id = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = PersonalTask
        fields = [
            'id',
            'user_id',
            'task_name',
            'task_type',
            'deadline',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('id', 'created_at', 'updated_at')

    def validate_user_id(self, value):
        from users.models import CustomUser
        if not CustomUser.objects.filter(id=value).exists():
            raise serializers.ValidationError('Invalid user ID.')
        return value

    def create(self, validated_data):
        user_id = validated_data.pop('user_id')
        school_id = validated_data.pop('school_id', None)
        creator_id = validated_data.pop('creator_id', None)
        return PersonalTask.objects.create(
            user_id=user_id,
            school_id=school_id,
            creator_id=creator_id,
            **validated_data,
        )

    def validate_task_type(self, value):
        allowed = ['study', 'personal', 'other']
        if value and value.lower() not in allowed:
            return 'study'
        return (value or 'study').lower()

    def validate_status(self, value):
        allowed = ['pending', 'completed']
        if value and value.lower() not in allowed:
            return 'pending'
        return (value or 'pending').lower()

    def update(self, instance, validated_data):
        validated_data.pop('user_id', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


class PersonalTaskRelationSerializer(serializers.ModelSerializer):
    user = UserBasicSerializer(read_only=True)
    creator = UserBasicSerializer(read_only=True)

    class Meta:
        model = PersonalTask
        fields = [
            'id',
            'user_id',
            'user',
            'creator_id',
            'creator',
            'school_id',
            'task_name',
            'task_type',
            'deadline',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('id', 'created_at', 'updated_at')
