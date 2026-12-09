from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .api_views import CareActivityViewSet, GrowthJournalAPIView

app_name = "care_log_api"

router = SimpleRouter()
router.register(r"", CareActivityViewSet, basename="care-activity")

urlpatterns = [
    path(
        "growth/<int:garden_plant_id>/",
        GrowthJournalAPIView.as_view(),
        name="growth-journal",
    ),
    path("", include(router.urls)),
]
