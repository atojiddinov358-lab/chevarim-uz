import csv
from datetime import timedelta

from django.contrib import admin, messages
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import (
    Bildirishnoma, Buyurtma, BuyurtmaTarixi, Chevar, ChevarLike,
    Koylak, KoylakLike, KoylakRasm, ChevarPortfolio, MijozSharhi,
)

# ---------------------------------------------------------------- umumiy sozlamalar
admin.site.site_header = "CHEVARLAR.UZ"
admin.site.site_title = "Chevarlar.uz boshqaruv"
admin.site.index_title = "Boshqaruv paneli"
admin.site.index_template = "admin/chevarim_index.html"

STATUS_COLORS = {
    "new": "#d97706",
    "confirmed": "#2563eb",
    "sewing": "#7c3aed",
    "ready": "#059669",
    "delivered": "#0f766e",
    "cancelled": "#dc2626",
}


def _badge(text, color):
    return format_html('<span class="cv-badge" style="--c:{}">{}</span>', color, text)


def _thumb(image, size=44, round_=True):
    if not image:
        return format_html('<span class="cv-thumb cv-thumb--empty" style="--s:{}px">—</span>', size)
    return format_html(
        '<img class="cv-thumb{}" src="{}" alt="" loading="lazy" style="--s:{}px">',
        " cv-thumb--round" if round_ else "", image.url, size,
    )


def _csv_safe(value):
    # Excel formulalaridan himoya (CSV injection)
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


# ---------------------------------------------------------------- Chevar
class ChevarPortfolioInline(admin.TabularInline):
    model = ChevarPortfolio
    extra = 0
    fields = ("image", "caption")
    verbose_name = "Portfolio rasmi"
    verbose_name_plural = "Portfolio rasmlari"


