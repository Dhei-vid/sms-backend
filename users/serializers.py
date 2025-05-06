from rest_framework import serializers
from .models import CustomUser


# CustomUserSerializer
class CustomUserSerializer(serializers.ModelSerializer):
    """
    Serializer for the CustomUser model.
    """
    class Meta:
        model = CustomUser
        fields = [
            'id',
            'creator_id',
            'username',
            'first_name',
            'last_name',
            'email',
            'birthday',
            'gender',
            'status',
            'is_active',
            'is_staff',
            'is_superuser',
            'role',
            'profile_image_url',
            'profile_image_public_id',
            'language_preference',
            'theme',
            'api_usage',
            'model_preferences',
            'training_data',
            'personalization_settings',
            'two_factor_enabled',
            'data_sharing_consent',
            'date_joined',
            'updated_at'
        ]
        read_only_fields = ['id', 'creator_id', 'date_joined', 'updated_at']


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
