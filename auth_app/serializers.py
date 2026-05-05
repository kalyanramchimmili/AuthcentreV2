from rest_framework import serializers


class signupSerializer(serializers.Serializer):
    fname = serializers.CharField(required=True, help_text="First Name of client, under 50 characters")
    lname = serializers.CharField(required=True, help_text="Last Name of client, under 50 characters")
    email = serializers.EmailField(required=True, help_text="Valid Email Address of client")
    password = serializers.CharField(required=True, min_length=8,
                                     help_text="Password of client, must be atleast 8 characters")
    confirm_password = serializers.CharField(required=True, help_text="should match with above password")

    def validate(self, data):
        if data["password"] != data["confirm_password"]:
            raise serializers.ValidationError(
                {"password": "Passwords do not match"}
            )
        return data


class loginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True, help_text="Valid Email Address of client")
    password = serializers.CharField(required=True, min_length=8,
                                     help_text="Password of client, must be atleast 8 characters")

class passwordResetSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=False, allow_blank=True,
                                         help_text="Current password (required only if user already has one)")
    new_password = serializers.CharField(required=True, min_length=8,
                                         help_text="New password, must be at least 8 characters")
    confirm_password = serializers.CharField(required=True, min_length=8,
                                             help_text="Must match new_password")

    def validate(self, data):
        if data["new_password"] != data["confirm_password"]:
            raise serializers.ValidationError(
                {"new_password": "Passwords do not match"}
            )
        return data
