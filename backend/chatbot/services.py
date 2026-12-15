"""Create messages and persist only what the student is allowed to see."""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from chatbot.models import AIRequest, Conversation, Message, SourceReference
from core.models import Notification
from reviews.models import HumanReview
from services.n8n import N8NClient, N8NError

VISIBLE = {"answered", "approved"}
MOCK_SCENARIOS = {
    "answered",
    "pending_review",
    "approved",
    "rejected",
    "service_unavailable",
    "timeout",
    "invalid_json",
    "quota",
}


class ConversationBusy(Exception):
    pass


def send_message(*, user, conversation: Conversation, text: str, request_human_review: bool, mock_scenario: str | None):
    if conversation.owner_id != user.id:
        raise PermissionError("Conversation inaccessible.")
    cleaned = (text or "").strip()
    if not cleaned or len(cleaned) > 8000:
        raise ValueError("Le message doit contenir entre 1 et 8000 caractères.")

    scenario = (mock_scenario or "answered").strip().lower()
    if scenario not in MOCK_SCENARIOS:
        scenario = "answered"
    if not settings.EDUBOT_MOCK_MODE:
        scenario = None

    _acquire(conversation)
    user_message = Message.objects.create(
        conversation=conversation,
        role=Message.Role.USER,
        content=cleaned,
        status="answered",
    )
    assistant = Message.objects.create(
        conversation=conversation,
        role=Message.Role.ASSISTANT,
        content="",
        status="error",
    )
    if conversation.title in {"", "Nouvelle conversation"}:
        conversation.title = cleaned[:80]
    conversation.save(update_fields=["title", "updated_at"])

    ai = AIRequest.objects.create(
        user=user,
        conversation=conversation,
        user_message=user_message,
        assistant_message=assistant,
        subject=conversation.subject,
        session_id=conversation.session_id,
        request_human_review=request_human_review,
        status="error",
        is_mock=settings.EDUBOT_MOCK_MODE,
    )
    try:
        try:
            payload = N8NClient().chat(
                message=cleaned,
                session_id=str(conversation.session_id),
                request_human_review=request_human_review,
                mock_scenario=scenario,
            )
        except N8NError as exc:
            _apply_error(ai, assistant, exc)
            return ai
        _apply_success(ai, assistant, payload)
        return ai
    finally:
        Conversation.objects.filter(pk=conversation.pk).update(
            awaiting_response=False,
            awaiting_since=None,
        )


def _acquire(conversation: Conversation) -> None:
    stale_before = timezone.now() - timedelta(seconds=settings.N8N_TIMEOUT_SECONDS + 15)
    Conversation.objects.filter(
        pk=conversation.pk,
        awaiting_response=True,
        awaiting_since__lt=stale_before,
    ).update(awaiting_response=False, awaiting_since=None)
    locked = Conversation.objects.filter(pk=conversation.pk, awaiting_response=False).update(
        awaiting_response=True,
        awaiting_since=timezone.now(),
    )
    if not locked:
        raise ConversationBusy()


def _apply_error(ai: AIRequest, assistant: Message, exc: N8NError) -> None:
    ai.status = exc.status
    ai.safe_message = exc.user_message
    ai.http_status = exc.http_status
    ai.save(update_fields=["status", "safe_message", "http_status", "updated_at"])
    assistant.status = exc.status
    assistant.content = ""
    assistant.save(update_fields=["status", "content"])


def _apply_success(ai: AIRequest, assistant: Message, payload: dict) -> None:
    status = str(payload.get("status") or "error")
    answer = payload.get("answer") if status in VISIBLE else None
    if not isinstance(answer, str) or not answer.strip():
        answer = ""
    ai.request_id = str(payload.get("request_id") or "")[:64]
    ai.status = status
    ai.quality_score = _number(payload.get("quality_score"))
    ai.quality_threshold = _number(payload.get("quality_threshold"))
    grounded = payload.get("is_grounded")
    ai.is_grounded = grounded if isinstance(grounded, bool) else None
    rag_used = payload.get("rag_used")
    ai.rag_used = rag_used if isinstance(rag_used, bool) else None
    ai.is_mock = bool(payload.get("mock"))
    ai.safe_message = str(payload.get("message") or "")[:300]
    ai.review_reason = ""
    ai.save()
    assistant.status = status
    assistant.content = answer
    assistant.save(update_fields=["status", "content"])
    _replace_sources(ai, payload.get("sources") if status in VISIBLE else [])
    if status == "pending_review":
        HumanReview.objects.get_or_create(
            ai_request=ai,
            defaults={"status": HumanReview.Status.PENDING},
        )
        Notification.objects.create(
            user=ai.user,
            title="Validation demandée",
            body="Une réponse est en attente de validation humaine. Son contenu reste masqué.",
            url=f"/chat/{ai.conversation_id}/",
        )


def _replace_sources(ai: AIRequest, sources) -> None:
    ai.sources.all().delete()
    if not isinstance(sources, list):
        ai.sources_count = 0
        ai.save(update_fields=["sources_count", "updated_at"])
        return
    created = 0
    seen = set()
    for item in sources:
        if not isinstance(item, dict):
            continue
        source = str(item.get("source") or "").strip()[:255]
        document_id = str(item.get("document_id") or "").strip()[:128]
        if not source:
            continue
        key = (source, document_id)
        if key in seen:
            continue
        seen.add(key)
        SourceReference.objects.create(
            ai_request=ai,
            source=source,
            subject_label=str(item.get("subject") or "")[:255],
            document_id=document_id,
            is_simulated=bool(item.get("simulated")),
        )
        created += 1
    ai.sources_count = created
    ai.save(update_fields=["sources_count", "updated_at"])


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


def present(ai: AIRequest, viewer) -> dict:
    from core.access import is_admin, is_teacher
    from services.markdown import render_markdown

    from learning.display import activity_link, is_secret_payload, is_technical_prompt

    message = ai.assistant_message
    content = message.content if message and ai.answer_visible else ""
    if is_secret_payload(content) or is_technical_prompt(content):
        content = ""
    show = bool(content)
    link = activity_link(ai)
    privileged = is_admin(viewer) or is_teacher(viewer)
    return {
        "id": str(ai.id),
        "conversation_id": str(ai.conversation_id),
        "request_id": ai.request_id,
        "status": ai.status,
        "answer_html": render_markdown(content) if show else None,
        "answer_markdown": content if show else None,
        "quality_score": ai.quality_score,
        "quality_threshold": ai.quality_threshold,
        "is_grounded": ai.is_grounded,
        "rag_used": ai.rag_used,
        "sources": [
            {
                "source": source.source,
                "subject": source.subject_label,
                "document_id": source.document_id,
                "simulated": source.is_simulated,
            }
            for source in ai.sources.all()
        ] if show else [],
        "safe_message": "" if is_technical_prompt(ai.safe_message) else ai.safe_message,
        "learning_url": link["url"] if link else "",
        "learning_label": link["label"] if link else "",
        "mock": ai.is_mock,
        "review_reason": ai.review_reason if privileged and viewer.id != ai.user_id else "",
        "poll_url": f"/api/reviews/{ai.id}/status/",
    }
