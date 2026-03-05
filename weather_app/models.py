import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """Extended user with organisation and use-case fields."""
    organization = models.CharField(max_length=120, blank=True)
    purpose = models.CharField(
        max_length=40,
        choices=[
            ("research", "Climate Research"),
            ("education", "Education"),
            ("forecasting", "Weather Forecasting"),
            ("agriculture", "Agriculture"),
            ("government", "Government / Policy"),
            ("personal", "Personal Use"),
            ("other", "Other"),
        ],
        default="personal",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "auth_user"


class UserAPIKey(models.Model):
    """Per-user API key storage for OpenWeatherMap, NOAA, etc."""
    PROVIDER_CHOICES = [
        ("openweathermap", "OpenWeatherMap"),
        ("noaa", "NOAA Climate Data Online"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="api_keys")
    provider = models.CharField(max_length=40, choices=PROVIDER_CHOICES)
    label = models.CharField(max_length=80, default="My API Key")
    key_value = models.CharField(max_length=256)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    usage_count = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("user", "provider", "label")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} — {self.get_provider_display()} ({self.label})"

    def mask(self):
        """Return masked key for display, e.g. a1b2••••e8f9"""
        k = self.key_value
        if len(k) <= 8:
            return "•" * len(k)
        return k[:4] + "•" * (len(k) - 8) + k[-4:]

    def record_use(self):
        self.last_used_at = timezone.now()
        self.usage_count += 1
        self.save(update_fields=["last_used_at", "usage_count"])