@admin.register(Chevar)
class ChevarAdmin(admin.ModelAdmin):
    list_display = (
        "photo_preview", "name", "specialty", "city", "experience_years",
        "likes_count", "orders_count", "verification_badge", "is_verified", "is_active",
    )
    list_display_links = ("photo_preview", "name")
    list_filter = ("is_verified", "verification_requested", "is_active", "city")
    search_fields = ("name", "specialty", "city", "phone", "telegram", "user__username")
    list_editable = ("is_verified", "is_active")
    list_per_page = 25
    list_select_related = ("user",)
    readonly_fields = ("created_at", "photo_preview_large")
    inlines = [ChevarPortfolioInline]
    actions = ["verify_selected", "unverify_selected", "activate_selected", "deactivate_selected", "export_csv"]
    fieldsets = (
        ("Asosiy ma'lumot", {"fields": ("user", "name", "specialty", "city", "experience_years", "bio")}),
        ("Rasm", {"fields": ("photo", "photo_preview_large")}),
        ("Aloqa", {"fields": ("phone", "telegram", "whatsapp", "instagram", "working_hours")}),
        ("Holat", {"fields": ("is_active", "is_verified", "verification_requested", "created_at")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _likes=Count("likes", distinct=True), _orders=Count("buyurtmalar", distinct=True)
        )

    @admin.display(description="Rasm")
    def photo_preview(self, obj):
        return _thumb(obj.photo)

    @admin.display(description="Joriy rasm")
    def photo_preview_large(self, obj):
        return _thumb(obj.photo, 140, round_=False)

    @admin.display(description="❤ Like", ordering="_likes")
    def likes_count(self, obj):
        return obj._likes

    @admin.display(description="Buyurtma", ordering="_orders")
    def orders_count(self, obj):
        return obj._orders

    @admin.display(description="Tasdiq holati")
    def verification_badge(self, obj):
        if obj.is_verified:
            return _badge("Tasdiqlangan", "#059669")
        if obj.verification_requested:
            return _badge("So'rov yuborilgan", "#d97706")
        return _badge("Tasdiqlanmagan", "#6b7280")

    @admin.action(description="✔ Tanlanganlarni tasdiqlash")
    def verify_selected(self, request, queryset):
        n = queryset.update(is_verified=True, verification_requested=False)
        self.message_user(request, f"{n} ta chevar tasdiqlandi.", messages.SUCCESS)

    @admin.action(description="✖ Tanlanganlarning tasdig'ini olib tashlash")
    def unverify_selected(self, request, queryset):
        n = queryset.update(is_verified=False)
        self.message_user(request, f"{n} ta chevarning tasdig'i olib tashlandi.", messages.WARNING)

    @admin.action(description="● Tanlanganlarni faollashtirish")
    def activate_selected(self, request, queryset):
        n = queryset.update(is_active=True)
        self.message_user(request, f"{n} ta chevar faollashtirildi.", messages.SUCCESS)

    @admin.action(description="○ Tanlanganlarni o'chirib qo'yish (yashirish)")
    def deactivate_selected(self, request, queryset):
        n = queryset.update(is_active=False)
        self.message_user(request, f"{n} ta chevar yashirildi.", messages.WARNING)

    @admin.action(description="⬇ CSV faylga yuklab olish")
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="chevarlar.csv"'
        response.write("\ufeff")
        w = csv.writer(response)
        w.writerow(["Ism", "Yo'nalish", "Hudud", "Tajriba", "Telefon", "Tasdiqlangan", "Faol"])
        for c in queryset:
            w.writerow([_csv_safe(c.name), _csv_safe(c.specialty), _csv_safe(c.city), c.experience_years,
                        _csv_safe(c.phone), "ha" if c.is_verified else "yo'q", "ha" if c.is_active else "yo'q"])
        return response


# ---------------------------------------------------------------- Ko'ylak
class KoylakRasmInline(admin.TabularInline):
    model = KoylakRasm
    extra = 1


@admin.register(Koylak)
class KoylakAdmin(admin.ModelAdmin):
    list_display = ("image_preview", "title", "chevar", "category_badge", "price_display",
                    "estimated_days", "likes_count", "is_featured", "created_at")
    list_display_links = ("image_preview", "title")
    list_editable = ("is_featured",)
    inlines = [KoylakRasmInline]
    list_filter = ("category", "is_featured", "chevar__city")
    search_fields = ("title", "description", "chevar__name")
    date_hierarchy = "created_at"
    list_per_page = 25
    list_select_related = ("chevar",)
    autocomplete_fields = ("chevar",)
    readonly_fields = ("created_at", "image_preview_large")
    actions = ["feature_selected", "unfeature_selected"]
    fieldsets = (
        ("Mahsulot", {"fields": ("chevar", "title", "category", "description")}),
        ("Narx va muddat", {"fields": ("price", "estimated_days")}),
        ("Rasm", {"fields": ("image", "image_preview_large")}),
        ("Ko'rsatish", {"fields": ("is_featured", "created_at")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_likes=Count("likes", distinct=True))

    @admin.display(description="Rasm")
    def image_preview(self, obj):
        return _thumb(obj.image, 52, round_=False)

    @admin.display(description="Joriy rasm")
    def image_preview_large(self, obj):
        return _thumb(obj.image, 160, round_=False)

    @admin.display(description="Turi", ordering="category")
    def category_badge(self, obj):
        return _badge(obj.get_category_display(), "#7b2d3b")

    @admin.display(description="Narxi", ordering="price")
    def price_display(self, obj):
        return f"{int(obj.price):,}".replace(",", " ") + " so'm"

    @admin.display(description="❤ Like", ordering="_likes")
    def likes_count(self, obj):
        return obj._likes

    @admin.action(description="★ Bosh sahifada ko'rsatish")
    def feature_selected(self, request, queryset):
        n = queryset.update(is_featured=True)
        self.message_user(request, f"{n} ta ko'ylak bosh sahifaga qo'yildi.", messages.SUCCESS)

    @admin.action(description="☆ Bosh sahifadan olib tashlash")
    def unfeature_selected(self, request, queryset):
        n = queryset.update(is_featured=False)
        self.message_user(request, f"{n} ta ko'ylak bosh sahifadan olindi.", messages.WARNING)


# ---------------------------------------------------------------- Buyurtma
class BuyurtmaTarixiInline(admin.TabularInline):
    model = BuyurtmaTarixi
    extra = 0
    readonly_fields = ("created_at",)


def _status_action(code, label):
    @admin.action(description=f"Holatni belgilash → {label}")
    def action(modeladmin, request, queryset):
        n = 0
        for order in queryset.exclude(status=code):
            order.status = code
            order.save(update_fields=["status", "updated_at"])
            BuyurtmaTarixi.objects.create(buyurtma=order, status=code, izoh="Administrator tomonidan yangilandi")
            n += 1
        modeladmin.message_user(request, f"{n} ta buyurtma «{label}» holatiga o'tkazildi.", messages.SUCCESS)
    action.__name__ = f"set_status_{code}"
    return action


@admin.register(Buyurtma)
class BuyurtmaAdmin(admin.ModelAdmin):
    list_display = ("short_id", "customer_name", "phone_link", "chevar", "koylak", "region",
                    "status_badge", "created_at")
    list_display_links = ("short_id", "customer_name")
    list_filter = ("status", "region", "chevar", "created_at")
    search_fields = ("customer_name", "phone", "tracking_id__exact", "chevar__name", "koylak__title")
    readonly_fields = ("tracking_id", "tracking_token", "created_at", "updated_at")
    inlines = [BuyurtmaTarixiInline]
    date_hierarchy = "created_at"
    list_per_page = 25
    list_select_related = ("chevar", "koylak")
    autocomplete_fields = ("chevar", "koylak")
    actions = [_status_action(c, l) for c, l in Buyurtma.STATUS_CHOICES] + ["export_csv"]
    fieldsets = (
        ("Mijoz", {"fields": ("customer_name", "phone", "region")}),
        ("Buyurtma", {"fields": ("chevar", "koylak", "measurements_note")}),
        ("Holat", {"fields": ("status",)}),
        ("Tizim ma'lumotlari", {"classes": ("collapse",),
                                "fields": ("tracking_id", "tracking_token", "created_at", "updated_at")}),
    )

    @admin.display(description="Kod", ordering="tracking_id")
    def short_id(self, obj):
        return format_html("<code>#{}</code>", str(obj.tracking_id)[:8].upper())

    @admin.display(description="Telefon", ordering="phone")
    def phone_link(self, obj):
        clean = "".join(ch for ch in obj.phone if ch.isdigit() or ch == "+")
        return format_html('<a href="tel:{}">{}</a>', clean, obj.phone)

    @admin.display(description="Holati", ordering="status")
    def status_badge(self, obj):
        return _badge(obj.get_status_display(), STATUS_COLORS.get(obj.status, "#6b7280"))

    @admin.action(description="⬇ CSV faylga yuklab olish")
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="buyurtmalar.csv"'
        response.write("\ufeff")
        w = csv.writer(response)
        w.writerow(["Kod", "Mijoz", "Telefon", "Hudud", "Chevar", "Ko'ylak", "Holat", "Sana"])
        for o in queryset.select_related("chevar", "koylak"):
            w.writerow([str(o.tracking_id)[:8].upper(), _csv_safe(o.customer_name), _csv_safe(o.phone),
                        _csv_safe(o.region), _csv_safe(o.chevar.name if o.chevar else ""),
                        _csv_safe(o.koylak.title if o.koylak else ""), o.get_status_display(),
                        timezone.localtime(o.created_at).strftime("%Y-%m-%d %H:%M")])
        return response

    def save_model(self, request, obj, form, change):
        old_status = Buyurtma.objects.filter(pk=obj.pk).values_list("status", flat=True).first() if change else None
        super().save_model(request, obj, form, change)
        if old_status != obj.status:
            BuyurtmaTarixi.objects.create(buyurtma=obj, status=obj.status, izoh="Administrator tomonidan yangilandi")


# ---------------------------------------------------------------- Bildirishnoma
@admin.register(Bildirishnoma)
class BildirishnomaAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "read_badge", "created_at")
    list_filter = ("is_read", "created_at")
    search_fields = ("title", "message", "user__username")
    readonly_fields = ("created_at",)
    list_select_related = ("user",)
    list_per_page = 30
    actions = ["mark_read", "mark_unread"]

    @admin.display(description="Holati", ordering="is_read")
    def read_badge(self, obj):
        return _badge("O'qilgan", "#6b7280") if obj.is_read else _badge("Yangi", "#d97706")

    @admin.action(description="✔ O'qilgan deb belgilash")
    def mark_read(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_read=True)} ta xabar o'qilgan deb belgilandi.", messages.SUCCESS)

    @admin.action(description="● O'qilmagan deb belgilash")
    def mark_unread(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_read=False)} ta xabar o'qilmagan deb belgilandi.", messages.SUCCESS)


# ---------------------------------------------------------------- Portfolio
@admin.register(ChevarPortfolio)
class ChevarPortfolioAdmin(admin.ModelAdmin):
    list_display = ("image_preview", "chevar", "caption", "created_at")
    list_display_links = ("image_preview", "chevar")
    search_fields = ("chevar__name", "caption")
    list_select_related = ("chevar",)
    autocomplete_fields = ("chevar",)
    list_per_page = 30

    @admin.display(description="Rasm")
    def image_preview(self, obj):
        return _thumb(obj.image, 52, round_=False)


# ---------------------------------------------------------------- Sharhlar
@admin.register(MijozSharhi)
class MijozSharhiAdmin(admin.ModelAdmin):
    list_display = ("order", "stars", "short_text", "approval_badge", "is_approved", "created_at")
    list_filter = ("is_approved", "rating", "created_at")
    search_fields = ("order__customer_name", "text", "order__tracking_id__exact")
    list_editable = ("is_approved",)
    readonly_fields = ("order", "rating", "text", "created_at")
    list_select_related = ("order",)
    list_per_page = 30
    actions = ["approve_selected", "hide_selected"]

    def has_add_permission(self, request):
        return False

    @admin.display(description="Baho", ordering="rating")
    def stars(self, obj):
        return format_html('<span class="cv-stars" title="{}/5">{}{}</span>',
                           obj.rating, "★" * obj.rating, "☆" * (5 - obj.rating))

    @admin.display(description="Fikr")
    def short_text(self, obj):
        return (obj.text[:70] + "…") if len(obj.text) > 70 else obj.text

    @admin.display(description="Holati", ordering="is_approved")
    def approval_badge(self, obj):
        return _badge("Saytda", "#059669") if obj.is_approved else _badge("Moderatsiyada", "#d97706")

    @admin.action(description="✔ Saytda ko'rsatish (tasdiqlash)")
    def approve_selected(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_approved=True)} ta sharh tasdiqlandi.", messages.SUCCESS)

    @admin.action(description="✖ Saytdan yashirish")
    def hide_selected(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_approved=False)} ta sharh yashirildi.", messages.WARNING)


