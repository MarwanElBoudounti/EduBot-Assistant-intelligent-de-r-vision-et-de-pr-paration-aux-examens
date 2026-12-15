from django import template

register = template.Library()

STATUS_LABELS = {
    "answered": "Disponible",
    "approved": "Approuvé",
    "pending_review": "En attente de validation",
    "rejected": "Refusé",
    "ready": "Disponible",
    "invalid": "Réponse non structurée",
    "service_unavailable": "Service indisponible",
    "error": "Erreur",
    "saved": "Enregistré",
}


@register.filter
def status_label(value):
    return STATUS_LABELS.get(str(value or ""), value)


@register.filter
def activity_status(activity):
    status = getattr(activity, "status", "")
    ai_request = getattr(activity, "ai_request", None)
    if status == "ready" and ai_request is not None and getattr(ai_request, "status", "") == "approved":
        return "Approuvé"
    return STATUS_LABELS.get(str(status), status)


@register.filter
def choice_at(choices, index):
    try:
        return choices[index]
    except (IndexError, TypeError, KeyError):
        return ""
