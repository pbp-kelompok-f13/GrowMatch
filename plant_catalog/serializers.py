from rest_framework import serializers

from plant_catalog.models import Plant
from plant_catalog.validators import validate_plant_image


class PlantSerializer(serializers.ModelSerializer):
    """Serializer katalog tanaman, termasuk rata-rata rating dari review."""

    average_rating = serializers.SerializerMethodField()
    image = serializers.ImageField(
        write_only=True,
        required=False,
        validators=[validate_plant_image],
    )

    class Meta:
        model = Plant
        fields = [
            "id",
            "perenual_id",
            "name",
            "scientific_name",
            "description",
            "image",
            "image_url",
            "image_attribution",
            "indoor",
            "sunlight",
            "watering",
            "watering_interval",
            "difficulty",
            "soil",
            "propagation",
            "pruning_month",
            "growth_rate",
            "maintenance",
            "average_rating",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "image_url",
            "average_rating",
            "created_at",
            "updated_at",
        ]

    def get_average_rating(self, obj) -> float:
        # Pakai annotation dari queryset bila ada (hindari N+1), fallback ke property model.
        value = getattr(obj, "avg_rating", None)
        if value is None:
            value = obj.average_rating
        return round(float(value or 0), 2)