from rest_framework import serializers
from .models import UserRequest, LeavePolicy
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from stakeholders.serializers import StakeholderRelationSerializer
from stakeholders.models import Stakeholder
from attachments.models import Attachment
from attachments.serializers import AttachmentRelationSerializer


class LeavePolicyBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeavePolicy
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'name',
            'applicable_staff',
            'applicable_staffs',
            'max_days',
            'accrual_period',
            'minimum_notice',
            'effective_date',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class LeavePolicyRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    applicable_staffs_details = serializers.SerializerMethodField()

    class Meta:
        model = LeavePolicy
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'name',
            'applicable_staff',
            'applicable_staffs',
            'max_days',
            'accrual_period',
            'minimum_notice',
            'effective_date',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'applicable_staffs_details',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_applicable_staffs_details(self, obj):
        applicable_staffs_ids = obj.applicable_staffs or []
        stakeholders = Stakeholder.objects.filter(id__in=applicable_staffs_ids)  # Fetch users based on IDs in the `users` array
        return StakeholderRelationSerializer(stakeholders, many=True).data


class UserRequestBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRequest
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'supervisor_id',
            'staff_member_id',
            'coverage_staff_id',
            'leave_policy_id',
            'title',
            'type',
            'assignment_type',
            'duty_role_name',
            'coverage_required',
            'leave_type',
            'resource_category',
            'item_name_model',
            'asset_tag_serial_no',
            'description',
            'start_date',
            'end_date',
            'issued_date',
            'returned_date',
            'condition_upon_issue',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class UserRequestRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    staff_member = StakeholderRelationSerializer(read_only=True)
    supervisor = StakeholderRelationSerializer(read_only=True)
    coverage_staff = StakeholderRelationSerializer(read_only=True)
    leave_policy = LeavePolicyBasicSerializer(read_only=True)
    attachments = serializers.SerializerMethodField()

    class Meta:
        model = UserRequest
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'supervisor_id',
            'staff_member_id',
            'coverage_staff_id',
            'leave_policy_id',
            'title',
            'type',
            'assignment_type',
            'duty_role_name',
            'coverage_required',
            'leave_type',
            'resource_category',
            'item_name_model',
            'asset_tag_serial_no',
            'description',
            'start_date',
            'end_date',
            'issued_date',
            'returned_date',
            'condition_upon_issue',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'supervisor',
            'staff_member',
            'coverage_staff',
            'leave_policy',
            'attachments',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_attachments(self, obj):
        attachments = Attachment.objects.filter(leave_request_id=obj.id)
        return AttachmentRelationSerializer(attachments, many=True).data
