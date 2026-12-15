"""Register local PDFs already indexed in Qdrant. Does not call n8n."""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from documents.models import Document, Subject
from documents.services import digest_path


class Command(BaseCommand):
    help = "Synchronise les métadonnées du corpus PDF local sans réindexation."

    def handle(self, *args, **options):
        root = Path(settings.DATASETS_DIR)
        if not root.is_dir():
            self.stderr.write("Dossier datasets introuvable.")
            return
        created = 0
        updated = 0
        for folder in sorted(path for path in root.iterdir() if path.is_dir()):
            subject, _ = Subject.objects.get_or_create(name=folder.name)
            for pdf in sorted(folder.glob("*.pdf")):
                digest = digest_path(pdf)
                relative = pdf.relative_to(root).as_posix()
                _, was_created = Document.objects.update_or_create(
                    sha256=digest,
                    defaults={
                        "subject": subject,
                        "title": pdf.stem[:255],
                        "original_filename": pdf.name[:255],
                        "storage_kind": Document.Storage.CORPUS,
                        "storage_path": relative,
                        "qdrant_document_id": digest,
                        "status": Document.Status.INDEXED,
                        "size_bytes": pdf.stat().st_size,
                        "index_note": "Corpus local déjà indexé. Aucune réindexation envoyée.",
                        "indexed_at": timezone.now(),
                        "error_message": "",
                    },
                )
                created += int(was_created)
                updated += int(not was_created)
        self.stdout.write(f"Corpus synchronisé. créés={created} mis_à_jour={updated}")
