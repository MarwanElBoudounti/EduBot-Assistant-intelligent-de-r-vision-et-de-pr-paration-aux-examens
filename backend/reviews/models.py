from django.db import models


class HumanReview(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending_review", "En attente"
        APPROVED = "approved", "Approuvée"
        REJECTED = "rejected", "Refusée"

    ai_request = models.OneToOneField(
        "chatbot.AIRequest",
        on_delete=models.CASCADE,
        related_name="human_review",
    )
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING)
    human_decision = models.CharField(max_length=32, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    last_polled_at = models.DateTimeField(null=True, blank=True)
    poll_note = models.CharField(max_length=300, blank=True)
    notified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status"])]

    def __str__(self) -> str:
        return f"{self.ai_request_id} · {self.status}"
