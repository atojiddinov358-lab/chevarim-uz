from django.db.models import Count, Exists, OuterRef

from .models import Chevar, ChevarLike, Koylak, KoylakLike

LIKE_TURLARI = {"koylak": (Koylak, KoylakLike), "chevar": (Chevar, ChevarLike)}


def like_bilan(queryset, request, tur):
    """Har bir obyektga likes_count va liked qo'shadi, eng ko'p like olgani birinchi."""
    like_model = LIKE_TURLARI[tur][1]
    meniki = like_model.objects.filter(
        session_key=request.mehmon, **{tur: OuterRef("pk")}
    )
    tartib = list(queryset.model._meta.ordering)
    return queryset.annotate(
        likes_count=Count("likes", distinct=True), liked=Exists(meniki)
    ).order_by("-likes_count", *tartib, "pk")
