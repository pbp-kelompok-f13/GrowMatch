from datetime import date, datetime, timedelta

from django.db.models import Max
from django.utils import timezone

from care_log.models import CareActivity
from recommendation.models import RecommendationRequest
from recommendation.weather import LocationNotFound, geocode, get_current_weather

HOT_WEATHER_TEMP_C = 32
HOT_WEATHER_MAX_HUMIDITY = 55
HUMID_OUTDOOR_MIN_HUMIDITY = 85


def _to_local_date(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            return timezone.localtime(value).date()
        return value.date()
    if isinstance(value, date):
        return value
    return None


def get_user_weather(user):
    """Ambil cuaca saat ini dari Open-Meteo berdasarkan lokasi terakhir user.

    Prioritas lokasi:
    1. RecommendationRequest terbaru milik user (koordinat atau nama lokasi).
    2. Profile.location milik user.
    Mengembalikan dict {"city", "temperature", "humidity"} atau None jika gagal.
    """
    if user is None or not getattr(user, "is_authenticated", False):
        return None

    latest_rec = RecommendationRequest.objects.filter(user=user).first()
    if latest_rec is not None:
        if latest_rec.latitude is not None and latest_rec.longitude is not None:
            current = get_current_weather(latest_rec.latitude, latest_rec.longitude)
            if current is not None:
                return {
                    "city": latest_rec.city,
                    "temperature": current["temperature"],
                    "humidity": current["humidity"],
                }
            return None
        if latest_rec.location_name.strip():
            return _fetch_weather_by_location_name(latest_rec.location_name.strip())

    profile = getattr(user, "profile", None)
    profile_location = (profile.location or "").strip() if profile is not None else ""
    if profile_location:
        return _fetch_weather_by_location_name(profile_location)

    return None


def _fetch_weather_by_location_name(location_name):
    try:
        loc = geocode(location_name)
    except LocationNotFound:
        return None
    if loc is None:
        return None

    current = get_current_weather(loc["latitude"], loc["longitude"])
    if current is None:
        return None

    city = loc["name"].split(",")[0].strip() or location_name
    return {
        "city": city,
        "temperature": current["temperature"],
        "humidity": current["humidity"],
    }


def compute_watering_reminder(garden_plant, weather=None, last_watered_at=None, today=None):
    """Hitung jadwal penyiraman adaptif untuk satu GardenPlant."""
    today = today or timezone.localdate()
    base_interval = max(1, int(garden_plant.watering_interval_days or 3))

    ref_date = _to_local_date(last_watered_at)
    if ref_date is None:
        ref_date = _to_local_date(garden_plant.date_added) or today

    temp = weather.get("temperature") if weather else None
    humidity = weather.get("humidity") if weather else None

    adjusted_interval = base_interval
    adjustment = "normal"

    if (
        temp is not None
        and humidity is not None
        and temp >= HOT_WEATHER_TEMP_C
        and humidity <= HOT_WEATHER_MAX_HUMIDITY
    ):
        adjusted_interval = max(1, base_interval - 1)
        adjustment = "hot_weather"
    elif (
        garden_plant.is_outdoor
        and humidity is not None
        and humidity >= HUMID_OUTDOOR_MIN_HUMIDITY
    ):
        adjusted_interval = base_interval + 1
        adjustment = "weather_delayed"

    next_due_date = ref_date + timedelta(days=adjusted_interval)
    days_until_due = (next_due_date - today).days

    if days_until_due < 0:
        status = "overdue"
    elif days_until_due == 0:
        status = "due_today"
    elif adjustment == "weather_delayed":
        status = "weather_delayed"
    else:
        status = "upcoming"

    if adjustment == "hot_weather":
        reason = (
            f"Cuaca panas & kering ({temp:g}°C, kelembapan {humidity:g}%) — "
            "jadwal siram dipercepat 1 hari."
        )
    elif adjustment == "weather_delayed":
        reason = (
            f"Cuaca outdoor lembap/hujan (kelembapan {humidity:g}%) — "
            "jadwal siram ditunda 1 hari."
        )
    else:
        reason = f"Jadwal siram normal setiap {base_interval} hari."

    if status == "overdue":
        badge_label = f"Overdue {abs(days_until_due)}d"
    elif status == "due_today":
        badge_label = f"Due today · {temp:g}°C" if adjustment == "hot_weather" else "Due today"
    elif status == "weather_delayed":
        badge_label = "Delayed · Humid"
    else:
        badge_label = f"Next in {days_until_due}d"

    return {
        "status": status,
        "days_until_due": days_until_due,
        "next_due_date": next_due_date.isoformat(),
        "reason": reason,
        "badge_label": badge_label,
    }


def build_garden_reminders(user, garden_plants, weather=None, fetch_weather=True, today=None):
    """Bangun peta reminder untuk sekumpulan GardenPlant tanpa N+1 query."""
    plant_list = list(garden_plants)
    if weather is None and fetch_weather:
        weather = get_user_weather(user)

    plant_ids = [item.id for item in plant_list]
    last_watered_map = {}
    if plant_ids:
        rows = (
            CareActivity.objects.filter(
                garden_plant_id__in=plant_ids,
                activity_type=CareActivity.ActivityType.WATERING,
            )
            .values("garden_plant_id")
            .annotate(last_watered=Max("activity_date"))
        )
        last_watered_map = {row["garden_plant_id"]: row["last_watered"] for row in rows}

    reminder_map = {}
    due_plants = []
    for item in plant_list:
        reminder = compute_watering_reminder(
            item,
            weather=weather,
            last_watered_at=last_watered_map.get(item.id),
            today=today,
        )
        reminder_map[item.id] = reminder
        if reminder["status"] in ("overdue", "due_today"):
            due_plants.append((item, reminder))

    return weather, reminder_map, due_plants
