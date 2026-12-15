from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from documents.models import Subject
from learning.models import Quiz, QuizAttempt, QuizQuestion
from learning.schema import parse_exam, parse_quiz

User = get_user_model()


class SchemaTests(TestCase):
    def test_markdown_is_not_turned_into_a_quiz(self):
        self.assertIsNone(parse_quiz("Voici un cours en Markdown, sans JSON.", 2))

    def test_exam_requires_points(self):
        payload = (
            '{"title":"Examen","questions":[{"prompt":"Q","choices":["a","b","c","d"],'
            '"correct_index":1,"explanation":"parce que"}]}'
        )
        self.assertIsNone(parse_exam(payload, 1))
        self.assertIsNotNone(parse_quiz(payload, 1))

    def test_rejects_wrong_shape(self):
        three_choices = (
            '{"title":"QCM","questions":[{"prompt":"Q","choices":["a","b","c"],'
            '"correct_index":0,"explanation":"secret"}]}'
        )
        bad_index = (
            '{"title":"QCM","questions":[{"prompt":"Q","choices":["a","b","c","d"],'
            '"correct_index":4,"explanation":"secret"}]}'
        )
        self.assertIsNone(parse_quiz(three_choices, 1))
        self.assertIsNone(parse_quiz(bad_index, 1))
        self.assertIsNone(parse_quiz(three_choices, 2))


