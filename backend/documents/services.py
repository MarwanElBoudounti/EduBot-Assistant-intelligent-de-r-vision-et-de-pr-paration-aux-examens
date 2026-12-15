"""PDF checks, storage and the n8n ingestion call."""

import hashlib
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

from documents.models import Document
from services.n8n import N8NClient, N8NError


def validate_pdf_upload(upload) -> None:
    filename = Path(upload.name or "").name
    if Path(filename).suffix.lower() != ".pdf":
        raise ValidationError("Seuls les fichiers PDF sont acceptés.")
    limit = settings.EDUBOT_MAX_UPLOAD_MB * 1024 * 1024
    if upload.size > limit:
        raise ValidationError(f"Le PDF dépasse {settings.EDUBOT_MAX_UPLOAD_MB} Mo.")
    header = upload.read(5)
    upload.seek(0)
    if header != b"%PDF-":
        raise ValidationError("Le fichier n'est pas un PDF valide.")


def digest_upload(upload) -> str:
    hasher = hashlib.sha256()
    for chunk in upload.chunks():
        hasher.update(chunk)
    upload.seek(0)
    return hasher.hexdigest()


def digest_path(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def store_upload(*, upload, subject, user) -> Document:
    validate_pdf_upload(upload)
    digest = digest_upload(upload)
    existing = Document.objects.filter(sha256=digest).first()
    if existing is not None:
        raise ValidationError("Ce PDF est déjà présent dans la bibliothèque.")
    relative = Path("documents") / f"{digest}.pdf"
    destination = settings.MEDIA_ROOT / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        for chunk in upload.chunks():
            handle.write(chunk)
    filename = Path(upload.name).name
    document = Document.objects.create(
        subject=subject,
        title=Path(filename).stem[:255],
        original_filename=filename[:255],
        storage_kind=Document.Storage.UPLOAD,
        storage_path=relative.as_posix(),
        sha256=digest,
        qdrant_document_id=digest,
        status=Document.Status.INDEXING,
        size_bytes=upload.size,
        uploaded_by=user,
    )
    if settings.EDUBOT_MOCK_MODE:
        document.status = Document.Status.PENDING
        document.index_note = (
            "Mode simulation : fichier conservé, indexation n8n non envoyée."
        )
        document.save(update_fields=["status", "index_note", "updated_at"])
        return document
    try:
        payload = N8NClient().ingest(
            file_path=destination,
            source=document.original_filename,
            subject=subject.name,
            document_id=digest,
        )
    except N8NError as exc:
        document.status = Document.Status.FAILED
        document.error_message = exc.user_message
        document.save(update_fields=["status", "error_message", "updated_at"])
        return document
    if payload.get("success") and payload.get("status") == "indexed":
        document.status = Document.Status.INDEXED
        document.indexed_at = timezone.now()
        document.index_note = "Indexé via le webhook n8n."
        document.save(update_fields=["status", "indexed_at", "index_note", "updated_at"])
    else:
        document.status = Document.Status.FAILED
        document.error_message = "L'indexation n'a pas confirmé le document."
        document.save(update_fields=["status", "error_message", "updated_at"])
    return document


def absolute_path(document: Document) -> Path:
    if document.storage_kind == Document.Storage.CORPUS:
        root = Path(settings.DATASETS_DIR).resolve()
    else:
        root = Path(settings.MEDIA_ROOT).resolve()
    path = (root / document.storage_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise FileNotFoundError(document.storage_path)
    return path


def can_read_document(user, document: Document) -> bool:
    from core.access import is_admin
    from documents.models import TeacherSubject

    if is_admin(user):
        return True
    if document.status == Document.Status.INDEXED:
        return True
    if document.uploaded_by_id == user.id:
        return True
    return TeacherSubject.objects.filter(teacher=user, subject_id=document.subject_id).exists()
