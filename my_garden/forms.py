from django import forms
from .models import GardenPlant


class GardenPlantForm(forms.ModelForm):
    class Meta:
        model = GardenPlant
        fields = [
            "nickname",
            "notes",
            "zone",
            "watering_interval_days",
            "is_outdoor",
        ]
        labels = {
            "nickname": "Nama Panggilan",
            "notes": "Catatan",
            "zone": "Ruangan / Zona",
            "watering_interval_days": "Interval Penyiraman (hari)",
            "is_outdoor": "Tanaman Outdoor",
        }
        widgets = {
            "nickname": forms.TextInput(
                attrs={
                    "placeholder": "Contoh: Mawar di teras",
                }
            ),
            "notes": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Catatan tentang tanaman ini...",
                }
            ),
            "watering_interval_days": forms.NumberInput(
                attrs={
                    "min": 1,
                    "max": 60,
                }
            ),
        }