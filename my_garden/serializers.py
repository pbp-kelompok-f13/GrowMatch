from rest_framework import serializers

from plant_catalog.models import Plant
from .models import GardenPlant
from .reminders import compute_watering_reminder


class WateringReminderSerializer(serializers.Serializer):
    status = serializers.CharField()
    days_until_due = serializers.IntegerField()
    next_due_date = serializers.CharField()
    reason = serializers.CharField()


class GardenPlantSerializer(serializers.ModelSerializer):
    plant_id = serializers.PrimaryKeyRelatedField(
        source="plant",
        queryset=Plant.objects.all(),
    )
    plant_name = serializers.CharField(source="plant.name", read_only=True)
    scientific_name = serializers.CharField(source="plant.scientific_name", read_only=True)
    image_url = serializers.CharField(source="plant.image_url", read_only=True)
    zone_display = serializers.CharField(source="get_zone_display", read_only=True)
    watering_reminder = serializers.SerializerMethodField()

    class Meta:
        model = GardenPlant
        fields = [
            "id",
            "plant_id",
            "plant_name",
            "scientific_name",
            "image_url",
            "nickname",
            "notes",
            "date_added",
            "watering_interval_days",
            "is_outdoor",
            "zone",
            "zone_display",
            "watering_reminder",
        ]
        read_only_fields = [
            "id",
            "plant_name",
            "scientific_name",
            "image_url",
            "date_added",
            "zone_display",
            "watering_reminder",
        ]

    def to_internal_value(self, data):
        # Dukung payload Flutter catalog (`plant`) maupun My Garden (`plant_id`)
        if isinstance(data, dict) and "plant_id" not in data and "plant" in data:
            mutable = data.copy()
            mutable["plant_id"] = mutable["plant"]
            data = mutable
        return super().to_internal_value(data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["plant_id"] = str(instance.plant_id)
        return data

    def get_watering_reminder(self, obj):
        reminder_map = self.context.get("reminder_map")
        if reminder_map is not None and obj.id in reminder_map:
            reminder = reminder_map[obj.id]
        else:
            reminder = compute_watering_reminder(
                obj,
                weather=self.context.get("weather"),
            )
        return {
            "status": reminder["status"],
            "days_until_due": reminder["days_until_due"],
            "next_due_date": reminder["next_due_date"],
            "reason": reminder["reason"],
        }


class BulkWaterZoneSerializer(serializers.Serializer):
    zone = serializers.ChoiceField(choices=GardenPlant.Zone.choices)
    skip_already_watered_today = serializers.BooleanField(required=False, default=False)
