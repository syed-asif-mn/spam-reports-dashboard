from rest_framework import serializers
from app.models.interaction import Interaction, InteractionType
from app.utils.phone_utils import standardize_phone_number, validate_phone_number

class CreateInteractionInputSerializer(serializers.Serializer):
    receiver_phone = serializers.CharField(required=True)
    type = serializers.ChoiceField(choices=InteractionType.choices)
    duration = serializers.IntegerField(required=False, min_value=0)
    message_content = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.JSONField(required=False, default=dict)
    
    def validate_receiver_phone(self, value):
        if not validate_phone_number(value):
            raise serializers.ValidationError("Invalid phone number format")
        return standardize_phone_number(value)
    
    def validate(self, data):
        # Validate type-specific fields
        if data['type'] == InteractionType.CALL and not data.get('duration'):
            raise serializers.ValidationError({"duration": "Duration is required for calls"})
        if data['type'] == InteractionType.MESSAGE and not data.get('message_content'):
            raise serializers.ValidationError({"message_content": "Message content is required"})
        return data