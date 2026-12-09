from django.contrib import admin
from .models import GardenPlant


@admin.register(GardenPlant)
class GardenPlantAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "plant",
        "nickname",
        "zone",
        "watering_interval_days",
        "is_outdoor",
        "date_added",
    )
    list_filter = ("zone", "is_outdoor", "date_added")
    search_fields = (
        "user__username",
        "plant__name",
        "nickname",
    )