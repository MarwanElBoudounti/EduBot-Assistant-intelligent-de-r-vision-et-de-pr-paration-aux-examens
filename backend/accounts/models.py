from django.conf import settings
from django.db import models

from core.access import ADMIN, ROLE_CHOICES, STUDENT


class UserProfile(models.Model):
    class Theme(models.TextChoices):
        SYSTEM = "system", "Système"
        LIGHT = "light", "Clair"
        DARK = "dark", "Sombre"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=STUDENT)
    preferred_language = models.CharField(max_length=5, default="fr")
    theme = models.CharField(max_length=10, choices=Theme.choices, default=Theme.SYSTEM)
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["role"])]

    def __str__(self) -> str:
        return f"{self.user.username} ({self.get_role_display()})"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        user = self.user
        should_staff = self.role == ADMIN or user.is_superuser
        if user.is_staff != should_staff:
            type(user).objects.filter(pk=user.pk).update(is_staff=should_staff)
