from rest_framework import serializers
from app.utils.phone_utils import standardize_phone_number, validate_phone_number


class CreateContactInputSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=True, max_length=30)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=30)
    phone_number = serializers.CharField(required=True)
    
    def validate_phone_number(self, value):
        if not validate_phone_number(value):
            raise serializers.ValidationError("Invalid phone number format. Must be 10 digits.")
        return standardize_phone_number(value)