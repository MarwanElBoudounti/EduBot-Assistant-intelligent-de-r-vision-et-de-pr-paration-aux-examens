from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AuthTests(TestCase):
    def test_registration_creates_student(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "amina",
                "email": "amina@example.com",
                "first_name": "Amina",
                "last_name": "Test",
                "password1": "Un-mot-de-passe-solide-42",
                "password2": "Un-mot-de-passe-solide-42",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="amina")
        self.assertEqual(user.profile.role, "student")
        self.assertFalse(user.is_staff)

    def test_student_cannot_open_user_admin_page(self):
        user = User.objects.create_user("student", password="Un-mot-de-passe-solide-42")
        self.client.force_login(user)
        response = self.client.get(reverse("accounts:users"))
        self.assertEqual(response.status_code, 403)

    def test_login_rejects_external_redirect(self):
        User.objects.create_user("student", password="Un-mot-de-passe-solide-42")
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "student", "password": "Un-mot-de-passe-solide-42", "next": "https://evil.example/steal"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("evil.example", response["Location"])
