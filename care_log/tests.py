import io
import shutil
import tempfile
from datetime import datetime, timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from care_log.models import CareActivity
from my_garden.models import GardenPlant
from plant_catalog.models import Plant


def make_image_file(name="leaf.png", fmt="PNG", content_type="image/png", size=(32, 32)):
    buffer = io.BytesIO()
    Image.new("RGB", size, color=(56, 91, 60)).save(buffer, format=fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)


def make_oversized_png(name="huge.png"):
    # File PNG valid + padding > 5 MB
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), color=(56, 91, 60)).save(buffer, format="PNG")
    data = buffer.getvalue() + (b"\x00" * (5 * 1024 * 1024 + 1024))
    return SimpleUploadedFile(name, data, content_type="image/png")


class CareLogPhotoWebTest(TestCase):
    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()

        self.user = User.objects.create_user("kaysan")
        self.other = User.objects.create_user("deo")
        self.plant = Plant.objects.create(name="Monstera", scientific_name="Monstera deliciosa")
        self.mine = GardenPlant.objects.create(user=self.user, plant=self.plant, nickname="Monstera Meja")
        self.theirs = GardenPlant.objects.create(user=self.other, plant=self.plant, nickname="Punya Deo")
        self.client.force_login(self.user)

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_add_activity_with_valid_photo_and_growth_journal(self):
        first_dt = timezone.now() - timedelta(days=10)
        second_dt = timezone.now() - timedelta(days=1)

        resp1 = self.client.post(
            reverse("care_log:add"),
            {
                "garden_plant": self.mine.id,
                "activity_type": CareActivity.ActivityType.WATERING,
                "activity_date": first_dt.strftime("%Y-%m-%dT%H:%M"),
                "notes": "Daun baru muncul",
                "photo": make_image_file("day1.jpg", fmt="JPEG", content_type="image/jpeg"),
            },
        )
        self.assertRedirects(resp1, reverse("care_log:index"))

        resp2 = self.client.post(
            reverse("care_log:add"),
            {
                "garden_plant": self.mine.id,
                "activity_type": CareActivity.ActivityType.FERTILIZING,
                "activity_date": second_dt.strftime("%Y-%m-%dT%H:%M"),
                "notes": "Tumbuh tinggi",
                "photo": make_image_file("day10.webp", fmt="WEBP", content_type="image/webp"),
            },
        )
        self.assertRedirects(resp2, reverse("care_log:index"))
        self.assertEqual(CareActivity.objects.filter(user=self.user).count(), 2)

        index_resp = self.client.get(reverse("care_log:index"))
        self.assertContains(index_resp, "Growth Journal")
        self.assertContains(index_resp, "activity-photo-thumb")

        journal_resp = self.client.get(reverse("care_log:growth_journal", args=[self.mine.id]))
        self.assertEqual(journal_resp.status_code, 200)
        self.assertContains(journal_resp, "Before vs Latest")
        self.assertContains(journal_resp, "Daun baru muncul")
        self.assertContains(journal_resp, "Tumbuh tinggi")
        self.assertEqual(len(journal_resp.context["entries"]), 2)
        self.assertEqual(journal_resp.context["first_entry"].notes, "Daun baru muncul")
        self.assertEqual(journal_resp.context["latest_entry"].notes, "Tumbuh tinggi")

    def test_rejects_non_image_and_unsupported_extension_and_oversized(self):
        base_data = {
            "garden_plant": self.mine.id,
            "activity_type": CareActivity.ActivityType.WATERING,
            "activity_date": "2026-12-09T09:00",
            "notes": "Test",
        }
        bad_txt = SimpleUploadedFile("note.txt", b"hello world", content_type="text/plain")
        resp_txt = self.client.post(reverse("care_log:add"), {**base_data, "photo": bad_txt})
        self.assertEqual(resp_txt.status_code, 200)
        self.assertFormError(resp_txt.context["form"], "photo", resp_txt.context["form"].errors["photo"])

        bad_gif = make_image_file("anim.gif", fmt="GIF", content_type="image/gif")
        resp_gif = self.client.post(reverse("care_log:add"), {**base_data, "photo": bad_gif})
        self.assertEqual(resp_gif.status_code, 200)
        self.assertIn("photo", resp_gif.context["form"].errors)

        resp_big = self.client.post(
            reverse("care_log:add"),
            {**base_data, "photo": make_oversized_png()},
        )
        self.assertEqual(resp_big.status_code, 200)
        self.assertIn("photo", resp_big.context["form"].errors)
        self.assertFalse(CareActivity.objects.exists())

    def test_growth_journal_blocks_other_users_plant(self):
        response = self.client.get(reverse("care_log:growth_journal", args=[self.theirs.id]))
        self.assertEqual(response.status_code, 404)


