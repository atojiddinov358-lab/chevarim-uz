from django.conf import settings
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from django.urls import include, path, re_path
from django.views.static import serve as media_serve

from .sitemaps import ProductSitemap, StaticSitemap

sitemaps = {"static": StaticSitemap, "products": ProductSitemap}


def robots_txt(request):
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin/\n"
        f"Sitemap: https://{settings.DOMAIN}/sitemap.xml\n"
    )
    return HttpResponse(content, content_type="text/plain")


urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": sitemaps},
        name="django.contrib.sitemaps.views.sitemap",
    ),
    path("robots.txt", robots_txt, name="robots_txt"),
    path("", include("atelier.urls")),
]

if settings.SERVE_MEDIA:
    # Yuklangan rasmlar DEBUG=0 bo'lganda ham ko'rinishi uchun (nginx bo'lmagan holatda)
    urlpatterns += [
        re_path(
            r"^%s(?P<path>.*)$" % settings.MEDIA_URL.lstrip("/"),
            media_serve,
            {"document_root": settings.MEDIA_ROOT},
        ),
    ]
