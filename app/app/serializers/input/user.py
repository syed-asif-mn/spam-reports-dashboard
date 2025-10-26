from rest_framework import serializers
from app.models.user import User
from app.utils.phone_utils import standardize_phone_number, validate_phone_number

class CreateUserInputSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=True, max_length=30)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=30)
    email = serializers.EmailField(required=False)
    phone_number = serializers.CharField(required=True)
    password = serializers.CharField(write_only=True, required=True, min_length=5)
    
    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_phone_number(self, value):
        if not validate_phone_number(value):
            raise serializers.ValidationError("Invalid phone number format. Must be 10 digits.")
        standardized = standardize_phone_number(value)
        if User.objects.filter(phone_number=standardized).exists():
            raise serializers.ValidationError("A user with this phone number already exists.")
        return standardized

class LoginUserInputSerializer(serializers.Serializer):
    phone_number = serializers.CharField(required=True, max_length=10, min_length=10)
    password = serializers.CharField(write_only=True, required=True, min_length=5)
    
    def validate_phone_number(self, value):
        if not User.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError("A user with this phone number does not exist.")
        return value