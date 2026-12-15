"""Poll n8n for a human decision that already belongs to the signed-in user."""

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from chatbot.models import AIRequest, SourceReference
from core.access import is_admin
from core.models import Notification
from documents.models import TeacherSubject
from reviews.models import HumanReview
from services.n8n import N8NClient, N8NError

VISIBLE = {"answered", "approved"}


def can_view_request(user, ai_request: AIRequest) -> bool:
    if ai_request.user_id == user.id or is_admin(user):
        return True
    if not ai_request.subject_id:
        return False
    return TeacherSubject.objects.filter(
        teacher=user,
        subject_id=ai_request.subject_id,
    ).exists()


def requests_for(user):
    if is_admin(user):
        return AIRequest.objects.all()
    taught = TeacherSubject.objects.filter(teacher=user).values_list("subject_id", flat=True)
    return AIRequest.objects.filter(subject_id__in=taught)


def refresh_request(ai_request: AIRequest) -> AIRequest:
    if ai_request.status not in {"pending_review"}:
        return ai_request
    if not ai_request.request_id:
        return ai_request
    review, _created = HumanReview.objects.get_or_create(
        ai_request=ai_request,
        defaults={"status": HumanReview.Status.PENDING},
    )
    review.last_polled_at = timezone.now()
    try:
        payload = N8NClient().status(
            request_id=ai_request.request_id,
            session_id=str(ai_request.session_id),
        )
    except N8NError as exc:
        review.poll_note = exc.user_message
        review.save(update_fields=["last_polled_at", "poll_note", "updated_at"])
        return ai_request

    status = str(payload.get("status") or ai_request.status)
    if status == "pending_review":
        review.poll_note = "En attente de validation humaine."
        review.save(update_fields=["last_polled_at", "poll_note", "updated_at"])
        return ai_request

    if status in {"approved", "rejected", "answered"}:
        ai_request.status = status
        ai_request.quality_score = _number(payload.get("quality_score")) or ai_request.quality_score
        decision = payload.get("human_decision")
        if isinstance(decision, str):
            review.human_decision = decision[:32]
        reviewed_at = payload.get("reviewed_at")
        if isinstance(reviewed_at, str):
            review.reviewed_at = parse_datetime(reviewed_at)
        assistant = ai_request.assistant_message
        if assistant is not None:
            if status in VISIBLE and isinstance(payload.get("answer"), str) and payload["answer"].strip():
                assistant.content = payload["answer"]
                assistant.status = status
            else:
                assistant.content = ""
                assistant.status = status
            assistant.save(update_fields=["content", "status"])
        if status in VISIBLE:
            _replace_sources(ai_request, payload.get("sources"))
        else:
            ai_request.sources.all().delete()
            ai_request.sources_count = 0
        ai_request.safe_message = str(payload.get("message") or "")[:300]
        ai_request.save()
        review.status = (
            HumanReview.Status.APPROVED if status in VISIBLE else HumanReview.Status.REJECTED
        )
        from learning.display import activity_link
        from learning.services import materialize_request

        materialize_request(ai_request)
        link = activity_link(ai_request)
        if not review.notified:
            approved = status in VISIBLE
            Notification.objects.create(
                user=ai_request.user,
                title="Réponse validée" if approved else "Réponse non validée",
                body=(
                    "Une réponse pédagogique approuvée est disponible."
                    if approved
                    else "La réponse n'a pas été validée. Vous pouvez reformuler la question."
                ),
                url=link["url"] if link else f"/chat/{ai_request.conversation_id}/",
            )
            review.notified = True
        review.poll_note = ""
        review.save()
    return ai_request


def _replace_sources(ai_request: AIRequest, sources) -> None:
    ai_request.sources.all().delete()
    count = 0
    if isinstance(sources, list):
        seen = set()
        for item in sources:
            if not isinstance(item, dict):
                continue
            source = str(item.get("source") or "").strip()[:255]
            document_id = str(item.get("document_id") or "")[:128]
            if not source or (source, document_id) in seen:
                continue
            seen.add((source, document_id))
            SourceReference.objects.create(
                ai_request=ai_request,
                source=source,
                subject_label=str(item.get("subject") or "")[:255],
                document_id=document_id,
                is_simulated=bool(item.get("simulated")),
            )
            count += 1
    ai_request.sources_count = count
    ai_request.save(update_fields=["sources_count", "updated_at"])


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number < 0 or number > 100:
        return None
    return number
