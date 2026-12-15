import httpx
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from chatbot.models import Conversation
from services.n8n import N8NClient, N8NError

User = get_user_model()


class FakeResponse:
    def __init__(self, status, payload=None, broken=False):
        self.status_code = status
        self.payload = payload or {}
        self.broken = broken

    def json(self):
        if self.broken:
            raise ValueError("invalid")
        return self.payload


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = 0
        self.headers = None

    def request(self, method, url, headers=None, timeout=None, **kwargs):
        self.calls += 1
        self.headers = headers
        self.method = method
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return self.response


@override_settings(EDUBOT_MOCK_MODE=False, EDUBOT_CHAT_KEY="server-only-key")
class N8NClientTests(TestCase):
    def _client(self, **kwargs):
        fake = FakeClient(**kwargs)
        return N8NClient(client=fake), fake

    def test_chat_sends_json_under_the_httpx_parameter(self):
        client, fake = self._client(
            response=FakeResponse(200, {"success": True, "status": "answered", "answer": "ok"})
        )
        client.chat(message="bonjour", session_id="session-1")
        self.assertEqual(fake.kwargs["json"]["message"], "bonjour")
        self.assertNotIn("json_body", fake.kwargs)

    def test_missing_key_does_not_call_the_network_or_simulate(self):
        with override_settings(EDUBOT_CHAT_KEY=""):
            client, fake = self._client()
            with self.assertRaises(N8NError) as caught:
                client.chat(message="Explique-moi le Machine Learning.", session_id="session-1")
        self.assertEqual(fake.calls, 0)
        self.assertNotIn("simulée", caught.exception.user_message)

    def test_strips_draft_and_hides_pending_answer(self):
        client, fake = self._client(
            response=FakeResponse(
                200,
                {
                    "success": True,
                    "status": "pending_review",
                    "answer": "brouillon visible",
                    "draft_answer": "SECRET",
                    "session_id": "abc",
                    "sources": [{"source": "Machine_Learning.pdf"}],
                },
            )
        )
        payload = client.chat(message="Question", session_id="abc")
        self.assertNotIn("draft_answer", payload)
        self.assertIsNone(payload["answer"])
        self.assertEqual(payload["sources"], [])
        self.assertEqual(fake.calls, 1)
        self.assertEqual(fake.headers["X-EDUBOT-KEY"], "server-only-key")

    def test_keeps_answered_text_without_draft(self):
        client, _fake = self._client(
            response=FakeResponse(
                200,
                {
                    "success": True,
                    "status": "answered",
                    "answer": "Réponse visible",
                    "draft_answer": "SECRET",
                    "sources": [{"source": "Python.pdf", "subject": "Python", "document_id": "abc"}],
                },
            )
        )
        payload = client.chat(message="Question", session_id="abc")
        self.assertEqual(payload["answer"], "Réponse visible")
        self.assertNotIn("draft_answer", payload)
        self.assertEqual(payload["sources"][0]["source"], "Python.pdf")

    def test_status_rejected_hides_answer(self):
        client, fake = self._client(
            response=FakeResponse(
                200,
                {"success": True, "status": "rejected", "answer": "SECRET", "session_id": "abc"},
            )
        )
        payload = client.status(request_id="12", session_id="abc")
        self.assertIsNone(payload["answer"])
        self.assertEqual(fake.method, "GET")

    def test_status_approved_returns_answer(self):
        client, _fake = self._client(
            response=FakeResponse(
                200,
                {
                    "success": True,
                    "status": "approved",
                    "answer": "Réponse pédagogique approuvée.",
                    "human_decision": "approved",
                    "sources": [{"source": "Deep_Learning.pdf", "subject": "Deep Learning", "document_id": "d1"}],
                },
            )
        )
        payload = client.status(request_id="788", session_id="abc")
        self.assertEqual(payload["answer"], "Réponse pédagogique approuvée.")
        self.assertEqual(payload["sources_count"], 1)

    def test_service_unavailable_is_not_retried(self):
        client, fake = self._client(response=FakeResponse(503, {"status": "service_unavailable"}))
        with self.assertRaises(N8NError) as raised:
            client.chat(message="Question", session_id="abc")
        self.assertEqual(raised.exception.status, "service_unavailable")
        self.assertEqual(fake.calls, 1)

    def test_timeout_is_not_retried(self):
        client, fake = self._client(error=httpx.TimeoutException("slow"))
        with self.assertRaises(N8NError):
            client.chat(message="Question", session_id="abc")
        self.assertEqual(fake.calls, 1)

    def test_invalid_json(self):
        client, _fake = self._client(response=FakeResponse(200, broken=True))
        with self.assertRaises(N8NError) as raised:
            client.chat(message="Question", session_id="abc")
        self.assertIn("illisible", raised.exception.user_message)

    def test_quota(self):
        client, _fake = self._client(response=FakeResponse(429, {"error": "quota"}))
        with self.assertRaises(N8NError) as raised:
            client.chat(message="Question", session_id="abc")
        self.assertEqual(raised.exception.http_status, 429)

    def test_missing_status_parameters(self):
        client, _fake = self._client(response=FakeResponse(400, {"success": False}))
        with self.assertRaises(N8NError) as raised:
            client.status(request_id="", session_id="")
        self.assertEqual(raised.exception.http_status, 400)


