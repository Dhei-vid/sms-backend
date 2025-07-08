from rest_framework import serializers
from .models import Transport
from users.serializers import UserBasicSerializer
from stakeholders.serializers import StakeholderBasicSerializer
from schools.serializers import SchoolBasicSerializer
from stakeholders.models import Stakeholder
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.fields import SerializerMethodField


class TransportBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transport
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'driver_id',
            'number',
            'route',
            'seats',
            'assignees',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


# CustomUserSerializer
class TransportRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    driver = StakeholderBasicSerializer(read_only=True)
    assignees_details = SerializerMethodField()  # U
    """
    Serializer for the CustomUser model.
    """
    class Meta:
        model = Transport
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'driver_id',
            'number',
            'route',
            'seats',
            'assignees',
            'assignees_details',
            'status',
            'creator',
            'updated_by',
            'driver',
            'school',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'school', 'driver',  'creator_id', 'updated_by_id', 'created_at', 'updated_at']

    def get_assignees_details(self, obj):
        # print("Debug: Entering get_assignees method")  # Log entry into the method
        try:
            if not hasattr(obj, 'assignees'):
                # print("Debug: 'obj' has no attribute 'assignees'")
                return None

            assignees = obj.assignees
            if not isinstance(assignees, list):
                # print("Debug: 'assignees' is not a list")
                return None

            result = []
            for item in assignees:
                # print("Debug: Processing item:", item)  # Log each item
                stakeholder_id = item.get('stakeholder_id')
                stakeholder = None
                if stakeholder_id:
                    try:
                        stakeholder = Stakeholder.objects.get(id=stakeholder_id)
                    except ObjectDoesNotExist:
                        # print(f"Debug: Stakeholder with id {stakeholder_id} does not exist")
                        stakeholder = None

                result.append({
                    'stakeholder_id': stakeholder_id,
                    'seat': item.get('seat'),
                    'stakeholder': StakeholderBasicSerializer(stakeholder).data if stakeholder else None,
                })

            # print("Debug: Final assignees list:", result)  # Log the final result
            return result
        except Exception as e:
            print("Debug: Exception occurred:", str(e))
            return None
