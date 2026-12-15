from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from documents.models import Document, Subject

User = get_user_model()
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


@override_settings(EDUBOT_MOCK_MODE=True)
class DocumentTests(TestCase):
    def setUp(self):
        self.subject = Subject.objects.create(name="05_Machine_Learning")
        self.teacher = User.objects.create_user("teacher", password="Un-mot-de-passe-solide-42")
        self.teacher.profile.role = "teacher"
        self.teacher.profile.save()
        self.student = User.objects.create_user("student", password="Un-mot-de-passe-solide-42")

    def test_student_cannot_upload(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("documents:upload"))
        self.assertEqual(response.status_code, 403)

    def test_rejects_non_pdf_and_duplicate(self):
        self.client.force_login(self.teacher)
        bad = SimpleUploadedFile("notes.pdf", b"not a pdf", content_type="application/pdf")
        response = self.client.post(
            reverse("documents:upload"),
            {"subject": self.subject.id, "pdf": bad},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Document.objects.count(), 0)
        good = SimpleUploadedFile("cours.pdf", PDF, content_type="application/pdf")
        created = self.client.post(
            reverse("documents:upload"),
            {"subject": self.subject.id, "pdf": good},
        )
        self.assertEqual(created.status_code, 302)
        self.assertEqual(Document.objects.get().status, Document.Status.PENDING)
        again = SimpleUploadedFile("cours.pdf", PDF, content_type="application/pdf")
        duplicate = self.client.post(
            reverse("documents:upload"),
            {"subject": self.subject.id, "pdf": again},
        )
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(Document.objects.count(), 1)