@override_settings(EDUBOT_MOCK_MODE=True)
class QuizGenerationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("student", password="Un-mot-de-passe-solide-42")
        self.subject = Subject.objects.create(name="05_Machine_Learning")
        self.client.force_login(self.user)

    def test_valid_simulated_quiz_is_stored(self):
        response = self.client.post(
            reverse("learning:quiz_create"),
            {
                "subject": self.subject.id,
                "difficulty": "beginner",
                "question_count": 2,
                "mock_scenario": "answered",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(QuizQuestion.objects.count(), 2)

    def test_invalid_response_creates_no_question(self):
        response = self.client.post(
            reverse("learning:quiz_create"),
            {
                "subject": self.subject.id,
                "difficulty": "beginner",
                "question_count": 2,
                "mock_scenario": "invalid_json",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(QuizQuestion.objects.count(), 0)


class RevisionPlanTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("plan-owner", password="Un-mot-de-passe-solide-42")
        self.other = User.objects.create_user("plan-other", password="Un-mot-de-passe-solide-42")
        self.client.force_login(self.owner)

    def test_plan_is_saved_and_hidden_from_another_student(self):
        created = self.client.post(
            reverse("learning:plan_create"),
            {
                "title": "Révision probabilités",
                "priority": "high",
                "availability": "Soirs de semaine",
                "notes": "Examen vendredi",
                "exam_date": "2026-12-20",
            },
        )
        self.assertEqual(created.status_code, 302)
        self.client.force_login(self.other)
        denied = self.client.get(created.url)
        self.assertEqual(denied.status_code, 404)


@override_settings(EDUBOT_MOCK_MODE=True)
class InteractiveQuizTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("quiz-student", password="Un-mot-de-passe-solide-42")
        self.other = User.objects.create_user("quiz-other", password="Un-mot-de-passe-solide-42")
        self.subject = Subject.objects.create(name="01_Python")
        self.client.force_login(self.user)

    def _create(self, scenario, difficulty="intermediate"):
        response = self.client.post(
            reverse("learning:quiz_create"),
            {
                "subject": self.subject.id,
                "difficulty": difficulty,
                "question_count": 2,
                "mock_scenario": scenario,
            },
        )
        self.assertEqual(response.status_code, 302)
        return Quiz.objects.get(owner=self.user)

    def test_direct_answer_is_an_interactive_quiz_without_secrets(self):
        quiz = self._create("answered")
        page = self.client.get(reverse("learning:quiz_detail", args=[quiz.id]))
        self.assertContains(page, "Commencer le QCM")
        self.assertContains(page, "Disponible")
        self.assertContains(page, "QCM de Python — 2 questions — Niveau intermédiaire")
        self.assertNotContains(page, "correct_index")
        self.assertNotContains(page, "Correction simulée")
        self.assertNotContains(page, "Produis un QCM")
        self.assertNotContains(page, "Proposition simulée A")

        started = self.client.post(reverse("learning:quiz_start", args=[quiz.id]))
        self.assertEqual(started.status_code, 302)
        playing = self.client.get(reverse("learning:quiz_detail", args=[quiz.id]))
        self.assertContains(playing, "Proposition simulée A")
        self.assertContains(playing, "Proposition simulée D")
        self.assertNotContains(playing, "Correction simulée")
        self.assertNotContains(playing, "correct_index")

        submitted = self.client.post(
            reverse("learning:quiz_submit", args=[quiz.id]),
            {"1": "0", "2": "1"},
        )
        self.assertEqual(submitted.status_code, 302)
        result = self.client.get(reverse("learning:quiz_detail", args=[quiz.id]))
        self.assertContains(result, "Correction simulée")
        self.assertContains(result, "1,0 / 2,0")
        again = self.client.get(reverse("learning:quiz_detail", args=[quiz.id]))
        self.assertEqual(QuizAttempt.objects.filter(quiz=quiz).count(), 1)
        self.assertContains(again, "1,0 / 2,0")

        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("learning:quiz_detail", args=[quiz.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse("learning:quiz_start", args=[quiz.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse("learning:quiz_submit", args=[quiz.id]), {"1": "0"}).status_code, 404)

    def test_pending_quiz_hides_questions_until_approval_and_does_not_duplicate(self):
        quiz = self._create("approved")
        waiting = self.client.get(reverse("learning:quiz_detail", args=[quiz.id]))
        self.assertContains(waiting, "en attente de validation")
        self.assertNotContains(waiting, "Commencer le QCM")
        self.assertNotContains(waiting, "Proposition simulée")
        self.assertNotContains(waiting, "correct_index")
        self.assertNotContains(waiting, "Produis un QCM")
        self.assertEqual(self.client.post(reverse("learning:quiz_start", args=[quiz.id])).status_code, 404)

        status_url = reverse("reviews_api:status", args=[quiz.ai_request_id])
        first = self.client.get(status_url)
        second = self.client.get(status_url)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertNotContains(first, "correct_index")
        self.assertNotContains(first, "Correction simulée")
        self.assertNotContains(second, "correct_index")
        self.assertEqual(Quiz.objects.filter(ai_request=quiz.ai_request).count(), 1)
        self.assertEqual(quiz.questions.count(), 2)
        identifiers = list(quiz.questions.order_by("position").values_list("id", flat=True))
        self.client.get(status_url)
        self.assertEqual(list(quiz.questions.order_by("position").values_list("id", flat=True)), identifiers)

        approved = self.client.get(reverse("learning:quiz_detail", args=[quiz.id]))
        self.assertContains(approved, "Commencer le QCM")
        self.assertContains(approved, "Approuvé")
        conversation = self.client.get(reverse("chatbot:detail", args=[quiz.ai_request.conversation_id]))
        self.assertContains(conversation, "QCM de Python — 2 questions — Niveau intermédiaire")
        self.assertNotContains(conversation, "Produis un QCM")
        self.assertNotContains(conversation, "correct_index")
        exported = self.client.get(reverse("chatbot:export", args=[quiz.ai_request.conversation_id]))
        self.assertNotContains(exported, "correct_index")
        self.assertNotContains(exported, "Correction simulée")
        self.assertContains(exported, "QCM de Python — 2 questions — Niveau intermédiaire")

    def test_rejected_quiz_never_shows_the_prompt_or_a_start_button(self):
        quiz = self._create("rejected")
        self.client.get(reverse("reviews_api:status", args=[quiz.ai_request_id]))
        page = self.client.get(reverse("learning:quiz_detail", args=[quiz.id]))
        self.assertContains(page, "n'a pas été validé")
        self.assertContains(page, "Générer un nouveau QCM")
        self.assertContains(page, "Refusé")
        self.assertNotContains(page, "Commencer le QCM")
        self.assertNotContains(page, "Produis un QCM")
        self.assertNotContains(page, "correct_index")
        self.assertEqual(quiz.questions.count(), 0)
        history = self.client.get(reverse("chatbot:history"))
        self.assertContains(history, "QCM de Python — 2 questions — Niveau intermédiaire")
        self.assertNotContains(history, "Produis un QCM")

    def test_invalid_json_creates_no_question_and_hides_the_payload(self):
        quiz = self._create("answered")
        ai = quiz.ai_request
        ai.status = "answered"
        ai.save(update_fields=["status"])
        payload = (
            '{"title":"Secret","questions":[{"prompt":"Cachee","choices":["a","b","c"],'
            '"correct_index":0,"explanation":"EXPLICATION_SECRETE"}]}'
        )
        ai.assistant_message.content = payload
        ai.assistant_message.status = "answered"
        ai.assistant_message.save(update_fields=["content", "status"])
        quiz.questions.all().delete()
        quiz.status = "error"
        quiz.started_at = None
        quiz.save(update_fields=["status", "started_at"])
        page = self.client.get(reverse("learning:quiz_detail", args=[quiz.id]))
        self.assertContains(page, "ne respecte pas le schéma")
        self.assertNotContains(page, "EXPLICATION_SECRETE")
        self.assertNotContains(page, "correct_index")
        self.assertNotContains(page, "Commencer le QCM")
        self.assertEqual(quiz.questions.count(), 0)

    def test_exam_chat_hides_json_and_rejection_blocks_the_start(self):
        created = self.client.post(
            reverse("learning:exam_create"),
            {
                "subjects": [self.subject.id],
                "difficulty": "intermediate",
                "duration_minutes": 20,
                "question_count": 1,
                "mock_scenario": "answered",
            },
        )
        self.assertEqual(created.status_code, 302)
        page = self.client.get(created.url)
        self.assertContains(page, "Commencer")
        self.assertNotContains(page, "correct_index")
        self.assertNotContains(page, "Correction simulée")
        from learning.models import MockExam

        exam = MockExam.objects.get(owner=self.user)
        conversation = self.client.get(reverse("chatbot:detail", args=[exam.ai_request.conversation_id]))
        self.assertContains(conversation, "Examen blanc de Python — 1 question — Niveau intermédiaire")
        self.assertNotContains(conversation, "Produis un examen")
        self.assertNotContains(conversation, "correct_index")

    def test_sheet_and_exercise_prompts_are_replaced_by_public_labels(self):
        sheet = self.client.post(
            reverse("learning:sheet_create"),
            {"subject": self.subject.id, "mock_scenario": "answered"},
        )
        self.assertEqual(sheet.status_code, 302)
        from learning.models import RevisionSheet

        stored = RevisionSheet.objects.get(owner=self.user)
        self.assertIn("Fiche simulée", stored.content)
        conversation = self.client.get(reverse("chatbot:detail", args=[stored.ai_request.conversation_id]))
        self.assertContains(conversation, "Fiche de révision de Python")
        self.assertNotContains(conversation, "Rédige une fiche")

        exercise = self.client.post(
            reverse("learning:exercise_create"),
            {
                "subject": self.subject.id,
                "level": "beginner",
                "statement": "Calculer 2 + 2.",
                "mock_scenario": "answered",
            },
        )
        self.assertEqual(exercise.status_code, 302)
        page = self.client.get(exercise.url)
        self.assertContains(page, "Calculer 2 + 2.")
        self.assertContains(page, "Résultat final")
        from learning.models import Exercise

        item = Exercise.objects.get(owner=self.user)
        chat = self.client.get(reverse("chatbot:detail", args=[item.ai_request.conversation_id]))
        self.assertContains(chat, "Calculer 2 + 2.")
        self.assertNotContains(chat, "Résous l'exercice")
