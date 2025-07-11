from rest_framework import serializers
from .models import Hostel
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from stakeholders.models import Stakeholder
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.fields import SerializerMethodField


class HostelBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hostel
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'warden_id',
            'name',
            'gender',
            'fees',
            'rooms',
            'assignees',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


# CustomUserSerializer
class HostelRelationSerializer(serializers.ModelSerializer):
    from stakeholders.serializers import StakeholderRelationSerializer
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    warden = StakeholderRelationSerializer(read_only=True)
    assignees_details = SerializerMethodField()  # U
    """
    Serializer for the CustomUser model.
    """
    class Meta:
        model = Hostel
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'warden_id',
            'name',
            'gender',
            'fees',
            'rooms',
            'assignees',
            'assignees_details',
            'status',
            'creator',
            'updated_by',
            'warden',
            'school',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'school', 'warden',  'creator_id', 'updated_by_id', 'created_at', 'updated_at']

    def get_assignees_details(self, obj):
        from stakeholders.serializers import StakeholderRelationSerializer
        try:
            if not hasattr(obj, 'assignees'):
                return None

            assignees = obj.assignees
            if not isinstance(assignees, list):
                return None

            result = []
            for item in assignees:
                stakeholder_id = item.get('stakeholder_id')
                stakeholder = None
                if stakeholder_id:
                    try:
                        stakeholder = Stakeholder.objects.get(id=stakeholder_id)
                    except ObjectDoesNotExist:
                        stakeholder = None

                result.append({
                    'stakeholder_id': stakeholder_id,
                    'room': item.get('room'),
                    'stakeholder': StakeholderRelationSerializer(stakeholder).data if stakeholder else None,
                })
            return result
        except Exception as e:
            print("Debug: Exception occurred:", str(e))
            return None
