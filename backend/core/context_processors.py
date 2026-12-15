from django.conf import settings

from django.db.utils import OperationalError, ProgrammingError

from core.access import is_admin, is_teacher, role_of
from core.models import SiteSetting


def edubot(request):
    user = getattr(request, "user", None)
    unread = []
    unread_count = 0
    theme = "system"
    if user is not None and user.is_authenticated:
        unread = list(user.notifications.filter(is_read=False)[:8])
        unread_count = user.notifications.filter(is_read=False).count()
        profile = getattr(user, "profile", None)
        if profile is not None:
            theme = profile.theme
    try:
        site = SiteSetting.load()
    except (OperationalError, ProgrammingError):
        site = None
    return {
        "edubot_mock_mode": settings.EDUBOT_MOCK_MODE,
        "edubot_role": role_of(user) if user is not None else None,
        "edubot_is_teacher": is_teacher(user) if user is not None else False,
        "edubot_is_admin": is_admin(user) if user is not None else False,
        "edubot_unread": unread,
        "edubot_unread_count": unread_count,
        "edubot_theme": theme,
        "edubot_site_name": site.site_name if site else "EduBot",
        "edubot_poll_interval": settings.N8N_POLL_INTERVAL_SECONDS,
        "edubot_poll_max": settings.N8N_POLL_MAX_SECONDS,
    }
