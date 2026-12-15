import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    subject = models.ForeignKey(
        "documents.Subject",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="conversations",
    )
    session_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    title = models.CharField(max_length=140, default="Nouvelle conversation")
    awaiting_response = models.BooleanField(default=False)
    awaiting_since = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["owner", "-updated_at"])]

    def __str__(self) -> str:
        return self.title


class Message(models.Model):
    class Role(models.TextChoices):
        USER = "user", "Étudiant"
        ASSISTANT = "assistant", "EduBot"

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=20, choices=Role.choices)
    content = models.TextField(blank=True)
    status = models.CharField(max_length=32, default="answered")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["conversation", "created_at"])]

    def __str__(self) -> str:
        return f"{self.role} · {self.conversation_id}"


class AIRequest(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_requests",
    )
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="ai_requests",
    )
    user_message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name="question_requests",
    )
    assistant_message = models.ForeignKey(
        Message,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="answer_requests",
    )
    subject = models.ForeignKey(
        "documents.Subject",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="ai_requests",
    )
    request_id = models.CharField(max_length=64, blank=True)
    session_id = models.UUIDField()
    status = models.CharField(max_length=32, default="error")
    quality_score = models.FloatField(null=True, blank=True)
    quality_threshold = models.FloatField(null=True, blank=True)
    is_grounded = models.BooleanField(null=True, blank=True)
    rag_used = models.BooleanField(null=True, blank=True)
    sources_count = models.PositiveIntegerField(default=0)
    request_human_review = models.BooleanField(default=False)
    http_status = models.PositiveIntegerField(null=True, blank=True)
    review_reason = models.TextField(blank=True)
    recommendation = models.CharField(max_length=80, blank=True)
    safe_message = models.CharField(max_length=300, blank=True)
    is_mock = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["status", "-created_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["request_id", "session_id"],
                condition=~Q(request_id=""),
                name="unique_n8n_request_session",
            )
        ]

    def __str__(self) -> str:
        return self.request_id or str(self.id)

    @property
    def answer_visible(self) -> bool:
        return self.status in {"answered", "approved"}


class SourceReference(models.Model):
    ai_request = models.ForeignKey(
        AIRequest,
        on_delete=models.CASCADE,
        related_name="sources",
    )
    source = models.CharField(max_length=255)
    subject_label = models.CharField(max_length=255, blank=True)
    document_id = models.CharField(max_length=128, blank=True)
    is_simulated = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["ai_request", "document_id", "source"],
                name="unique_source_per_request",
            )
        ]

    def __str__(self) -> str:
        return self.source
