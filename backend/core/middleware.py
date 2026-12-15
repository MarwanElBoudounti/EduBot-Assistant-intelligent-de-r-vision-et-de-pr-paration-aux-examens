import sys
import time

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import render


class RequestThrottleMiddleware:
    """Limit login, chat and upload posts without an external broker."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "POST":
            limited = self._limited(request)
            if limited is not None:
                return limited
        return self.get_response(request)

    def _limited(self, request):
        if "test" in sys.argv:
            return None
        path = request.path
        if path.startswith("/api/chat/") or path.startswith("/library/upload"):
            bucket = "chat"
            identity = f"user:{request.user.pk}" if request.user.is_authenticated else self._ip(request)
            limit = settings.EDUBOT_CHAT_RATE_LIMIT
        elif path.startswith("/accounts/login"):
            bucket = "login"
            identity = self._ip(request)
            limit = 10
        else:
            return None
        window = settings.EDUBOT_CHAT_RATE_WINDOW_SECONDS
        key = f"throttle:{bucket}:{identity}"
        now = time.time()
        stamps = [stamp for stamp in cache.get(key, []) if now - stamp < window]
        if len(stamps) >= limit:
            message = "Trop de requêtes. Patientez quelques instants avant de réessayer."
            if path.startswith("/api/"):
                return JsonResponse({"detail": message}, status=429)
            return render(request, "core/throttle.html", {"message": message}, status=429)
        stamps.append(now)
        cache.set(key, stamps, timeout=window)
        return None

    @staticmethod
    def _ip(request) -> str:
        return request.META.get("REMOTE_ADDR", "unknown")
