from django.shortcuts import get_object_or_404
from rest_framework import permissions, viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from my_garden.models import GardenPlant
from .models import CareActivity
from .serializers import CareActivitySerializer, GrowthJournalEntrySerializer


class CareActivityViewSet(viewsets.ModelViewSet):
    """DRF ViewSet untuk CRUD catatan perawatan + dukungan upload foto multipart."""

    serializer_class = CareActivitySerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        queryset = CareActivity.objects.filter(
            user=self.request.user
        ).select_related("garden_plant", "garden_plant__plant")

        garden_plant_id = (
            self.request.query_params.get("garden_plant")
            or self.request.query_params.get("garden_plant_id")
        )
        if garden_plant_id:
            queryset = queryset.filter(garden_plant_id=garden_plant_id)

        activity_type = self.request.query_params.get("activity_type")
        if activity_type in dict(CareActivity.ActivityType.choices):
            queryset = queryset.filter(activity_type=activity_type)

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GrowthJournalAPIView(APIView):
    """Endpoint Before-After Growth Journal kronologis untuk satu GardenPlant."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, garden_plant_id):
        garden_plant = get_object_or_404(
            GardenPlant.objects.select_related("plant"),
            pk=garden_plant_id,
            user=request.user,
        )
        entries = list(
            CareActivity.objects.filter(
                user=request.user,
                garden_plant=garden_plant,
            )
            .exclude(photo="")
            .exclude(photo__isnull=True)
            .order_by("activity_date", "created_at")
        )
        serialized = GrowthJournalEntrySerializer(
            entries,
            many=True,
            context={"request": request},
        ).data

        return Response(
            {
                "garden_plant_id": garden_plant.id,
                "plant_name": garden_plant.display_name,
                "first_photo": serialized[0] if serialized else None,
                "latest_photo": serialized[-1] if len(serialized) >= 2 else None,
                "entries": serialized,
            }
        )
