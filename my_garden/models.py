from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from plant_catalog.models import Plant


class GardenPlant(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="garden_plants",
    )

    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="garden_entries",
    )

    nickname = models.CharField(
        max_length=100,
        blank=True,
        help_text="Nama panggilan tanaman di kebun pribadi.",
    )

    date_added = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(
        blank=True,
        help_text="Catatan tentang tanaman.",
    )

    watering_interval_days = models.PositiveSmallIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(60)],
        help_text="Interval penyiraman normal dalam hari (1–60 hari).",
    )

    is_outdoor = models.BooleanField(
        default=False,
        help_text="Centang jika tanaman diletakkan di luar ruangan.",
    )

    class Meta:
        ordering = ["-date_added"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "plant"],
                name="unique_user_garden_plant",
            )
        ]

    @property
    def display_name(self):
        return self.nickname.strip() or self.plant.name

    def __str__(self):
        return f"{self.user} - {self.plant.name}"