from django.db.models import Avg
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from plant_catalog.models import Plant
from plant_catalog.serializers import PlantSerializer


class IsAdminOrReadOnly(permissions.BasePermission):
    """Guest boleh baca (list/detail); tambah/edit/hapus hanya admin (staff)."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        user = request.user
        return bool(user and user.is_authenticated and user.is_staff)


class PlantViewSet(viewsets.ModelViewSet):
    """DRF ViewSet untuk katalog tanaman."""

    serializer_class = PlantSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        plants = Plant.objects.annotate(avg_rating=Avg("reviews__rating")).order_by(
            "name"
        )

        # Filter hanya untuk list; sama dengan plant_catalog_ajax.
        if self.action == "list":
            params = self.request.query_params
            search = params.get("search", "").strip()
            sunlight = params.get("sunlight", "").strip()
            watering = params.get("watering", "").strip()
            difficulty = params.get("difficulty", "").strip()

            if search:
                plants = plants.filter(name__icontains=search)
            if sunlight:
                plants = plants.filter(sunlight__iexact=sunlight)
            if watering:
                plants = plants.filter(watering__iexact=watering)
            if difficulty:
                plants = plants.filter(difficulty__iexact=difficulty)

        return plants

    @action(
        detail=False,
        methods=["get"],
        url_path="options",
        permission_classes=[permissions.AllowAny],
    )
    def options(self, request):
        """Daftar pilihan filter (sunlight, watering, difficulty) dari data katalog."""

        def distinct_values(field):
            return list(
                Plant.objects.exclude(**{field: ""})
                .values_list(field, flat=True)
                .distinct()
                .order_by(field)
            )

        return Response(
            {
                "sunlight": distinct_values("sunlight"),
                "watering": distinct_values("watering"),
                "difficulty": distinct_values("difficulty"),
            }
        )