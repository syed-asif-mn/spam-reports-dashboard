from rest_framework import serializers
from app.utils.phone_utils import standardize_phone_number, validate_phone_number

class CreateScamRecordInputSerializer(serializers.Serializer):
    phone_number = serializers.CharField(required=True)
    description = serializers.CharField(required=False, allow_blank=True)
    
    def validate_phone_number(self, value):
        if not validate_phone_number(value):
            raise serializers.ValidationError("Invalid phone number format. Must be 10 digits.")
        return standardize_phone_number(value)

    
