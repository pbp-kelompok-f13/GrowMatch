from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .api_views import GardenPlantViewSet

app_name = "my_garden_api"

router = SimpleRouter()
router.register(r"", GardenPlantViewSet, basename="garden-plant")

urlpatterns = [
    path("", include(router.urls)),
]
