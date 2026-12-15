from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "EduBot"
admin.site.site_title = "EduBot"
admin.site.index_title = "Administration"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("chat/", include("chatbot.urls")),
    path("library/", include("documents.urls")),
    path("learning/", include("learning.urls")),
    path("reviews/", include("reviews.urls")),
    path("api/chat/", include("chatbot.api_urls")),
    path("api/reviews/", include("reviews.api_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = "core.views.error_403"
handler404 = "core.views.error_404"
handler500 = "core.views.error_500"
