from rest_framework import serializers
from .models import School
from users.user_basic_serializers import UserInBasicSerializer
from subscriptions.models import Subscription
from django.core.exceptions import ObjectDoesNotExist
from subscriptions.serializers import SubscriptionBasicSerializer
from rest_framework.fields import SerializerMethodField


class SchoolBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'name',
            'address',
            'motto',
            'type',
            'phone',
            'email',
            'website',
            'term',
            'bank',
            'score',
            'discount',
            'established_date',
            'accreditation_number',
            'license_number',
            'student_capacity',
            'current_enrollment',
            'subscription',
            'color',
            'logo',
            'facebook_url',
            'twitter_url',
            'instagram_url',
            'linkedin_url',
            'is_active',
            'classes',
            'timetable_name',
            'applicable_school_grade',
            'academic_term',
            'school_days',
            'no_of_periods_per_day',
            'default_period_duration',
            'break_periods',
            'subjects',
            'status',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SchoolRelationSerializer(serializers.ModelSerializer):
    creator = UserInBasicSerializer(read_only=True)
    updated_by = UserInBasicSerializer(read_only=True)
    subscription_details = SerializerMethodField()

    class Meta:
        model = School
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'name',
            'address',
            'motto',
            'type',
            'phone',
            'email',
            'website',
            'term',
            'bank',
            'score',
            'discount',
            'established_date',
            'accreditation_number',
            'license_number',
            'student_capacity',
            'current_enrollment',
            'subscription',
            'subscription_details',
            'color',
            'logo',
            'facebook_url',
            'twitter_url',
            'instagram_url',
            'linkedin_url',
            'is_active',
            'classes',
            'timetable_name',
            'applicable_school_grade',
            'academic_term',
            'school_days',
            'no_of_periods_per_day',
            'default_period_duration',
            'break_periods',
            'subjects',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_subscription_details(self, obj):
        try:
            subscription = Subscription.objects.get(id=obj.subscription.get('subscription_id'))
            return {
                'subscription_id': obj.subscription.get('subscription_id'),
                'start_date': obj.subscription.get('start_date'),
                'end_date': obj.subscription.get('end_date'),
                'status': obj.subscription.get('status'),
                'subscription': SubscriptionBasicSerializer(
                    subscription).data if obj.subscription and 'subscription_id' in obj.subscription else None,
            }
        except ObjectDoesNotExist:
            return None


    def validate_email(self, value):
        """Validate email format and uniqueness"""
        if School.objects.filter(email=value).exists():
            raise serializers.ValidationError("A school with this email already exists.")
        return value

    def validate_phone(self, value):
        """Validate phone number format"""
        if not value.replace('+', '').isdigit():
            raise serializers.ValidationError("Phone number must contain only digits and + symbol.")
        return value


