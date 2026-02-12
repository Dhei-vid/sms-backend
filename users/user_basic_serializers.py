from rest_framework import serializers
from .models import CustomUser


class UserInBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'username',
            'first_name',
            'last_name',
            'middle_name',
            'email',
            'date_of_birth',
            'gender',
            'status',
            'is_active',
            'is_staff',
            'is_superuser',
            'role',
            'phone_number',
            'residential_address',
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
            'groups',
            'user_permissions',
            # 'ip_address',
            # 'last_login_ip',
            # 'ip_addresses',
            # 'last_login',
            'permissions',
            'date_joined',
            'updated_at'
        ]
        read_only_fields = ['id', 'date_joined', 'updated_at']
