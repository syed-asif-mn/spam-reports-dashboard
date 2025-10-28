from rest_framework import serializers
from app.models.user import User

class UserOutputSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField(
        help_text="User's full name (combination of first and last name)"
    )
    id = serializers.UUIDField(
        help_text="Unique identifier for the user"
    )
    first_name = serializers.CharField(
        help_text="User's first name"
    )
    last_name = serializers.CharField(
        help_text="User's last name"
    )
    email = serializers.EmailField(
        help_text="User's email address (if provided)"
    )
    phone_number = serializers.CharField(
        help_text="User's phone number (10 digits)"
    )

    class Meta:
        model = User
        fields = (
            'id', 
            'first_name', 
            'last_name', 
            'full_name', 
            'email', 
            'phone_number', 
        )

    def get_full_name(self, obj: User):
        return obj.get_full_name()