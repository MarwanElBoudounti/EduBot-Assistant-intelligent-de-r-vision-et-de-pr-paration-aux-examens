"""Aggregates computed from Django. Missing data stays empty."""

from datetime import timedelta

from django.db.models import Avg, Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from chatbot.models import AIRequest, Conversation, Message
from core.access import is_admin
from documents.models import Document, Subject, TeacherSubject
from learning.models import MockExam, QuizAttempt
from reviews.services import requests_for


def student_dashboard(user) -> dict:
    attempts = QuizAttempt.objects.filter(user=user)
    exams = MockExam.objects.filter(owner=user, score__isnull=False)
    questions = Message.objects.filter(conversation__owner=user, role=Message.Role.USER)
    subjects = set(
        Conversation.objects.filter(owner=user, subject__isnull=False).values_list("subject__name", flat=True)
    )
    subjects.update(
        user.quizzes.values_list("subject__name", flat=True)
    )
    pending = user.ai_requests.filter(status="pending_review").count()
    scores = list(attempts.values_list("score", "max_score")) + list(exams.values_list("score", "max_score"))
    average = None
    if scores:
        total = sum(score for score, _max in scores)
        maximum = sum(maximum for _score, maximum in scores)
        average = round(100 * total / maximum, 1) if maximum else None
    return {
        "conversations": user.conversations.count(),
        "questions": questions.count(),
        "quizzes": user.quizzes.count(),
        "average": average,
        "subjects": sorted(subjects),
        "pending": pending,
        "exams": user.mock_exams.count(),
        "sheets": user.revision_sheets.count(),
        "plans": user.revision_plans.count(),
        "recent_attempts": attempts.select_related("quiz")[:5],
        "recent_exams": exams[:5],
        "series": _daily(questions),
    }


def teacher_dashboard(user) -> dict:
    queryset = requests_for(user)
    return {
        "assigned_subjects": list(
            Subject.objects.filter(teachers__teacher=user).values_list("name", flat=True)
        ),
        "total": queryset.count(),
        "pending": queryset.filter(status="pending_review").count(),
        "approved": queryset.filter(status="approved").count(),
        "rejected": queryset.filter(status="rejected").count(),
        "answered": queryset.filter(status="answered").count(),
        "documents": Document.objects.filter(subject_id__in=teacher_subject_ids(user)).count(),
        "recent": queryset.select_related("user", "subject")[:8],
        "series": _status_series(queryset),
    }


def admin_dashboard() -> dict:
    requests = AIRequest.objects.all()
    decided = requests.filter(status__in=["approved", "rejected"])
    decided_count = decided.count()
    approved = requests.filter(status="approved").count()
    rejected = requests.filter(status="rejected").count()
    answered = requests.filter(status="answered").count()
    errors = requests.filter(status__in=["service_unavailable", "error"]).count()
    total = requests.count()
    quality = requests.filter(quality_score__isnull=False).aggregate(avg=Avg("quality_score"))["avg"]
    return {
        "users": _user_count(),
        "documents": Document.objects.count(),
        "subjects": Subject.objects.count(),
        "requests": total,
        "approval_rate": _rate(approved, decided_count),
        "rejection_rate": _rate(rejected, decided_count),
        "automatic_rate": _rate(answered, total),
        "human_rate": _rate(decided_count, total),
        "error_rate": _rate(errors, total),
        "quality_average": round(quality, 1) if quality is not None else None,
        "series": _daily(requests),
        "by_status": list(requests.values("status").annotate(total=Count("id")).order_by("status")),
    }


def _user_count() -> int:
    from django.contrib.auth import get_user_model

    return get_user_model().objects.count()


def _rate(part: int, whole: int):
    if whole <= 0:
        return None
    return round(100 * part / whole, 1)


def _daily(queryset):
    start = timezone.now().date() - timedelta(days=13)
    rows = (
        queryset.filter(created_at__date__gte=start)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Count("id"))
    )
    found = {row["day"]: row["total"] for row in rows}
    labels = []
    values = []
    for offset in range(14):
        day = start + timedelta(days=offset)
        labels.append(day.strftime("%d/%m"))
        values.append(found.get(day, 0))
    if sum(values) == 0:
        return {"labels": [], "values": []}
    return {"labels": labels, "values": values}


def _status_series(queryset):
    rows = queryset.values("status").annotate(total=Count("id")).order_by("status")
    if not rows:
        return {"labels": [], "values": []}
    return {
        "labels": [row["status"] for row in rows],
        "values": [row["total"] for row in rows],
    }


def teacher_subject_ids(user):
    if is_admin(user):
        return Subject.objects.values_list("id", flat=True)
    return TeacherSubject.objects.filter(teacher=user).values_list("subject_id", flat=True)
