from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Profile

User = get_user_model()


class ProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source="user.username",
        required=False,
    )
    email = serializers.EmailField(
        source="user.email",
        required=False,
        allow_blank=True,
    )

    is_staff = serializers.BooleanField(source="user.is_staff", read_only=True)

    class Meta:
        model = Profile
        fields = ["username", "email", "location", "bio", "is_staff"]

    def validate_username(self, value):
        current_user_id = self.instance.user_id if self.instance else None
        if User.objects.filter(username__iexact=value).exclude(
            pk=current_user_id
        ).exists():
            raise serializers.ValidationError(
                "This username is already taken."
            )
        return value

    def validate_email(self, value):
        if value:
            current_user_id = self.instance.user_id if self.instance else None
            if User.objects.filter(email__iexact=value).exclude(
                pk=current_user_id
            ).exists():
                raise serializers.ValidationError(
                    "This email is already used by another account."
                )
        return value

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})

        for attr, value in user_data.items():
            setattr(instance.user, attr, value)

        if user_data:
            instance.user.save()

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance
