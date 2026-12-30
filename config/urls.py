import environ
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from config.views import legacy_code_redirect, legacy_wiciedze_redirect
from rozdroze.views import WybierzView

env = environ.Env()

urlpatterns = [
    path(f"{env('DJANGO_ADMIN_URL', default='admin')}/", admin.site.urls),
    re_path(r"^$", WybierzView.as_view(), name="root-hub"),
    path("", include("core.urls")),
    path("gallery/", include(("gallery.urls", "gallery"), namespace="gallery")),  # gallery
    path("rugby/", include("rugby.urls")),  # rugby
    path("tonguetwister/", include("tonguetwister.urls")),  # tonguetwister
    path("wyraj/", include("bies.urls")),  # bies
    path("docdiff/", include("docdiff.urls")),  # AI Document Diff Tool
    path("wybierz/", include("rozdroze.urls", namespace="rozdroze")),
    path("codillin/", include(("code.urls", "code"), namespace="code")),
    path("codzillin/", legacy_code_redirect),
    path("codzillin/<path:path>", legacy_code_redirect),
    path("code/", legacy_code_redirect),
    path("code/<path:path>", legacy_code_redirect),
    path("wiciedze/", include(("wiciedzy.urls", "wiciedzy"), namespace="wiciedzy")),
    path("wiciedzy/", legacy_wiciedze_redirect),
    path("wiciedzy/<path:path>", legacy_wiciedze_redirect),
    path("wyciedzy/", legacy_wiciedze_redirect),
    path("wyciedzy/<path:path>", legacy_wiciedze_redirect),
    # API
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

handler404 = "config.views.custom_404_view"

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    if getattr(settings, "MEDIA_ROOT", None):
        urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
