from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from atelier.models import Chevar, Koylak


class ProductSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Koylak.objects.select_related("chevar").filter(chevar__is_active=True)

    def location(self, obj):
        return reverse("atelier:koylak_detail", args=[obj.pk])

    def lastmod(self, obj):
        return obj.created_at


class StaticSitemap(Sitemap):
    priority = 0.5
    changefreq = "weekly"

    def items(self):
        return ["atelier:home", "atelier:koylaklar", "atelier:chevarlar", "atelier:buyurtma"]

    def location(self, item):
        return reverse(item)
