from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from care_log.serializers import CareActivitySerializer
from .models import GardenPlant
from .reminders import build_garden_reminders
from .serializers import BulkWaterZoneSerializer, GardenPlantSerializer
from .zones import get_zone_summary, water_zone_plants


class GardenPlantViewSet(viewsets.ModelViewSet):
    """DRF ViewSet untuk koleksi My Garden, zona ruangan, dan reminder siram."""

    serializer_class = GardenPlantSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = GardenPlant.objects.filter(
            user=self.request.user
        ).select_related("plant")
        if self.action == "list":
            zone = self.request.query_params.get("zone", "")
            if zone in GardenPlant.Zone.values:
                queryset = queryset.filter(zone=zone)
        return queryset

    def _build_reminder_context(self, plants):
        weather, reminder_map, _ = build_garden_reminders(
            self.request.user,
            plants,
        )
        return {"weather": weather, "reminder_map": reminder_map}

    def list(self, request, *args, **kwargs):
        plants = list(self.filter_queryset(self.get_queryset()))
        context = self.get_serializer_context()
        context.update(self._build_reminder_context(plants))
        serializer = self.get_serializer(plants, many=True, context=context)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        context = self.get_serializer_context()
        context.update(self._build_reminder_context([instance]))
        serializer = self.get_serializer(instance, context=context)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        plant = serializer.validated_data["plant"]
        defaults = {
            "nickname": serializer.validated_data.get("nickname", ""),
            "notes": serializer.validated_data.get("notes", ""),
            "watering_interval_days": serializer.validated_data.get(
                "watering_interval_days", 3
            ),
            "is_outdoor": serializer.validated_data.get("is_outdoor", False),
            "zone": serializer.validated_data.get("zone", GardenPlant.Zone.LIVING_ROOM),
        }
        garden_plant, created = GardenPlant.objects.get_or_create(
            user=request.user,
            plant=plant,
            defaults=defaults,
        )

        context = self.get_serializer_context()
        context.update(self._build_reminder_context([garden_plant]))
        output = self.get_serializer(garden_plant, context=context)
        return Response(
            output.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        context = self.get_serializer_context()
        context.update(self._build_reminder_context([instance]))
        output = self.get_serializer(instance, context=context)
        return Response(output.data)

    @action(detail=False, methods=["get"], url_path="reminders")
    def reminders(self, request):
        """Kembalikan ringkasan cuaca & daftar jadwal siram adaptif milik user."""
        plants = list(self.get_queryset())
        weather, reminder_map, due_plants = build_garden_reminders(
            request.user,
            plants,
        )

        items = []
        for item in plants:
            rem = reminder_map[item.id]
            items.append(
                {
                    "garden_plant_id": item.id,
                    "plant_id": str(item.plant_id),
                    "plant_name": item.plant.name,
                    "display_name": item.display_name,
                    "watering_interval_days": item.watering_interval_days,
                    "is_outdoor": item.is_outdoor,
                    "watering_reminder": {
                        "status": rem["status"],
                        "days_until_due": rem["days_until_due"],
                        "next_due_date": rem["next_due_date"],
                        "reason": rem["reason"],
                    },
                }
            )

        return Response(
            {
                "weather": weather,
                "due_count": len(due_plants),
                "reminders": items,
            }
        )

    @action(detail=False, methods=["get"], url_path="zones")
    def zones(self, request):
        """Kembalikan daftar pilihan zona beserta jumlah tanaman user per zona."""
        total_plants, zone_list = get_zone_summary(request.user)
        return Response(
            {
                "total_plants": total_plants,
                "zones": zone_list,
            }
        )

    @action(detail=False, methods=["post"], url_path="water-zone")
    def water_zone(self, request):
        """Catat penyiraman massal untuk semua tanaman user di zona terpilih."""
        serializer = BulkWaterZoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        zone = serializer.validated_data["zone"]
        skip_today = serializer.validated_data["skip_already_watered_today"]
        created = water_zone_plants(
            request.user,
            zone,
            skip_already_watered_today=skip_today,
        )

        activities_data = CareActivitySerializer(
            created,
            many=True,
            context={"request": request},
        ).data
        return Response(
            {
                "zone": zone,
                "zone_display": dict(GardenPlant.Zone.choices)[zone],
                "watered_count": len(created),
                "activities": activities_data,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
