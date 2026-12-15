import uuid

from django.conf import settings
from django.db import models


class Difficulty(models.TextChoices):
    BEGINNER = "beginner", "Débutant"
    INTERMEDIATE = "intermediate", "Intermédiaire"
    ADVANCED = "advanced", "Avancé"


class GenerationStatus(models.TextChoices):
    PENDING_REVIEW = "pending_review", "En attente de validation"
    READY = "ready", "Disponible"
    REJECTED = "rejected", "Refusé"
    INVALID = "invalid", "Réponse non structurée"
    UNAVAILABLE = "service_unavailable", "Service indisponible"
    ERROR = "error", "Erreur"


class Quiz(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quizzes",
    )
    subject = models.ForeignKey("documents.Subject", on_delete=models.PROTECT, related_name="quizzes")
    ai_request = models.ForeignKey(
        "chatbot.AIRequest",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="quizzes",
    )
    title = models.CharField(max_length=180, default="QCM")
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices)
    question_count = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=32, choices=GenerationStatus.choices, default=GenerationStatus.ERROR)
    safe_message = models.CharField(max_length=300, blank=True)
    visible_markdown = models.TextField(blank=True)
    is_mock = models.BooleanField(default=False)
    started_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


class QuizQuestion(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    position = models.PositiveSmallIntegerField()
    prompt = models.TextField()
    choices = models.JSONField()
    correct_index = models.PositiveSmallIntegerField()
    explanation = models.TextField(blank=True)
    points = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["quiz", "position"], name="unique_question_position")
        ]


class QuizAttempt(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quiz_attempts",
    )
    score = models.FloatField()
    max_score = models.FloatField()
    answers = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "-created_at"])]


class MockExam(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mock_exams",
    )
    subjects = models.ManyToManyField("documents.Subject", related_name="mock_exams")
    ai_request = models.ForeignKey(
        "chatbot.AIRequest",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="mock_exams",
    )
    title = models.CharField(max_length=180, default="Examen blanc")
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices)
    duration_minutes = models.PositiveSmallIntegerField()
    question_count = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=32, choices=GenerationStatus.choices, default=GenerationStatus.ERROR)
    safe_message = models.CharField(max_length=300, blank=True)
    visible_markdown = models.TextField(blank=True)
    is_mock = models.BooleanField(default=False)
    started_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.FloatField(null=True, blank=True)
    max_score = models.FloatField(null=True, blank=True)
    answers = models.JSONField(default=dict, blank=True)
    timed_out = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ExamQuestion(models.Model):
    exam = models.ForeignKey(MockExam, on_delete=models.CASCADE, related_name="questions")
    position = models.PositiveSmallIntegerField()
    prompt = models.TextField()
    choices = models.JSONField()
    correct_index = models.PositiveSmallIntegerField()
    explanation = models.TextField(blank=True)
    points = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["exam", "position"], name="unique_exam_question_position")
        ]


class RevisionSheet(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="revision_sheets",
    )
    subject = models.ForeignKey(
        "documents.Subject",
        on_delete=models.PROTECT,
        related_name="revision_sheets",
    )
    ai_request = models.ForeignKey(
        "chatbot.AIRequest",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="revision_sheets",
    )
    title = models.CharField(max_length=180)
    status = models.CharField(max_length=32, choices=GenerationStatus.choices, default=GenerationStatus.ERROR)
    content = models.TextField(blank=True)
    safe_message = models.CharField(max_length=300, blank=True)
    is_mock = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Exercise(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exercises",
    )
    subject = models.ForeignKey(
        "documents.Subject",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="exercises",
    )
    ai_request = models.ForeignKey(
        "chatbot.AIRequest",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="exercises",
    )
    level = models.CharField(max_length=20, choices=Difficulty.choices)
    statement = models.TextField()
    solution = models.TextField(blank=True)
    status = models.CharField(max_length=32, choices=GenerationStatus.choices, default=GenerationStatus.ERROR)
    safe_message = models.CharField(max_length=300, blank=True)
    is_mock = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class RevisionPlan(models.Model):
    class Priority(models.TextChoices):
        LOW = "low", "Basse"
        MEDIUM = "medium", "Normale"
        HIGH = "high", "Haute"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="revision_plans",
    )
    subject = models.ForeignKey(
        "documents.Subject",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="revision_plans",
    )
    ai_request = models.ForeignKey(
        "chatbot.AIRequest",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="revision_plans",
    )
    title = models.CharField(max_length=180)
    exam_date = models.DateField(null=True, blank=True)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    availability = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    suggestion = models.TextField(blank=True)
    status = models.CharField(max_length=32, default="saved")
    safe_message = models.CharField(max_length=300, blank=True)
    is_mock = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["exam_date", "-updated_at"]

    def __str__(self) -> str:
        return self.title
