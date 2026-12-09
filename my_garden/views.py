from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from plant_catalog.models import Plant
from .forms import GardenPlantForm
from .models import GardenPlant
from .reminders import build_garden_reminders
from .zones import get_zone_summary, group_plants_by_zone, water_zone_plants


@login_required
def my_garden_view(request):
    total_plants, zone_summary = get_zone_summary(request.user)
    selected_zone = request.GET.get("zone", "")
    if selected_zone not in GardenPlant.Zone.values:
        selected_zone = ""

    queryset = GardenPlant.objects.filter(user=request.user).select_related("plant")
    if selected_zone:
        queryset = queryset.filter(zone=selected_zone)

    garden_plants = list(queryset)
    weather, reminder_map, due_plants = build_garden_reminders(
        request.user,
        garden_plants,
    )
    for item in garden_plants:
        item.watering_reminder = reminder_map[item.id]

    zone_groups = group_plants_by_zone(garden_plants)

    return render(
        request,
        "my_garden/index.html",
        {
            "garden_plants": garden_plants,
            "total_plants": total_plants,
            "zone_summary": zone_summary,
            "selected_zone": selected_zone,
            "zone_groups": zone_groups,
            "weather": weather,
            "due_plants": due_plants,
            "due_count": len(due_plants),
        },
    )


@login_required
def add_to_garden(request, plant_id):
    plant = get_object_or_404(Plant, pk=plant_id)

    if request.method != "POST":
        return redirect("plant_catalog:detail", plant_id=plant.pk)

    garden_plant, created = GardenPlant.objects.get_or_create(
        user=request.user,
        plant=plant,
    )

    if created:
        messages.success(
            request,
            f"{plant.name} berhasil ditambahkan ke My Garden.",
        )
    else:
        messages.info(
            request,
            f"{plant.name} sudah ada di My Garden.",
        )

    return redirect("my_garden:index")


@login_required
def edit_garden_plant(request, garden_plant_id):
    garden_plant = get_object_or_404(
        GardenPlant,
        pk=garden_plant_id,
        user=request.user,
    )

    if request.method == "POST":
        form = GardenPlantForm(
            request.POST,
            instance=garden_plant,
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Informasi tanaman berhasil diperbarui.",
            )
            return redirect("my_garden:index")
    else:
        form = GardenPlantForm(instance=garden_plant)

    return render(
        request,
        "my_garden/edit.html",
        {
            "form": form,
            "garden_plant": garden_plant,
        },
    )


@login_required
def remove_from_garden(request, garden_plant_id):
    garden_plant = get_object_or_404(
        GardenPlant,
        pk=garden_plant_id,
        user=request.user,
    )

    if request.method == "POST":
        plant_name = garden_plant.plant.name
        garden_plant.delete()

        messages.success(
            request,
            f"{plant_name} berhasil dihapus dari My Garden.",
        )

    return redirect("my_garden:index")


@login_required
@require_POST
def bulk_water_zone(request):
    zone = request.POST.get("zone", "")
    active_zone = request.POST.get("active_zone", "")
    zone_labels = dict(GardenPlant.Zone.choices)

    if zone not in zone_labels:
        messages.warning(request, "Zona ruangan tidak valid.")
        return redirect("my_garden:index")

    activities = water_zone_plants(request.user, zone)
    zone_label = zone_labels[zone]
    if activities:
        messages.success(
            request,
            f"{len(activities)} tanaman di zona {zone_label} berhasil dicatat sudah disiram.",
        )
    else:
        messages.info(
            request,
            f"Belum ada tanaman di zona {zone_label} untuk disiram.",
        )

    redirect_url = reverse("my_garden:index")
    if active_zone in zone_labels:
        redirect_url = f"{redirect_url}?zone={active_zone}"
    return redirect(redirect_url)