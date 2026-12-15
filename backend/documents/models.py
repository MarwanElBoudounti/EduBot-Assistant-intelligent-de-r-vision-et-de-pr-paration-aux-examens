from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Subject(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "matiere"
            slug = base
            index = 2
            while Subject.objects.exclude(pk=self.pk).filter(slug=slug).exists():
                slug = f"{base}-{index}"
                index += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class TeacherSubject(models.Model):
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teaching_subjects",
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="teachers")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["teacher", "subject"], name="unique_teacher_subject")
        ]

    def __str__(self) -> str:
        return f"{self.teacher} · {self.subject}"


class Document(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        INDEXING = "indexing", "Indexation"
        INDEXED = "indexed", "Indexé"
        FAILED = "failed", "Échec"

    class Storage(models.TextChoices):
        CORPUS = "corpus", "Corpus"
        UPLOAD = "upload", "Téléversement"

    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="documents")
    title = models.CharField(max_length=255)
    original_filename = models.CharField(max_length=255)
    storage_kind = models.CharField(max_length=20, choices=Storage.choices)
    storage_path = models.CharField(max_length=500)
    sha256 = models.CharField(max_length=64, unique=True)
    qdrant_document_id = models.CharField(max_length=128, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    size_bytes = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="uploaded_documents",
    )
    error_message = models.CharField(max_length=300, blank=True)
    index_note = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    indexed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["subject__name", "title"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["subject", "status"]),
        ]

    def __str__(self) -> str:
        return self.original_filename
