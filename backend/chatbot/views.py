from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from chatbot.forms import ConversationForm, RenameForm
from chatbot.models import Conversation
from chatbot.services import VISIBLE
from documents.models import Subject
from learning.display import activity_link, is_secret_payload, is_technical_prompt
from learning.services import sanitize_conversation
from services.markdown import render_markdown


@login_required
def home(request):
    conversation = Conversation.objects.filter(owner=request.user).first()
    if conversation:
        return redirect("chatbot:detail", conversation_id=conversation.id)
    return render(request, "chatbot/empty.html")


@login_required
@require_http_methods(["GET", "POST"])
def create(request):
    form = ConversationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        conversation = Conversation.objects.create(
            owner=request.user,
            subject=form.cleaned_data["subject"],
        )
        return redirect("chatbot:detail", conversation_id=conversation.id)
    return render(request, "chatbot/new.html", {"form": form})


@login_required
def detail(request, conversation_id):
    conversation = get_object_or_404(
        Conversation.objects.select_related("subject"),
        pk=conversation_id,
        owner=request.user,
    )
    sanitize_conversation(conversation)
    conversation.refresh_from_db()
    prepared = []
    messages = conversation.messages.prefetch_related("answer_requests__sources", "answer_requests__quizzes", "answer_requests__mock_exams")
    for message in messages:
        html = ""
        sources = []
        quality = None
        mock = False
        safe_message = ""
        ai_id = ""
        rag_used = None
        learning_url = ""
        learning_label = ""
        content = message.content
        if is_secret_payload(content) or (message.role == "user" and is_technical_prompt(content)):
            content = ""
        if message.role == "assistant":
            request_row = message.answer_requests.first()
            if request_row is not None:
                quality = request_row.quality_score
                mock = request_row.is_mock
                safe_message = request_row.safe_message
                if is_secret_payload(safe_message) or is_technical_prompt(safe_message):
                    safe_message = ""
                ai_id = request_row.id
                rag_used = request_row.rag_used
                sources = list(request_row.sources.all()) if message.status in VISIBLE and content else []
                link = activity_link(request_row)
                if link:
                    learning_url = link["url"]
                    learning_label = link["label"]
            if message.status in VISIBLE and content and not is_technical_prompt(content):
                html = render_markdown(content)
        prepared.append(
            {
                "message": message,
                "html": html,
                "sources": sources,
                "quality": quality,
                "mock": mock,
                "safe_message": safe_message,
                "ai_id": ai_id,
                "rag_used": rag_used,
                "learning_url": learning_url,
                "learning_label": learning_label,
                "public_content": content if message.role == "user" else "",
            }
        )
    return render(
        request,
        "chatbot/detail.html",
        {
            "conversation": conversation,
            "prepared": prepared,
            "subjects": Subject.objects.all(),
            "suggestions": [
                "Explique-moi la différence entre le biais et la variance.",
                "Comment fonctionne une machine à vecteurs de support ?",
                "Résume le principe de la régularisation en machine learning.",
                "Propose un plan de révision pour les probabilités.",
            ],
        },
    )


@login_required
def history(request):
    conversations = list(Conversation.objects.filter(owner=request.user))
    for conversation in conversations:
        if conversation.title.startswith(("QCM ·", "Examen ·", "Fiche ·", "Exercice", "Planning ·")):
            sanitize_conversation(conversation)
            conversation.refresh_from_db()
    return render(request, "chatbot/history.html", {"conversations": conversations})


@login_required
@require_POST
def rename(request, conversation_id):
    conversation = get_object_or_404(Conversation, pk=conversation_id, owner=request.user)
    form = RenameForm(request.POST)
    if form.is_valid():
        conversation.title = form.cleaned_data["title"]
        conversation.save(update_fields=["title", "updated_at"])
    return redirect("chatbot:detail", conversation_id=conversation.id)


@login_required
@require_POST
def delete(request, conversation_id):
    conversation = get_object_or_404(Conversation, pk=conversation_id, owner=request.user)
    if request.POST.get("confirm") != "yes":
        raise Http404
    conversation.delete()
    return redirect("chatbot:history")


@login_required
def export(request, conversation_id):
    conversation = get_object_or_404(Conversation, pk=conversation_id, owner=request.user)
    sanitize_conversation(conversation)
    conversation.refresh_from_db()
    lines = [f"# {conversation.title}", ""]
    for message in conversation.messages.all():
        if is_secret_payload(message.content) or is_technical_prompt(message.content):
            continue
        if message.role == "user" and message.content:
            lines.extend(["## Question", "", message.content, ""])
        elif message.status in VISIBLE and message.content:
            lines.extend(["## Réponse", "", message.content, ""])
    body = "\n".join(lines)
    response = HttpResponse(body, content_type="text/markdown; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="edubot-conversation.md"'
    return response
