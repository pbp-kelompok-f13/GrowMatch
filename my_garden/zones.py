from collections import OrderedDict

from django.db.models import Count
from django.utils import timezone

from care_log.models import CareActivity
from .models import GardenPlant


def get_zone_summary(user):
    """Kembalikan (total_plants, list dict zona + jumlah tanaman milik user)."""
    counts = dict(
        GardenPlant.objects.filter(user=user)
        .values_list("zone")
        .annotate(total=Count("id"))
    )
    zones = []
    total_plants = 0
    for value, label in GardenPlant.Zone.choices:
        count = counts.get(value, 0)
        total_plants += count
        zones.append({"value": value, "label": label, "count": count})
    return total_plants, zones


def group_plants_by_zone(garden_plants):
    """Kelompokkan GardenPlant berdasarkan urutan pilihan Zone (hanya zona terisi)."""
    grouped = OrderedDict()
    for value, label in GardenPlant.Zone.choices:
        grouped[value] = {"value": value, "label": label, "plants": []}

    for item in garden_plants:
        bucket = grouped.get(item.zone) or grouped[GardenPlant.Zone.OTHER]
        bucket["plants"].append(item)

    return [group for group in grouped.values() if group["plants"]]


def water_zone_plants(user, zone, skip_already_watered_today=False):
    """Buat CareActivity penyiraman massal (bulk_create) untuk semua tanaman user di zona."""
    zone_labels = dict(GardenPlant.Zone.choices)
    if zone not in zone_labels:
        raise ValueError(f"Invalid zone: {zone}")

    plants = list(
        GardenPlant.objects.filter(user=user, zone=zone).select_related("plant")
    )
    if not plants:
        return []

    now = timezone.now()
    if skip_already_watered_today:
        today = timezone.localdate(now)
        already_watered_ids = set(
            CareActivity.objects.filter(
                user=user,
                garden_plant__in=plants,
                activity_type=CareActivity.ActivityType.WATERING,
                activity_date__date=today,
            ).values_list("garden_plant_id", flat=True)
        )
        plants = [p for p in plants if p.id not in already_watered_ids]
        if not plants:
            return []

    zone_label = zone_labels[zone]
    activities = [
        CareActivity(
            user=user,
            garden_plant=plant,
            activity_type=CareActivity.ActivityType.WATERING,
            activity_date=now,
            notes=f"Bulk quick water ({zone_label})",
        )
        for plant in plants
    ]
    return CareActivity.objects.bulk_create(activities)