class CareLogAPITest(APITestCase):
    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()

        self.user = User.objects.create_user("kaysan")
        self.other = User.objects.create_user("deo")
        self.plant = Plant.objects.create(name="Pothos")
        self.mine = GardenPlant.objects.create(user=self.user, plant=self.plant, nickname="Pothos Meja")
        self.theirs = GardenPlant.objects.create(user=self.other, plant=self.plant, nickname="Pothos Deo")
        self.list_url = reverse("care_log_api:care-activity-list")
        self.growth_url = reverse("care_log_api:growth-journal", args=[self.mine.id])

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_guest_rejected_with_401(self):
        self.assertEqual(self.client.get(self.list_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get(self.growth_url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_json_create_without_photo_backward_compatible(self):
        self.client.force_authenticate(user=self.user)
        resp = self.client.post(
            self.list_url,
            {
                "garden_plant": self.mine.id,
                "activity_type": "watering",
                "activity_date": "2026-12-09T08:00:00Z",
                "notes": "Siram pagi",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["garden_plant_id"], self.mine.id)
        self.assertEqual(resp.data["garden_plant_name"], "Pothos Meja")
        self.assertEqual(resp.data["activity_type"], "watering")
        self.assertEqual(resp.data["activity_type_display"], "Penyiraman")
        self.assertIsNone(resp.data["photo_url"])

    def test_multipart_photo_upload_validation_and_growth_api(self):
        self.client.force_authenticate(user=self.user)

        # Reject > 5 MB
        big_resp = self.client.post(
            self.list_url,
            {
                "garden_plant": self.mine.id,
                "activity_type": "watering",
                "activity_date": "2026-12-01T08:00:00Z",
                "photo": make_oversized_png(),
            },
            format="multipart",
        )
        self.assertEqual(big_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("photo", big_resp.data)

        # Reject non-image
        bad_resp = self.client.post(
            self.list_url,
            {
                "garden_plant": self.mine.id,
                "activity_type": "watering",
                "activity_date": "2026-12-01T08:00:00Z",
                "photo": SimpleUploadedFile("bad.pdf", b"%PDF-1.4", content_type="application/pdf"),
            },
            format="multipart",
        )
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Upload 2 valid photos on different dates
        r1 = self.client.post(
            self.list_url,
            {
                "garden_plant": self.mine.id,
                "activity_type": "watering",
                "activity_date": "2026-12-01T08:00:00Z",
                "notes": "Hari pertama",
                "photo": make_image_file("first.png"),
            },
            format="multipart",
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertTrue(r1.data["photo_url"].startswith("http://testserver/media/care_logs/"))

        # Saat baru 1 foto, latest_photo harus None agar tidak duplikat dengan first_photo
        single_growth = self.client.get(self.growth_url)
        self.assertEqual(single_growth.status_code, status.HTTP_200_OK)
        self.assertEqual(len(single_growth.data["entries"]), 1)
        self.assertIsNotNone(single_growth.data["first_photo"])
        self.assertEqual(single_growth.data["first_photo"]["notes"], "Hari pertama")
        self.assertIsNone(single_growth.data["latest_photo"])

        r2 = self.client.post(
            self.list_url,
            {
                "garden_plant": self.mine.id,
                "activity_type": "pruning",
                "activity_date": "2026-12-08T08:00:00Z",
                "notes": "Seminggu kemudian",
                "photo": make_image_file("latest.jpg", fmt="JPEG", content_type="image/jpeg"),
            },
            format="multipart",
        )
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)

        # Growth journal API returns chronological entries + first & latest berbeda
        growth = self.client.get(self.growth_url)
        self.assertEqual(growth.status_code, status.HTTP_200_OK)
        self.assertEqual(growth.data["garden_plant_id"], self.mine.id)
        self.assertEqual(growth.data["plant_name"], "Pothos Meja")
        self.assertEqual(len(growth.data["entries"]), 2)
        self.assertEqual(growth.data["first_photo"]["notes"], "Hari pertama")
        self.assertEqual(growth.data["latest_photo"]["notes"], "Seminggu kemudian")
        self.assertNotEqual(growth.data["first_photo"]["id"], growth.data["latest_photo"]["id"])

    def test_owner_isolation_on_api_and_growth_journal(self):
        self.client.force_authenticate(user=self.user)
        # Cannot create activity for another user's plant
        resp = self.client.post(
            self.list_url,
            {
                "garden_plant": self.theirs.id,
                "activity_type": "watering",
                "activity_date": "2026-12-09T08:00:00Z",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

        other_growth = reverse("care_log_api:growth-journal", args=[self.theirs.id])
        self.assertEqual(self.client.get(other_growth).status_code, status.HTTP_404_NOT_FOUND)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_uploaded_media_served_when_debug_is_false(self):
        self.client.force_authenticate(user=self.user)
        upload = self.client.post(
            self.list_url,
            {
                "garden_plant": self.mine.id,
                "activity_type": "watering",
                "activity_date": "2026-12-09T08:00:00Z",
                "photo": make_image_file("prod_check.png"),
            },
            format="multipart",
        )
        self.assertEqual(upload.status_code, status.HTTP_201_CREATED)
        photo_url = upload.data["photo_url"]
        self.assertIsNotNone(photo_url)

        media_path = photo_url.replace("http://testserver", "")
        media_response = self.client.get(media_path)
        try:
            self.assertEqual(media_response.status_code, status.HTTP_200_OK)
            content = b"".join(media_response.streaming_content)
            self.assertGreater(len(content), 0)
        finally:
            media_response.close()
