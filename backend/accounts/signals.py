from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import UserProfile
from core.access import ADMIN, STUDENT


@receiver(post_save, sender=get_user_model())
def ensure_profile(sender, instance, created, **kwargs):
    if not created:
        return
    role = ADMIN if instance.is_superuser else STUDENT
    UserProfile.objects.get_or_create(user=instance, defaults={"role": role})
    if instance.is_superuser and not instance.is_staff:
        sender.objects.filter(pk=instance.pk).update(is_staff=True)
