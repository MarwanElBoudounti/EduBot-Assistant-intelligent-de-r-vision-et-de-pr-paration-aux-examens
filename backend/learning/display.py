"""Public labels for generated learning activities."""

import re

from learning.schema import extract_json_object

DIFFICULTY_LABELS = {
    "beginner": "débutant",
    "intermediate": "intermédiaire",
    "advanced": "avancé",
}


def subject_label(name: str) -> str:
    cleaned = re.sub(r"^\d+_", "", name or "").replace("_", " ").strip()
    return cleaned or (name or "matière")


def difficulty_label(value: str) -> str:
    return DIFFICULTY_LABELS.get(value, value or "non précisé")


def _question_count(count: int) -> str:
    return f"{count} question" if count == 1 else f"{count} questions"


def quiz_label(quiz) -> str:
    subject = subject_label(quiz.subject.name) if quiz.subject_id else "matière"
    level = difficulty_label(quiz.difficulty)
    return f"QCM de {subject} — {_question_count(quiz.question_count)} — Niveau {level}"


def exam_label(exam) -> str:
    names = [subject_label(subject.name) for subject in exam.subjects.all()]
    subject = ", ".join(names) if names else "matière"
    level = difficulty_label(exam.difficulty)
    return f"Examen blanc de {subject} — {_question_count(exam.question_count)} — Niveau {level}"


def is_secret_payload(text: str) -> bool:
    payload = extract_json_object(text or "")
    if not payload:
        return False
    questions = payload.get("questions")
    if not isinstance(questions, list):
        return False
    return any(isinstance(item, dict) and "correct_index" in item for item in questions)


def sheet_label(sheet) -> str:
    subject = subject_label(sheet.subject.name) if sheet.subject_id else "matière"
    return f"Fiche de révision de {subject}"


def exercise_label(exercise) -> str:
    subject = subject_label(exercise.subject.name) if exercise.subject_id else "matière"
    return f"Exercice de {subject} — Niveau {difficulty_label(exercise.level)}"


def plan_label(plan) -> str:
    return f"Planning de révision — {plan.title}"


def is_technical_prompt(text: str) -> bool:
    content = text or ""
    return (
        content.startswith("Produis un QCM")
        or content.startswith("Produis un examen")
        or content.startswith("Résous l'exercice")
        or content.startswith("Rédige une fiche")
        or content.startswith("Propose un planning")
        or "correct_index" in content
    )


def activity_link(ai_request) -> dict | None:
    quiz = ai_request.quizzes.order_by("-created_at").first()
    if quiz is not None:
        return {
            "url": f"/learning/quizzes/{quiz.id}/",
            "label": "Ouvrir le QCM",
        }
    exam = ai_request.mock_exams.order_by("-created_at").first()
    if exam is not None:
        return {
            "url": f"/learning/exams/{exam.id}/",
            "label": "Ouvrir l'examen",
        }
    return None