# ---------------------------------------------------------------- Like'lar
@admin.register(KoylakLike)
class KoylakLikeAdmin(admin.ModelAdmin):
    list_display = ("koylak", "created_at")
    list_select_related = ("koylak",)
    date_hierarchy = "created_at"
    search_fields = ("koylak__title",)
    list_per_page = 50


@admin.register(ChevarLike)
class ChevarLikeAdmin(admin.ModelAdmin):
    list_display = ("chevar", "created_at")
    list_select_related = ("chevar",)
    date_hierarchy = "created_at"
    search_fields = ("chevar__name",)
    list_per_page = 50


# ---------------------------------------------------------------- Dashboard
def _dashboard_context():
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    per_day = {
        row["d"]: row["n"]
        for row in Buyurtma.objects.filter(created_at__date__gte=days[0])
        .annotate(d=TruncDate("created_at")).values("d").annotate(n=Count("id"))
    }
    counts = [per_day.get(d, 0) for d in days]
    peak = max(counts) or 1
    week = [
        {"label": d.strftime("%d.%m"), "n": n, "pct": max(round(n * 100 / peak), 4 if n else 2)}
        for d, n in zip(days, counts)
    ]

    status_n = {r["status"]: r["n"] for r in Buyurtma.objects.values("status").annotate(n=Count("id"))}
    total_orders = sum(status_n.values())
    statuses = [
        {"label": label, "n": status_n.get(code, 0), "color": STATUS_COLORS[code],
         "pct": round(status_n.get(code, 0) * 100 / total_orders) if total_orders else 0,
         "url": f"{reverse('admin:atelier_buyurtma_changelist')}?status__exact={code}"}
        for code, label in Buyurtma.STATUS_CHOICES
    ]

    orders_url = reverse("admin:atelier_buyurtma_changelist")
    chevar_url = reverse("admin:atelier_chevar_changelist")
    review_url = reverse("admin:atelier_mijozsharhi_changelist")
    new_orders = status_n.get("new", 0)
    pending_verify = Chevar.objects.filter(verification_requested=True, is_verified=False).count()
    pending_reviews = MijozSharhi.objects.filter(is_approved=False).count()

    stats = [
        {"icon": "🧵", "label": "Yangi buyurtmalar", "value": new_orders, "tone": "amber",
         "hint": "Javob kutmoqda", "url": f"{orders_url}?status__exact=new"},
        {"icon": "📦", "label": "Jami buyurtmalar", "value": total_orders, "tone": "wine",
         "hint": "Barcha vaqt uchun", "url": orders_url},
        {"icon": "✂️", "label": "Chevarlar", "value": Chevar.objects.filter(is_active=True).count(),
         "tone": "green", "hint": "Faol ustalar", "url": f"{chevar_url}?is_active__exact=1"},
        {"icon": "🛡️", "label": "Tasdiq kutayotgan", "value": pending_verify, "tone": "blue",
         "hint": "Chevar so'rovlari",
         "url": f"{chevar_url}?verification_requested__exact=1&is_verified__exact=0"},
        {"icon": "👗", "label": "Ko'ylaklar", "value": Koylak.objects.count(), "tone": "violet",
         "hint": "Katalogdagi mahsulot", "url": reverse("admin:atelier_koylak_changelist")},
        {"icon": "⭐", "label": "Moderatsiyadagi sharhlar", "value": pending_reviews, "tone": "rose",
         "hint": "Tasdiq kutmoqda", "url": f"{review_url}?is_approved__exact=0"},
    ]

    recent = Buyurtma.objects.select_related("chevar", "koylak")[:6]
    top = Chevar.objects.annotate(_likes=Count("likes", distinct=True)).order_by("-_likes", "name")[:5]
    top_peak = max([c._likes for c in top] or [0]) or 1
    top_chevars = [{"obj": c, "likes": c._likes, "pct": round(c._likes * 100 / top_peak)} for c in top]

    return {
        "cv_stats": stats,
        "cv_week": week,
        "cv_week_total": sum(counts),
        "cv_statuses": statuses,
        "cv_total_orders": total_orders,
        "cv_recent": [
            {"obj": o, "color": STATUS_COLORS.get(o.status, "#6b7280"),
             "url": reverse("admin:atelier_buyurtma_change", args=[o.pk])}
            for o in recent
        ],
        "cv_top_chevars": top_chevars,
        "cv_attention": [
            x for x in (
                new_orders and {"text": f"{new_orders} ta yangi buyurtma javob kutmoqda", "url": f"{orders_url}?status__exact=new"},
                pending_verify and {"text": f"{pending_verify} ta chevar tasdiq so'ragan",
                                    "url": f"{chevar_url}?verification_requested__exact=1&is_verified__exact=0"},
                pending_reviews and {"text": f"{pending_reviews} ta sharh moderatsiyada", "url": f"{review_url}?is_approved__exact=0"},
            ) if x
        ],
        "cv_links": {
            "order": reverse("admin:atelier_buyurtma_changelist"),
            "chevar_add": reverse("admin:atelier_chevar_add"),
            "koylak_add": reverse("admin:atelier_koylak_add"),
            "site": reverse("atelier:home"),
        },
    }


_original_index = admin.site.index


def _index_with_dashboard(request, extra_context=None):
    ctx = _dashboard_context()
    ctx.update(extra_context or {})
    return _original_index(request, extra_context=ctx)


admin.site.index = _index_with_dashboard
