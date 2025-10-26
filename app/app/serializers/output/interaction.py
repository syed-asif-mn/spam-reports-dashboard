from rest_framework import serializers
from app.models.interaction import Interaction
from app.serializers.output.user import UserOutputSerializer

class InteractionOutputSerializer(serializers.ModelSerializer):
    initiator = UserOutputSerializer()
    receiver_user = UserOutputSerializer()
    
    class Meta:
        model = Interaction
        fields = (
            'id',
            'initiator',
            'receiver_phone',
            'receiver_user',
            'type',
            'duration',
            'message_content',
            'metadata',
            'created_at',
            'updated_at'
        )
        
class InteractionStatsSerializer(serializers.Serializer):
    total_calls = serializers.IntegerField()
    total_messages = serializers.IntegerField()
    total_spam_reports = serializers.IntegerField()
    average_call_duration = serializers.FloatField()
    total_unique_contacts = serializers.IntegerField()
    interactions_by_type = serializers.DictField()
    interactions_by_hour = serializers.DictField()
    top_contacts = serializers.ListField()