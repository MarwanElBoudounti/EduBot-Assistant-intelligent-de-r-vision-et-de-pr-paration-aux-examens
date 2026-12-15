from urllib.parse import urlparse

from django.conf import settings as django_settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from analytics.views import dashboard as analytics_dashboard
from chatbot.models import AIRequest, Conversation
from core.access import is_admin, is_teacher
from core.forms import SiteSettingForm
from core.models import Notification, SiteSetting
from documents.models import Document
from services.n8n import check_connection


def home(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    return render(request, "core/home.html")


@login_required
def dashboard(request):
    return analytics_dashboard(request)


@login_required
def search(request):
    query = request.GET.get("q", "").strip()[:120]
    conversations = []
    documents = []
    if query:
        conversations = list(
            Conversation.objects.filter(owner=request.user, title__icontains=query)[:20]
        )
        documents_qs = Document.objects.filter(
            Q(title__icontains=query) | Q(original_filename__icontains=query)
        )
        if not is_admin(request.user) and not is_teacher(request.user):
            documents_qs = documents_qs.filter(status=Document.Status.INDEXED)
        documents = list(documents_qs.select_related("subject")[:20])
    return render(
        request,
        "core/search.html",
        {"query": query, "conversations": conversations, "documents": documents},
    )


@login_required
def settings_page(request):
    site = SiteSetting.load()
    form = None
    if is_admin(request.user):
        form = SiteSettingForm(request.POST or None, instance=site)
        if request.method == "POST" and form.is_valid():
            form.save()
            return redirect("core:settings")
    return render(
        request,
        "core/settings.html",
        {
            "form": form,
            "n8n_host": urlparse(django_settings.N8N_BASE_URL).netloc,
            "mock_mode": django_settings.EDUBOT_MOCK_MODE,
            "chat_key_configured": bool(django_settings.EDUBOT_CHAT_KEY),
            "ingest_key_configured": bool(django_settings.EDUBOT_INGEST_KEY),
        },
    )


@login_required
def monitoring(request):
    if not is_admin(request.user):
        raise PermissionDenied
    try:
        AIRequest.objects.exists()
        database = {"state": "available", "detail": "La base Django répond."}
    except DatabaseError:
        database = {"state": "unavailable", "detail": "La base Django ne répond pas."}
    last_request = AIRequest.objects.order_by("-created_at").first()
    last_error = AIRequest.objects.filter(status__in=["error", "service_unavailable"]).order_by("-created_at").first()
    return render(
        request,
        "core/monitoring.html",
        {
            "database": database,
            "services": check_connection(),
            "last_request": last_request,
            "last_error": last_error,
        },
    )


@login_required
@require_POST
def read_notification(request, notification_id):
    notification = get_object_or_404(Notification, pk=notification_id, user=request.user)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    target = notification.url if notification.url.startswith("/") else "/"
    return redirect(target)


@login_required
@require_POST
def read_all_notifications(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return redirect(request.POST.get("next") or "core:dashboard")


def error_403(request, exception):
    return render(request, "core/error.html", {"code": 403, "title": "Accès refusé"}, status=403)


def error_404(request, exception):
    return render(request, "core/error.html", {"code": 404, "title": "Page introuvable"}, status=404)


def error_500(request):
    return render(request, "core/error.html", {"code": 500, "title": "Erreur interne"}, status=500)
