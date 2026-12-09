from datetime import date, datetime, timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Profile
from care_log.models import CareActivity
from my_garden.models import GardenPlant
from my_garden.reminders import compute_watering_reminder, get_user_weather
from plant_catalog.models import Plant
from recommendation.models import RecommendationRequest
from recommendation.weather import LocationNotFound


def make_plant(name="Monstera", **kwargs):
    data = {
        "scientific_name": f"{name} deliciosa",
        "image_url": "https://example.com/plant.jpg",
        "indoor": True,
        "watering": "Average",
        "difficulty": "Low",
    }
    data.update(kwargs)
    return Plant.objects.create(name=name, **data)


class WateringReminderLogicTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("kaysan")
        self.plant = make_plant("Monstera")
        self.garden_plant = GardenPlant.objects.create(
            user=self.user,
            plant=self.plant,
            nickname="Monstera Meja",
            watering_interval_days=3,
            is_outdoor=False,
        )
        self.today = date(2026, 12, 9)

    def test_normal_upcoming_schedule_without_weather(self):
        last = timezone.make_aware(datetime(2026, 12, 8, 9, 0))
        reminder = compute_watering_reminder(
            self.garden_plant,
            weather=None,
            last_watered_at=last,
            today=self.today,
        )
        self.assertEqual(reminder["status"], "upcoming")
        self.assertEqual(reminder["days_until_due"], 2)
        self.assertEqual(reminder["next_due_date"], "2026-12-11")
        self.assertEqual(reminder["badge_label"], "Next in 2d")

    def test_overdue_schedule(self):
        last = timezone.make_aware(datetime(2026, 12, 5, 9, 0))
        reminder = compute_watering_reminder(
            self.garden_plant,
            weather=None,
            last_watered_at=last,
            today=self.today,
        )
        self.assertEqual(reminder["status"], "overdue")
        self.assertEqual(reminder["days_until_due"], -1)
        self.assertEqual(reminder["badge_label"], "Overdue 1d")

    def test_hot_dry_weather_accelerates_by_one_day(self):
        # Interval 3 -> 2 hari karena >= 32°C dan kelembapan <= 55%
        last = timezone.make_aware(datetime(2026, 12, 7, 9, 0))
        hot_weather = {"city": "Depok", "temperature": 33.0, "humidity": 50}
        reminder = compute_watering_reminder(
            self.garden_plant,
            weather=hot_weather,
            last_watered_at=last,
            today=self.today,
        )
        self.assertEqual(reminder["status"], "due_today")
        self.assertEqual(reminder["days_until_due"], 0)
        self.assertEqual(reminder["next_due_date"], "2026-12-09")
        self.assertIn("33°C", reminder["badge_label"])
        self.assertIn("dipercepat 1 hari", reminder["reason"])

    def test_humid_weather_delays_outdoor_plant_by_one_day(self):
        self.garden_plant.is_outdoor = True
        self.garden_plant.save(update_fields=["is_outdoor"])
        last = timezone.make_aware(datetime(2026, 12, 6, 9, 0))
        humid_weather = {"city": "Bogor", "temperature": 25.0, "humidity": 90}
        reminder = compute_watering_reminder(
            self.garden_plant,
            weather=humid_weather,
            last_watered_at=last,
            today=self.today,
        )
        self.assertEqual(reminder["status"], "weather_delayed")
        self.assertEqual(reminder["days_until_due"], 1)
        self.assertEqual(reminder["next_due_date"], "2026-12-10")
        self.assertEqual(reminder["badge_label"], "Delayed · Humid")

    def test_humid_weather_does_not_delay_indoor_plant(self):
        last = timezone.make_aware(datetime(2026, 12, 6, 9, 0))
        humid_weather = {"city": "Bogor", "temperature": 25.0, "humidity": 90}
        reminder = compute_watering_reminder(
            self.garden_plant,
            weather=humid_weather,
            last_watered_at=last,
            today=self.today,
        )
        self.assertEqual(reminder["status"], "due_today")
        self.assertEqual(reminder["days_until_due"], 0)

    @patch("my_garden.reminders.get_current_weather")
    def test_get_user_weather_from_recommendation(self, mock_weather):
        mock_weather.return_value = {"temperature": 32.5, "humidity": 52}
        RecommendationRequest.objects.create(
            user=self.user,
            location_name="Depok, Indonesia",
            latitude=-6.4,
            longitude=106.8,
            space_type="indoor",
            watering_frequency="average",
            experience_level="beginner",
        )
        result = get_user_weather(self.user)
        self.assertEqual(result, {"city": "Depok", "temperature": 32.5, "humidity": 52})

    @patch("my_garden.reminders.get_current_weather")
    @patch("my_garden.reminders.geocode")
    def test_get_user_weather_from_profile_and_fallback(self, mock_geocode, mock_weather):
        Profile.objects.create(user=self.user, location="Bandung")
        mock_geocode.return_value = {"name": "Bandung, Indonesia", "latitude": -6.9, "longitude": 107.6}
        mock_weather.return_value = {"temperature": 26.0, "humidity": 88}
        result = get_user_weather(self.user)
        self.assertEqual(result, {"city": "Bandung", "temperature": 26.0, "humidity": 88})

        mock_geocode.side_effect = LocationNotFound("Unknown")
        self.assertIsNone(get_user_weather(self.user))


class MyGardenWebViewTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("kaysan")
        self.plant = make_plant("Pothos")
        self.garden_plant = GardenPlant.objects.create(
            user=self.user,
            plant=self.plant,
            nickname="Pothos Kamar",
            watering_interval_days=2,
            is_outdoor=False,
        )
        self.client.force_login(self.user)

    @patch("my_garden.reminders.get_user_weather")
    def test_index_renders_weather_banner_and_due_badge(self, mock_weather):
        mock_weather.return_value = {"city": "Depok", "temperature": 33.0, "humidity": 50}
        CareActivity.objects.create(
            user=self.user,
            garden_plant=self.garden_plant,
            activity_type=CareActivity.ActivityType.WATERING,
            activity_date=timezone.now() - timedelta(days=1),
        )
        response = self.client.get(reverse("my_garden:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cuaca Depok")
        self.assertContains(response, "Due today · 33°C")

    def test_edit_updates_watering_interval_and_outdoor_flag(self):
        response = self.client.post(
            reverse("my_garden:edit", args=[self.garden_plant.id]),
            {
                "nickname": "Pothos Balkon",
                "notes": "Kena matahari pagi",
                "zone": GardenPlant.Zone.BALCONY,
                "watering_interval_days": 5,
                "is_outdoor": "on",
            },
        )
        self.assertRedirects(response, reverse("my_garden:index"))
        self.garden_plant.refresh_from_db()
        self.assertEqual(self.garden_plant.nickname, "Pothos Balkon")
        self.assertEqual(self.garden_plant.zone, GardenPlant.Zone.BALCONY)
        self.assertEqual(self.garden_plant.watering_interval_days, 5)
        self.assertTrue(self.garden_plant.is_outdoor)


@patch("my_garden.reminders.get_user_weather", return_value={"city": "Depok", "temperature": 33.0, "humidity": 50})
class MyGardenAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("kaysan")
        self.other = User.objects.create_user("deo")
        self.plant_a = make_plant("Monstera")
        self.plant_b = make_plant("Calathea")
        self.mine = GardenPlant.objects.create(
            user=self.user,
            plant=self.plant_a,
            nickname="Monstera Meja",
            watering_interval_days=3,
            is_outdoor=False,
        )
        self.theirs = GardenPlant.objects.create(
            user=self.other,
            plant=self.plant_a,
            nickname="Punya Deo",
        )
        self.list_url = reverse("my_garden_api:garden-plant-list")
        self.reminders_url = reverse("my_garden_api:garden-plant-reminders")

    def test_guest_rejected_with_401(self, mock_weather):
        self.assertEqual(self.client.get(self.list_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get(self.reminders_url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_returns_only_own_with_reminder_fields(self, mock_weather):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        item = response.data[0]
        self.assertEqual(item["id"], self.mine.id)
        self.assertEqual(item["plant_id"], str(self.plant_a.id))
        self.assertEqual(item["plant_name"], "Monstera")
        self.assertEqual(item["watering_interval_days"], 3)
        self.assertFalse(item["is_outdoor"])
        self.assertIn("watering_reminder", item)
        self.assertEqual(
            set(item["watering_reminder"].keys()),
            {"status", "days_until_due", "next_due_date", "reason"},
        )

    def test_create_accepts_plant_id_and_plant_alias(self, mock_weather):
        self.client.force_authenticate(user=self.user)
        resp = self.client.post(
            self.list_url,
            {
                "plant": str(self.plant_b.id),
                "nickname": "Calathea Ruang Tamu",
                "watering_interval_days": 4,
                "is_outdoor": True,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["plant_id"], str(self.plant_b.id))
        self.assertEqual(resp.data["watering_interval_days"], 4)
        self.assertTrue(resp.data["is_outdoor"])

        # Duplicate POST tetap aman tanpa 500
        dup = self.client.post(self.list_url, {"plant_id": str(self.plant_b.id)}, format="json")
        self.assertEqual(dup.status_code, status.HTTP_200_OK)

    def test_patch_delete_and_owner_isolation(self, mock_weather):
        self.client.force_authenticate(user=self.user)
        own_url = reverse("my_garden_api:garden-plant-detail", args=[self.mine.id])
        other_url = reverse("my_garden_api:garden-plant-detail", args=[self.theirs.id])

        patch_resp = self.client.patch(
            own_url,
            {"watering_interval_days": 5, "is_outdoor": True},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["watering_interval_days"], 5)
        self.assertTrue(patch_resp.data["is_outdoor"])

        self.assertEqual(self.client.get(other_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(other_url).status_code, status.HTTP_404_NOT_FOUND)

        del_resp = self.client.delete(own_url)
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(GardenPlant.objects.filter(pk=self.mine.id).exists())

    def test_reminders_endpoint(self, mock_weather):
        self.client.force_authenticate(user=self.user)
        CareActivity.objects.create(
            user=self.user,
            garden_plant=self.mine,
            activity_type=CareActivity.ActivityType.WATERING,
            activity_date=timezone.now() - timedelta(days=2),
        )
        response = self.client.get(self.reminders_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["weather"]["city"], "Depok")
        self.assertEqual(response.data["due_count"], 1)
        self.assertEqual(len(response.data["reminders"]), 1)
        self.assertEqual(response.data["reminders"][0]["watering_reminder"]["status"], "due_today")


class ZoneGroupingAndBulkWaterWebTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("kaysan")
        self.other = User.objects.create_user("deo")
        self.plant_a = make_plant("Monstera")
        self.plant_b = make_plant("Sansevieria")
        self.plant_c = make_plant("Bougainvillea")
        self.living = GardenPlant.objects.create(
            user=self.user,
            plant=self.plant_a,
            nickname="Monstera Sofa",
            zone=GardenPlant.Zone.LIVING_ROOM,
        )
        self.balcony_1 = GardenPlant.objects.create(
            user=self.user,
            plant=self.plant_b,
            nickname="Lidah Mertua Balkon",
            zone=GardenPlant.Zone.BALCONY,
        )
        self.balcony_2 = GardenPlant.objects.create(
            user=self.user,
            plant=self.plant_c,
            nickname="Bugenvil Balkon",
            zone=GardenPlant.Zone.BALCONY,
        )
        self.other_balcony = GardenPlant.objects.create(
            user=self.other,
            plant=self.plant_a,
            nickname="Balkon Deo",
            zone=GardenPlant.Zone.BALCONY,
        )
        self.client.force_login(self.user)

    @patch("my_garden.reminders.get_user_weather", return_value=None)
    def test_index_groups_and_filters_by_zone(self, mock_weather):
        all_resp = self.client.get(reverse("my_garden:index"))
        self.assertEqual(all_resp.status_code, 200)
        self.assertContains(all_resp, "Water All in Balcony")
        self.assertContains(all_resp, "Water All in Living Room")

        filtered = self.client.get(reverse("my_garden:index"), {"zone": "balcony"})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(len(filtered.context["garden_plants"]), 2)
        self.assertContains(filtered, "Lidah Mertua Balkon")
        self.assertNotContains(filtered, "Monstera Sofa")

    def test_bulk_water_zone_only_waters_own_plants_in_zone(self):
        response = self.client.post(
            reverse("my_garden:water_zone"),
            {"zone": "balcony", "active_zone": "balcony"},
        )
        self.assertRedirects(response, f"{reverse('my_garden:index')}?zone=balcony")

        watered = CareActivity.objects.filter(activity_type=CareActivity.ActivityType.WATERING)
        self.assertEqual(watered.count(), 2)
        self.assertEqual(
            set(watered.values_list("garden_plant_id", flat=True)),
            {self.balcony_1.id, self.balcony_2.id},
        )
        self.assertFalse(watered.filter(garden_plant=self.other_balcony).exists())
        self.assertFalse(watered.filter(garden_plant=self.living).exists())

    def test_bulk_water_zone_requires_post_and_login(self):
        self.assertEqual(self.client.get(reverse("my_garden:water_zone")).status_code, 405)
        self.client.logout()
        guest_resp = self.client.post(reverse("my_garden:water_zone"), {"zone": "balcony"})
        self.assertEqual(guest_resp.status_code, 302)


@patch("my_garden.reminders.get_user_weather", return_value=None)
class ZoneGroupingAndBulkWaterAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("kaysan")
        self.other = User.objects.create_user("deo")
        self.plant_a = make_plant("Monstera")
        self.plant_b = make_plant("Calathea")
        self.living = GardenPlant.objects.create(
            user=self.user,
            plant=self.plant_a,
            nickname="Monstera Tamu",
            zone=GardenPlant.Zone.LIVING_ROOM,
        )
        self.balcony = GardenPlant.objects.create(
            user=self.user,
            plant=self.plant_b,
            nickname="Calathea Balkon",
            zone=GardenPlant.Zone.BALCONY,
        )
        self.other_balcony = GardenPlant.objects.create(
            user=self.other,
            plant=self.plant_a,
            zone=GardenPlant.Zone.BALCONY,
        )
        self.list_url = reverse("my_garden_api:garden-plant-list")
        self.zones_url = reverse("my_garden_api:garden-plant-zones")
        self.water_zone_url = reverse("my_garden_api:garden-plant-water-zone")

    def test_auth_and_method_protection(self, mock_weather):
        self.assertEqual(self.client.get(self.zones_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            self.client.post(self.water_zone_url, {"zone": "balcony"}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.client.force_authenticate(user=self.user)
        self.assertEqual(self.client.get(self.water_zone_url).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_zone_filter_and_zones_summary(self, mock_weather):
        self.client.force_authenticate(user=self.user)
        filtered = self.client.get(self.list_url, {"zone": "balcony"})
        self.assertEqual(filtered.status_code, status.HTTP_200_OK)
        self.assertEqual(len(filtered.data), 1)
        self.assertEqual(filtered.data[0]["zone"], "balcony")
        self.assertEqual(filtered.data[0]["zone_display"], "Balcony")

        summary = self.client.get(self.zones_url)
        self.assertEqual(summary.status_code, status.HTTP_200_OK)
        self.assertEqual(summary.data["total_plants"], 2)
        counts = {z["value"]: z["count"] for z in summary.data["zones"]}
        self.assertEqual(counts["balcony"], 1)
        self.assertEqual(counts["living_room"], 1)
        self.assertEqual(counts["bedroom"], 0)

    def test_water_zone_api_and_skip_already_watered_today(self, mock_weather):
        self.client.force_authenticate(user=self.user)
        bad = self.client.post(self.water_zone_url, {"zone": "rooftop"}, format="json")
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

        resp1 = self.client.post(
            self.water_zone_url,
            {"zone": "balcony", "skip_already_watered_today": False},
            format="json",
        )
        self.assertEqual(resp1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp1.data["zone"], "balcony")
        self.assertEqual(resp1.data["watered_count"], 1)
        self.assertEqual(len(resp1.data["activities"]), 1)
        self.assertEqual(resp1.data["activities"][0]["garden_plant_id"], self.balcony.id)
        self.assertFalse(CareActivity.objects.filter(garden_plant=self.other_balcony).exists())

        # skip_already_watered_today=True tidak buat duplikat hari yang sama
        resp2 = self.client.post(
            self.water_zone_url,
            {"zone": "balcony", "skip_already_watered_today": True},
            format="json",
        )
        self.assertEqual(resp2.status_code, status.HTTP_200_OK)
        self.assertEqual(resp2.data["watered_count"], 0)
        self.assertEqual(resp2.data["activities"], [])
