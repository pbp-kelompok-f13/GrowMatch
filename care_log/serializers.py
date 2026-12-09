from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from my_garden.models import GardenPlant
from .models import CareActivity
from .validators import validate_care_photo


def build_photo_url(request, photo_field):
    if not photo_field:
        return None
    url = photo_field.url
    if request is not None:
        return request.build_absolute_uri(url)
    return url


class CareActivitySerializer(serializers.ModelSerializer):
    garden_plant = serializers.PrimaryKeyRelatedField(queryset=GardenPlant.objects.none())
    garden_plant_id = serializers.IntegerField(source="garden_plant.id", read_only=True)
    garden_plant_name = serializers.SerializerMethodField()
    activity_type_display = serializers.CharField(
        source="get_activity_type_display",
        read_only=True,
    )
    photo = serializers.ImageField(required=False, allow_null=True)
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = CareActivity
        fields = [
            "id",
            "garden_plant",
            "garden_plant_id",
            "garden_plant_name",
            "activity_type",
            "activity_type_display",
            "activity_date",
            "notes",
            "photo",
            "photo_url",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "garden_plant_id",
            "garden_plant_name",
            "activity_type_display",
            "photo_url",
            "created_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request is not None and getattr(request.user, "is_authenticated", False):
            self.fields["garden_plant"].queryset = GardenPlant.objects.filter(
                user=request.user
            ).select_related("plant")

    def to_internal_value(self, data):
        # Dukung payload `garden_plant_id` maupun `garden_plant`
        if hasattr(data, "get") and "garden_plant" not in data and "garden_plant_id" in data:
            mutable = data.copy()
            mutable["garden_plant"] = mutable["garden_plant_id"]
            data = mutable
        return super().to_internal_value(data)

    def validate_photo(self, value):
        if value:
            try:
                validate_care_photo(value)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(exc.messages)
        return value

    def get_garden_plant_name(self, obj):
        return obj.garden_plant.display_name

    def get_photo_url(self, obj):
        return build_photo_url(self.context.get("request"), obj.photo)


class GrowthJournalEntrySerializer(serializers.ModelSerializer):
    activity_type_display = serializers.CharField(
        source="get_activity_type_display",
        read_only=True,
    )
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = CareActivity
        fields = [
            "id",
            "activity_type",
            "activity_type_display",
            "activity_date",
            "notes",
            "photo_url",
            "created_at",
        ]

    def get_photo_url(self, obj):
        return build_photo_url(self.context.get("request"), obj.photo)
