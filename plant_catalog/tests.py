from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from main.models import PlantReview
from .models import Plant


class PlantModelTest(TestCase):
    def setUp(self):
        self.plant = Plant.objects.create(
            name="Monstera",
            scientific_name="Monstera deliciosa",
            sunlight="bright indirect",
            watering="Average",
            difficulty="Easy",
            indoor=True,
        )

    def test_plant_created(self):
        self.assertEqual(self.plant.name, "Monstera")
        self.assertEqual(
            self.plant.scientific_name,
            "Monstera deliciosa",
        )
        self.assertTrue(self.plant.indoor)

    def test_plant_string_representation(self):
        self.assertEqual(str(self.plant), "Monstera")


class PlantCatalogViewTest(TestCase):
    def setUp(self):
        self.plant = Plant.objects.create(
            name="Monstera",
            sunlight="bright indirect",
            watering="Average",
            difficulty="Easy",
        )

    def test_catalog_page_loads(self):
        response = self.client.get(
            reverse("plant_catalog:catalog")
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "plant_catalog/catalog.html",
        )

    def test_catalog_displays_plant(self):
        response = self.client.get(
            reverse("plant_catalog:catalog")
        )

        self.assertContains(response, "Monstera")

    def test_search_filters_plants_by_name(self):
        Plant.objects.create(
            name="Rose",
            sunlight="full sun",
            watering="Frequent",
            difficulty="Medium",
        )

        response = self.client.get(
            reverse("plant_catalog:catalog"),
            {"search": "Monstera"},
        )

        self.assertContains(response, "Monstera")
        self.assertNotContains(response, "Rose")

    def test_filter_by_watering(self):
        Plant.objects.create(
            name="Rose",
            sunlight="full sun",
            watering="Frequent",
            difficulty="Medium",
        )

        response = self.client.get(
            reverse("plant_catalog:catalog"),
            {"watering": "Average"},
        )

        self.assertContains(response, "Monstera")
        self.assertNotContains(response, "Rose")

    def test_filter_by_difficulty(self):
        Plant.objects.create(
            name="Rose",
            sunlight="full sun",
            watering="Frequent",
            difficulty="Medium",
        )

        response = self.client.get(
            reverse("plant_catalog:catalog"),
            {"difficulty": "Easy"},
        )

        self.assertContains(response, "Monstera")
        self.assertNotContains(response, "Rose")

    def test_ajax_catalog_returns_partial(self):
        response = self.client.get(
            reverse("plant_catalog:catalog_ajax"),
            {"search": "Monstera"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "plant_catalog/partials/plant_results.html",
        )
        self.assertContains(response, "Monstera")


class PlantCRUDTest(TestCase):
    def setUp(self):
        self.plant = Plant.objects.create(
            name="Monstera",
            sunlight="bright indirect",
            watering="Average",
            difficulty="Easy",
            indoor=True,
        )

        self.staff = User.objects.create_user(
            username="staff",
            password="testpass123",
            is_staff=True,
        )

        self.user = User.objects.create_user(
            username="user",
            password="testpass123",
        )

    def test_detail_page_loads(self):
        response = self.client.get(
            reverse(
                "plant_catalog:detail",
                args=[self.plant.id],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Monstera")

    def test_staff_can_access_add_page(self):
        self.client.login(
            username="staff",
            password="testpass123",
        )

        response = self.client.get(
            reverse("plant_catalog:add")
        )

        self.assertEqual(response.status_code, 200)

    def test_normal_user_cannot_access_add_page(self):
        self.client.login(
            username="user",
            password="testpass123",
        )

        response = self.client.get(
            reverse("plant_catalog:add")
        )

        self.assertEqual(response.status_code, 302)

    def test_staff_can_access_edit_page(self):
        self.client.login(
            username="staff",
            password="testpass123",
        )

        response = self.client.get(
            reverse(
                "plant_catalog:edit",
                args=[self.plant.id],
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_normal_user_cannot_access_edit_page(self):
        self.client.login(
            username="user",
            password="testpass123",
        )

        response = self.client.get(
            reverse(
                "plant_catalog:edit",
                args=[self.plant.id],
            )
        )

        self.assertEqual(response.status_code, 302)

    def test_staff_can_delete_plant(self):
        self.client.login(
            username="staff",
            password="testpass123",
        )

        response = self.client.post(
            reverse(
                "plant_catalog:delete",
                args=[self.plant.id],
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Plant.objects.filter(id=self.plant.id).exists()
        )

    def test_normal_user_cannot_delete_plant(self):
        self.client.login(
            username="user",
            password="testpass123",
        )

        self.client.post(
            reverse(
                "plant_catalog:delete",
                args=[self.plant.id],
            )
        )

        self.assertTrue(
            Plant.objects.filter(id=self.plant.id).exists()
        )

    def test_staff_can_add_plant(self):
        self.client.login(
            username="staff",
            password="testpass123",
        )

        response = self.client.post(
            reverse("plant_catalog:add"),
            {
                "name": "Snake Plant",
                "scientific_name": "Dracaena trifasciata",
                "sunlight": "bright indirect",
                "watering": "Minimum",
                "difficulty": "Easy",
                "indoor": "True",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Plant.objects.filter(name="Snake Plant").exists()
        )

    def test_staff_can_edit_plant(self):
        self.client.login(
            username="staff",
            password="testpass123",
        )

        response = self.client.post(
            reverse(
                "plant_catalog:edit",
                args=[self.plant.id],
            ),
            {
                "name": "Updated Monstera",
                "sunlight": "full sun",
                "watering": "Frequent",
                "difficulty": "Medium",
                "indoor": "True",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.plant.refresh_from_db()

        self.assertEqual(
            self.plant.name,
            "Updated Monstera",
        )
        self.assertEqual(
            self.plant.watering,
            "Frequent",
        )


class PlantAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="biasa", password="pass12345")
        self.admin = User.objects.create_user(
            username="admin", password="pass12345", is_staff=True
        )
        self.monstera = Plant.objects.create(
            name="Monstera",
            sunlight="Full sun",
            watering="Average",
            difficulty="Easy",
        )
        self.cactus = Plant.objects.create(
            name="Cactus",
            sunlight="Part shade",
            watering="Minimum",
            difficulty="Hard",
        )
        self.list_url = reverse("plant_catalog:api-list")
        self.detail_url = reverse(
            "plant_catalog:api-detail", kwargs={"pk": self.monstera.pk}
        )
        self.payload = {"name": "Fern", "sunlight": "Shade", "watering": "Frequent"}

    def test_guest_can_list_and_see_detail(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Monstera")

    def test_average_rating(self):
        self.assertEqual(self.client.get(self.detail_url).data["average_rating"], 0)
        other = User.objects.create_user(username="lain", password="pass12345")
        PlantReview.objects.create(plant=self.monstera, user=self.user, rating=5)
        PlantReview.objects.create(plant=self.monstera, user=other, rating=3)
        self.assertEqual(self.client.get(self.detail_url).data["average_rating"], 4.0)
        listing = {p["name"]: p for p in self.client.get(self.list_url).data}
        self.assertEqual(listing["Monstera"]["average_rating"], 4.0)
        self.assertEqual(listing["Cactus"]["average_rating"], 0)

    def test_guest_cannot_write(self):
        self.assertIn(
            self.client.post(self.list_url, self.payload).status_code, (401, 403)
        )

    def test_regular_user_cannot_write(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.post(self.list_url, self.payload).status_code, 403)
        self.assertEqual(
            self.client.patch(self.detail_url, {"name": "X"}).status_code, 403
        )
        self.assertEqual(self.client.delete(self.detail_url).status_code, 403)
        self.assertEqual(Plant.objects.count(), 2)

    def test_admin_crud(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(self.list_url, self.payload, format="json")
        self.assertEqual(response.status_code, 201)
        new_url = reverse("plant_catalog:api-detail", kwargs={"pk": response.data["id"]})
        response = self.client.patch(new_url, {"name": "Boston Fern"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Plant.objects.get(pk=response.data["id"]).name, "Boston Fern")
        self.assertEqual(self.client.delete(new_url).status_code, 204)
        self.assertFalse(Plant.objects.filter(name="Boston Fern").exists())

    def test_filters(self):
        def names(**params):
            return [p["name"] for p in self.client.get(self.list_url, params).data]

        self.assertEqual(names(search="mons"), ["Monstera"])
        self.assertEqual(names(sunlight="full sun"), ["Monstera"])
        self.assertEqual(names(watering="minimum"), ["Cactus"])
        self.assertEqual(names(difficulty="hard"), ["Cactus"])
        self.assertEqual(names(sunlight="Full sun", difficulty="Hard"), [])

    def test_options_endpoint_is_public(self):
        response = self.client.get(reverse("plant_catalog:api-options"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["sunlight"], ["Full sun", "Part shade"])
        self.assertEqual(response.data["watering"], ["Average", "Minimum"])
        self.assertEqual(response.data["difficulty"], ["Easy", "Hard"])