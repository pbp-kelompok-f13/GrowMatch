import os
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Avg
from django.db.models.signals import post_delete
from django.dispatch import receiver


def plant_image_upload_to(instance, filename):
    """Store uploads as ``plants/<plant id>-<random>.<ext>`` (unique per upload)."""
    extension = os.path.splitext(filename)[1].lower()
    return f"plants/{instance.pk}-{uuid.uuid4().hex[:8]}{extension}"


class Plant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    perenual_id = models.PositiveIntegerField(unique=True, null=True, blank=True)

    name = models.CharField(max_length=255)
    scientific_name = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)

    image = models.ImageField(upload_to=plant_image_upload_to, blank=True)
    image_url = models.CharField(max_length=1000, blank=True)
    image_attribution = models.TextField(blank=True)

    indoor = models.BooleanField(null=True, blank=True)
    sunlight = models.CharField(max_length=255, blank=True)
    watering = models.CharField(max_length=100, blank=True)
    watering_interval = models.CharField(max_length=100, blank=True)
    difficulty = models.CharField(max_length=100, blank=True)

    soil = models.JSONField(default=list, blank=True)
    propagation = models.JSONField(default=list, blank=True)
    pruning_month = models.JSONField(default=list, blank=True)
    growth_rate = models.CharField(max_length=100, blank=True)
    maintenance = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def average_rating(self):
        return self.reviews.aggregate(
            average=Avg("rating")
        )["average"] or 0

    def save(self, *args, **kwargs):
        previous_image = ""
        if not self._state.adding:
            previous_image = (
                Plant.objects.filter(pk=self.pk).values_list("image", flat=True).first()
                or ""
            )

        super().save(*args, **kwargs)

        self._sync_image_url()

        # A new file replaced the old one: remove the old file from storage.
        current_image = self.image.name if self.image else ""
        if previous_image and previous_image != current_image:
            self.image.storage.delete(previous_image)

    def _sync_image_url(self):
        """Keep ``image_url`` pointing at the uploaded file (see field comment)."""
        if self.image:
            url = self.image.url
        elif self.image_url.startswith(settings.MEDIA_URL):
            url = ""  # the upload was removed; do not keep a dead link
        else:
            return  # external URL (e.g. Perenual): leave it alone

        if url != self.image_url:
            self.image_url = url
            Plant.objects.filter(pk=self.pk).update(image_url=url)

    def __str__(self):
        return self.name


@receiver(post_delete, sender=Plant)
def delete_plant_image_file(sender, instance, **kwargs):
    """Remove the uploaded file when the plant is deleted."""
    if instance.image:
        instance.image.storage.delete(instance.image.name)