@override_settings(EDUBOT_MOCK_MODE=True)
class ConversationApiTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="Un-mot-de-passe-solide-42")
        self.other = User.objects.create_user("other", password="Un-mot-de-passe-solide-42")
        self.conversation = Conversation.objects.create(owner=self.owner, title="Cours")

    def test_other_student_cannot_read_or_write(self):
        self.client.force_login(self.other)
        page = self.client.get(reverse("chatbot:detail", args=[self.conversation.id]))
        self.assertEqual(page.status_code, 404)
        response = self.client.post(
            reverse("chatbot_api:send", args=[self.conversation.id]),
            {"message": "secret", "session_id": "injected"},
        )
        self.assertEqual(response.status_code, 404)

    def test_browser_session_id_is_ignored(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("chatbot_api:send", args=[self.conversation.id]),
            {"message": "Explique le machine learning.", "session_id": "browser-value"},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertNotIn("draft_answer", body)
        self.assertTrue(body["mock"])
        self.assertIn("simulée", body["answer_markdown"])
        self.assertNotIn("Gemini", body["answer_markdown"].replace("ne provient pas de Gemini", ""))
        request_row = self.conversation.ai_requests.get()
        self.assertEqual(str(request_row.session_id), str(self.conversation.session_id))
        self.assertNotEqual(str(request_row.session_id), "browser-value")

    def test_rejected_flow_never_shows_an_answer(self):
        self.client.force_login(self.owner)
        created = self.client.post(
            reverse("chatbot_api:send", args=[self.conversation.id]),
            {"message": "Question", "mock_scenario": "rejected"},
        )
        self.assertIsNone(created.json()["answer_markdown"])
        self.assertEqual(created.json()["status"], "pending_review")
        status = self.client.get(created.json()["poll_url"])
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json()["status"], "rejected")
        self.assertIsNone(status.json()["answer_markdown"])

    def test_approved_answer_appears_only_after_status(self):
        self.client.force_login(self.owner)
        created = self.client.post(
            reverse("chatbot_api:send", args=[self.conversation.id]),
            {"message": "Question", "mock_scenario": "approved"},
        )
        self.assertIsNone(created.json()["answer_markdown"])
        status = self.client.get(created.json()["poll_url"])
        self.assertEqual(status.json()["status"], "approved")
        self.assertIn("simulée", status.json()["answer_markdown"])

    def test_other_student_cannot_poll_request(self):
        self.client.force_login(self.owner)
        created = self.client.post(
            reverse("chatbot_api:send", args=[self.conversation.id]),
            {"message": "Question", "mock_scenario": "pending_review"},
        )
        self.client.force_login(self.other)
        denied = self.client.get(created.json()["poll_url"])
        self.assertEqual(denied.status_code, 404)

    def test_mock_failure_scenarios(self):
        self.client.force_login(self.owner)
        for scenario, status in (
            ("service_unavailable", "service_unavailable"),
            ("quota", "error"),
            ("timeout", "service_unavailable"),
            ("invalid_json", "error"),
        ):
            response = self.client.post(
                reverse("chatbot_api:send", args=[self.conversation.id]),
                {"message": f"Question {scenario}", "mock_scenario": scenario},
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], status)
            self.assertIsNone(response.json()["answer_markdown"])
