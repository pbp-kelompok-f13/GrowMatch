from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from my_garden.models import GardenPlant
from .forms import CareActivityForm
from .models import CareActivity


@login_required
def care_log_view(request):
    activities = CareActivity.objects.filter(
        user=request.user
    ).select_related(
        "garden_plant",
        "garden_plant__plant",
    )

    return render(
        request,
        "care_log/index.html",
        {
            "activities": activities,
        },
    )


@login_required
def add_activity(request):
    if request.method == "POST":
        form = CareActivityForm(
            request.POST,
            request.FILES,
            user=request.user,
        )

        if form.is_valid():
            activity = form.save(commit=False)
            activity.user = request.user
            activity.save()

            messages.success(
                request,
                "Catatan perawatan berhasil ditambahkan.",
            )

            return redirect("care_log:index")
    else:
        initial = {}
        garden_plant_id = request.GET.get("garden_plant")
        if garden_plant_id:
            if GardenPlant.objects.filter(pk=garden_plant_id, user=request.user).exists():
                initial["garden_plant"] = garden_plant_id
        form = CareActivityForm(user=request.user, initial=initial)

    return render(
        request,
        "care_log/form.html",
        {"form": form},
    )


@login_required
def edit_activity(request, activity_id):
    activity = get_object_or_404(
        CareActivity,
        pk=activity_id,
        user=request.user,
    )

    if request.method == "POST":
        form = CareActivityForm(
            request.POST,
            request.FILES,
            instance=activity,
            user=request.user,
        )

        if form.is_valid():
            updated_activity = form.save(commit=False)
            updated_activity.user = request.user
            updated_activity.save()

            messages.success(
                request,
                "Catatan perawatan berhasil diperbarui.",
            )

            return redirect("care_log:index")
    else:
        form = CareActivityForm(
            instance=activity,
            user=request.user,
        )

    return render(
        request,
        "care_log/form.html",
        {
            "form": form,
            "activity": activity,
        },
    )


@login_required
def delete_activity(request, activity_id):
    activity = get_object_or_404(
        CareActivity,
        pk=activity_id,
        user=request.user,
    )

    if request.method == "POST":
        activity.delete()

        messages.success(
            request,
            "Catatan perawatan berhasil dihapus.",
        )

    return redirect("care_log:index")


@login_required
def growth_journal_view(request, garden_plant_id):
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

    first_entry = entries[0] if entries else None
    latest_entry = entries[-1] if entries else None
    days_elapsed = None
    if first_entry and latest_entry and len(entries) >= 2:
        days_elapsed = max(0, (latest_entry.activity_date.date() - first_entry.activity_date.date()).days)

    return render(
        request,
        "care_log/growth_journal.html",
        {
            "garden_plant": garden_plant,
            "entries": entries,
            "first_entry": first_entry,
            "latest_entry": latest_entry,
            "has_comparison": len(entries) >= 2,
            "days_elapsed": days_elapsed,
        },
    )