import os
import urllib.error
import urllib.request
import uuid

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q, Sum
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.crypto import constant_time_compare
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    AkkauntForm,
    BuyurtmaForm,
    ChevarBolishForm,
    ChevarPortfolioForm,
    ChevarProfilForm,
    KoylakQoshishForm,
    KoylakTahrirlashForm,
    MijozSharhiForm,
)
from .likes import LIKE_TURLARI, like_bilan
from .models import (
    VILOYAT_CHOICES,
    Bildirishnoma,
    Buyurtma,
    BuyurtmaTarixi,
    Chevar,
    ChevarLike,
    ChevarPortfolio,
    Koylak,
    KoylakLike,
    KoylakRasm,
    MijozSharhi,
)

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def _is_vercel_env():
    return bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))


def _upload_to_supabase_storage(uploaded_file, folder="uploads"):
    """Faylni Supabase Storage bucket'ga yuklaydi va uning public URL manzilini qaytaradi."""
    if not uploaded_file:
        return None

    supabase_url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    bucket = os.environ.get("SUPABASE_STORAGE_BUCKET", "media").strip()

    if not supabase_url or not service_key:
        return None

    ext = os.path.splitext(uploaded_file.name or "")[1].lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        ext = ".jpg"

    object_path = f"{folder}/{uuid.uuid4().hex}{ext}"
    upload_url = f"{supabase_url}/storage/v1/object/{bucket}/{object_path}"

    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
    payload = uploaded_file.read()
    content_type = getattr(uploaded_file, "content_type", None) or "application/octet-stream"

    req = urllib.request.Request(
        upload_url,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {service_key}",
            "apikey": service_key,
            "Content-Type": content_type,
            "x-upsert": "true",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20):
            pass
    except (urllib.error.URLError, OSError):
        return None

    return f"{supabase_url}/storage/v1/object/public/{bucket}/{object_path}"


def _prepare_upload_file(uploaded_file, folder, request, label="Rasm"):
    """Vercel'da /var/task/media read-only bo'lgani uchun faylni Supabase Storage'ga yuboradi.
    Agar modeldagi ImageField URL qabul qilmasa, ham URL'ni qaytarish uchun ContentFile emas,
    balki natija (file_or_url, ok) qaytaradi."""
    if not uploaded_file:
        return None, True

    if _is_vercel_env():
        public_url = _upload_to_supabase_storage(uploaded_file, folder=folder)
        if not public_url:
            messages.error(
                request,
                f"{label}ni Supabase Storage'ga yuklab bo'lmadi. Sozlamalarni tekshiring.",
            )
            return None, False
        return public_url, True

    return uploaded_file, True


def _set_model_image(instance, field_name, uploaded_file, folder, request, label="Rasm"):
    """Modeldagi ImageField yoki URL maydoniga rasmni xavfsiz biriktiradi."""
    prepared, ok = _prepare_upload_file(uploaded_file, folder=folder, request=request, label=label)
    if not ok or prepared is None:
        return ok

    if isinstance(prepared, str):
        # Agar modelda mos URL maydoni bo'lsa, o'shanga ham yozamiz
        url_field = f"{field_name}_url"
        if hasattr(instance, url_field):
            setattr(instance, url_field, prepared)
        # Standart ImageField'ga faqat storage URL'ni qabul qiladigan backend ulangan bo'lsa yozamiz;
        # aks holda FileSystemStorage xato bermasligi uchun bo'sh qoldiramiz.
        try:
            setattr(instance, field_name, prepared)
        except Exception:
            setattr(instance, field_name, None)
        return True

    setattr(instance, field_name, prepared)
    return True


def _get_or_create_chevar_for_user(user):
    chevar = getattr(user, "chevar_profile", None)
    if chevar is None:
        chevar = Chevar.objects.create(
            user=user,
            name=user.get_full_name() or user.username,
            specialty="Zamonaviy ayollar ko'ylagi",
            city="Toshkent shahri",
            experience_years=1,
            phone="+998 90 000 00 00",
            bio="Yangi chevar profili",
        )
    return chevar


def _handle_order_post(request):
    form = BuyurtmaForm(request.POST)
    if form.is_valid():
        order = form.save(commit=False)
        if not order.chevar and order.koylak:
            order.chevar = order.koylak.chevar
        order.save()
        BuyurtmaTarixi.objects.create(buyurtma=order, status=order.status, izoh="Buyurtma qabul qilindi")
        if order.chevar and order.chevar.user_id:
            Bildirishnoma.objects.create(
                user=order.chevar.user,
                title="Yangi buyurtma",
                message=f"{order.customer_name} sizga yangi buyurtma yubordi.",
                url=reverse("atelier:chevar_kabinet"),
            )
        messages.success(request, "Buyurtmangiz qabul qilindi. Kuzatish havolasini saqlab qo'ying.")
        return True, form
    messages.error(request, "Formada xatolik bor. Maydonlarni tekshirib qaytadan yuboring.")
    return False, form


def home(request):
    initial = {}
    if request.GET.get("koylak"):
        initial["koylak"] = request.GET.get("koylak")
    if request.GET.get("chevar"):
        initial["chevar"] = request.GET.get("chevar")
    if request.GET.get("region"):
        initial["region"] = request.GET.get("region")

    if request.method == "POST":
        ok, form = _handle_order_post(request)
        if ok:
            order = form.instance
            return redirect("atelier:order_track", tracking_id=order.tracking_id, token=order.tracking_token)
    else:
        form = BuyurtmaForm(initial=initial)

    featured_koylaks = like_bilan(
        Koylak.objects.select_related("chevar").prefetch_related("rasmlar").filter(is_featured=True, chevar__is_active=True),
        request,
        "koylak",
    )[:6]
    chevars = like_bilan(Chevar.objects.filter(is_active=True), request, "chevar")[:6]

    return render(
        request,
        "atelier/home.html",
        {
            "featured_koylaks": featured_koylaks,
            "chevars": chevars,
            "form": form,
            "regions": VILOYAT_CHOICES,
        },
    )


def koylaklar_list(request):
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    min_price = request.GET.get("min_price", "").strip()
    region = request.GET.get("region", "").strip()
    verified = request.GET.get("verified", "") == "1"
    ordering = request.GET.get("sort", "newest").strip()

    queryset = Koylak.objects.select_related("chevar").prefetch_related("rasmlar").all()
    if q:
        queryset = queryset.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(chevar__name__icontains=q)
            | Q(chevar__city__icontains=q)
        )
    if category:
        queryset = queryset.filter(category=category)
    if region:
        queryset = queryset.filter(chevar__city=region)
    if max_price.isdigit():
        queryset = queryset.filter(price__lte=int(max_price))
    if min_price.isdigit():
        queryset = queryset.filter(price__gte=int(min_price))
    if verified:
        queryset = queryset.filter(chevar__is_verified=True)
    if ordering not in {"price_asc", "price_desc", "popular", "newest"}:
        ordering = "newest"
    liked_queryset = like_bilan(queryset, request, "koylak")
    if ordering == "price_asc":
        liked_queryset = liked_queryset.order_by("price", "-created_at")
    elif ordering == "price_desc":
        liked_queryset = liked_queryset.order_by("-price", "-created_at")
    elif ordering == "popular":
        liked_queryset = liked_queryset.order_by("-likes_count", "-created_at")
    else:
        liked_queryset = liked_queryset.order_by("-created_at")

    paginator = Paginator(liked_queryset, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    query_params = request.GET.copy()
    query_params.pop("page", None)
    return render(
        request,
        "atelier/koylaklar.html",
        {
            "koylaks": page_obj,
            "page_obj": page_obj,
            "query_string": query_params.urlencode(),
            "q": q,
            "category": category,
            "max_price": max_price,
            "min_price": min_price,
            "region": region,
            "ordering": ordering,
            "verified": verified,
            "regions": VILOYAT_CHOICES,
            "category_choices": Koylak.CATEGORY_CHOICES,
        },
    )


def koylak_detail(request, pk):
    queryset = Koylak.objects.select_related("chevar").prefetch_related("rasmlar")
    koylak = get_object_or_404(like_bilan(queryset, request, "koylak"), pk=pk)
    chevar = like_bilan(Chevar.objects.filter(pk=koylak.chevar_id), request, "chevar").get()
    reviews = MijozSharhi.objects.filter(order__koylak=koylak, is_approved=True).select_related("order")
    rating = reviews.aggregate(avg=Avg("rating"))["avg"]
    related_koylaks = (
        Koylak.objects.filter(category=koylak.category, chevar__is_active=True)
        .exclude(pk=koylak.pk)
        .select_related("chevar")[:4]
    )
    return render(
        request,
        "atelier/koylak_detail.html",
        {
            "koylak": koylak,
            "chevar": chevar,
            "reviews": reviews,
            "average_rating": rating,
            "related_koylaks": related_koylaks,
        },
    )


def chevarlar_list(request):
    q = request.GET.get("q", "").strip()
    city = request.GET.get("city", "").strip()
    verified = request.GET.get("verified", "") == "1"

    chevars = (
        Chevar.objects.prefetch_related("koylaks", "portfolio")
        .filter(is_active=True)
        .annotate(
            average_rating=Avg(
                "buyurtmalar__review__rating",
                filter=Q(buyurtmalar__review__is_approved=True),
            )
        )
    )
    if q:
        chevars = chevars.filter(
            Q(name__icontains=q) | Q(specialty__icontains=q) | Q(bio__icontains=q)
        )
    if city:
        chevars = chevars.filter(city=city)
    if verified:
        chevars = chevars.filter(is_verified=True)

    return render(
        request,
        "atelier/chevarlar.html",
        {
            "chevars": like_bilan(chevars, request, "chevar"),
            "q": q,
            "city": city,
            "verified": verified,
            "regions": VILOYAT_CHOICES,
        },
    )


def favorites(request):
    liked_product_ids = KoylakLike.objects.filter(session_key=request.mehmon).values_list("koylak_id", flat=True)
    liked_tailor_ids = ChevarLike.objects.filter(session_key=request.mehmon).values_list("chevar_id", flat=True)
    products = like_bilan(
        Koylak.objects.filter(pk__in=liked_product_ids, chevar__is_active=True)
        .select_related("chevar")
        .prefetch_related("rasmlar"),
        request,
        "koylak",
    )
    tailors = like_bilan(
        Chevar.objects.filter(pk__in=liked_tailor_ids, is_active=True).prefetch_related("portfolio"),
        request,
        "chevar",
    )
    return render(request, "atelier/favorites.html", {"products": products, "tailors": tailors})


def buyurtma_page(request):
    initial = {}
    if request.GET.get("koylak"):
        initial["koylak"] = request.GET.get("koylak")
    if request.GET.get("chevar"):
        initial["chevar"] = request.GET.get("chevar")
    if request.GET.get("region"):
        initial["region"] = request.GET.get("region")

    if request.method == "POST":
        ok, form = _handle_order_post(request)
        if ok:
            order = form.instance
            return redirect("atelier:order_track", tracking_id=order.tracking_id, token=order.tracking_token)
    else:
        form = BuyurtmaForm(initial=initial)

    return render(request, "atelier/buyurtma.html", {"form": form})


def chevar_bol(request):
    if request.method == "POST":
        form = ChevarBolishForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_photo = form.cleaned_data.get("photo")
            photo_value = uploaded_photo
            supabase_url = None

            if _is_vercel_env() and uploaded_photo:
                supabase_url = _upload_to_supabase_storage(uploaded_photo, folder="chevarlar")
                if not supabase_url:
                    messages.error(
                        request,
                        "Profil rasmini Supabase Storage'ga yuklab bo'lmadi. Keyinroq qayta urinib ko'ring.",
                    )
                    return render(request, "atelier/chevar_bol.html", {"form": form})
                photo_value = supabase_url or uploaded_photo

            user = User.objects.create_user(
                username=form.cleaned_data["username"].strip(),
                password=form.cleaned_data["password"],
                first_name=form.cleaned_data["name"].strip(),
            )
            chevar = Chevar.objects.create(
                user=user,
                name=form.cleaned_data["name"].strip(),
                specialty=form.cleaned_data["specialty"].strip(),
                city=form.cleaned_data["city"].strip(),
                experience_years=form.cleaned_data["experience_years"],
                phone=form.cleaned_data["phone"].strip(),
                bio=form.cleaned_data.get("bio", "").strip(),
                photo=photo_value,
            )
            if supabase_url and hasattr(chevar, "photo_url"):
                chevar.photo_url = supabase_url
                chevar.save(update_fields=["photo_url"])

            login(request, user)
            messages.success(
                request,
                "Tabriklaymiz! Chevar profilingiz tayyor. Endi ko'ylak va narx qo'shishingiz mumkin.",
            )
            return redirect("atelier:chevar_kabinet")
        messages.error(request, "Ma'lumotlarni tekshiring — ba'zi maydonlarda xato bor.")
    else:
        form = ChevarBolishForm()

    return render(request, "atelier/chevar_bol.html", {"form": form})


def chevar_kirish(request):
    if request.user.is_authenticated:
        return redirect("atelier:chevar_kabinet")

    error_msg = None
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, "Chevar kabinetiga xush kelibsiz!")
            return redirect("atelier:chevar_kabinet")
        error_msg = "Login yoki parol noto'g'ri."

    return render(request, "atelier/chevar_kirish.html", {"error_msg": error_msg})


@require_POST
def chevar_chiqish(request):
    logout(request)
    messages.success(request, "Kabinetdan chiqdingiz.")
    return redirect("atelier:home")


@login_required
def chevar_kabinet(request):
    chevar = _get_or_create_chevar_for_user(request.user)
    koylak_form = KoylakQoshishForm()
    portfolio_form = ChevarPortfolioForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add_koylak":
            koylak_form = KoylakQoshishForm(request.POST, request.FILES)
            if koylak_form.is_valid():
                uploaded_photos = koylak_form.cleaned_data["photos"]
                yangi_koylak = koylak_form.save(commit=False)
                yangi_koylak.chevar = chevar

                if _is_vercel_env():
                    uploaded_urls = []
                    for photo in uploaded_photos:
                        url = _upload_to_supabase_storage(photo, folder="koylaklar")
                        if not url:
                            messages.error(
                                request,
                                "Ko'ylak rasmini Supabase Storage'ga yuklab bo'lmadi.",
                            )
                            return redirect("atelier:chevar_kabinet")
                        uploaded_urls.append(url)
                    yangi_koylak.image = uploaded_urls[0] if uploaded_urls else None
                    if hasattr(yangi_koylak, "image_url"):
                        yangi_koylak.image_url = uploaded_urls[0]
                    yangi_koylak.save()
                    for url in uploaded_urls[1:]:
                        rasm_kwargs = {"koylak": yangi_koylak, "image": url}
                        if hasattr(KoylakRasm, "image_url"):
                            rasm_kwargs["image_url"] = url
                        KoylakRasm.objects.create(**rasm_kwargs)
                else:
                    yangi_koylak.image = uploaded_photos[0]
                    yangi_koylak.save()
                    for photo in uploaded_photos[1:]:
                        KoylakRasm.objects.create(koylak=yangi_koylak, image=photo)

                messages.success(request, "Ko'ylak katalogga muvaffaqiyatli qo'shildi!")
                return redirect("atelier:chevar_kabinet")
            messages.error(request, "Ko'ylak ma'lumotlarini tekshiring.")
        elif action == "add_portfolio":
            portfolio_form = ChevarPortfolioForm(request.POST, request.FILES)
            if portfolio_form.is_valid():
                portfolio_item = portfolio_form.save(commit=False)
                portfolio_item.chevar = chevar
                if _is_vercel_env():
                    uploaded_photo = request.FILES.get("image") or getattr(portfolio_item, "image", None)
                    url = _upload_to_supabase_storage(uploaded_photo, folder="portfolio")
                    if not url:
                        messages.error(
                            request,
                            "Portfolio rasmini Supabase Storage'ga yuklab bo'lmadi.",
                        )
                        return redirect("atelier:chevar_kabinet")
                    portfolio_item.image = url
                    if hasattr(portfolio_item, "image_url"):
                        portfolio_item.image_url = url
                portfolio_item.save()
                messages.success(request, "Portfolio ishi qo'shildi.")
                return redirect("atelier:chevar_kabinet")
            messages.error(request, "Portfolio rasmini tekshiring.")

    koylaks = chevar.koylaks.prefetch_related("rasmlar").all()
    buyurtmalar = chevar.buyurtmalar.select_related("koylak").prefetch_related("tarix").all()
    unread_notifications = request.user.bildirishnomalar.filter(is_read=False).count()
    notifications = request.user.bildirishnomalar.filter(is_read=False)[:5]
    analytics = {
        "products": koylaks.count(),
        "likes": Koylak.objects.filter(chevar=chevar).aggregate(total=Count("likes"))["total"] or 0,
        "orders": buyurtmalar.count(),
        "pending": buyurtmalar.filter(status="new").count(),
        "completed": buyurtmalar.filter(status="delivered").count(),
        "order_value": buyurtmalar.exclude(status="cancelled").aggregate(total=Sum("koylak__price"))["total"] or 0,
    }
    return render(
        request,
        "atelier/chevar_kabinet.html",
        {
            "chevar": chevar,
            "koylaks": koylaks,
            "buyurtmalar": buyurtmalar,
            "koylak_form": koylak_form,
            "portfolio_form": portfolio_form,
            "analytics": analytics,
            "unread_notifications": unread_notifications,
            "notifications": notifications,
            "status_choices": BuyurtmaTarixi._meta.get_field("status").choices,
        },
    )


@login_required
def chevar_akkaunt(request):
    """Chevar o'z akkauntini (login, ism, parol) alohida sahifada o'zgartiradi."""
    chevar = _get_or_create_chevar_for_user(request.user)
    akkaunt_form = AkkauntForm(instance=request.user)
    profil_form = ChevarProfilForm(instance=chevar)
    parol_form = PasswordChangeForm(request.user)
    for f in parol_form.fields.values():
        f.widget.attrs["class"] = "form-input"

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_account":
            akkaunt_form = AkkauntForm(request.POST, instance=request.user)
            if akkaunt_form.is_valid():
                user = akkaunt_form.save()
                full_name = user.get_full_name().strip()
                if full_name and chevar.name != full_name:
                    chevar.name = full_name
                    chevar.save(update_fields=["name"])
                messages.success(request, "Akkaunt ma'lumotlari yangilandi.")
                return redirect("atelier:chevar_akkaunt")
            messages.error(request, "Akkaunt ma'lumotlarini tekshiring.")
        elif action == "update_profile":
            profil_form = ChevarProfilForm(request.POST, request.FILES, instance=chevar)
            if profil_form.is_valid():
                profil_item = profil_form.save(commit=False)
                if _is_vercel_env() and request.FILES.get("photo"):
                    url = _upload_to_supabase_storage(request.FILES["photo"], folder="chevarlar")
                    if not url:
                        messages.error(
                            request,
                            "Profil rasmini Supabase Storage'ga yuklab bo'lmadi.",
                        )
                        return redirect("atelier:chevar_akkaunt")
                    profil_item.photo = url
                    if hasattr(profil_item, "photo_url"):
                        profil_item.photo_url = url
                profil_item.save()
                messages.success(request, "Chevar profil ma'lumotlari yangilandi.")
                return redirect("atelier:chevar_akkaunt")
            messages.error(request, "Profil ma'lumotlarini tekshiring.")
        elif action == "request_verification":
            if not chevar.is_verified:
                chevar.verification_requested = True
                chevar.save(update_fields=["verification_requested"])
                messages.success(request, "Tasdiqlash so'rovingiz administratorga yuborildi.")
            return redirect("atelier:chevar_akkaunt")
        elif action == "change_password":
            parol_form = PasswordChangeForm(request.user, request.POST)
            for f in parol_form.fields.values():
                f.widget.attrs["class"] = "form-input"
            if parol_form.is_valid():
                user = parol_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Parol muvaffaqiyatli o'zgartirildi.")
                return redirect("atelier:chevar_akkaunt")
            messages.error(request, "Parolni o'zgartirib bo'lmadi. Xatolarni tekshiring.")

    return render(
        request,
        "atelier/chevar_akkaunt.html",
        {
            "chevar": chevar,
            "akkaunt_form": akkaunt_form,
            "profil_form": profil_form,
            "parol_form": parol_form,
        },
    )


@login_required
def koylak_tahrirlash(request, pk):
    chevar = _get_or_create_chevar_for_user(request.user)
    koylak = get_object_or_404(Koylak, pk=pk, chevar=chevar)
    if request.method == "POST":
        form = KoylakTahrirlashForm(request.POST, request.FILES, instance=koylak)
        if form.is_valid():
            photos = form.cleaned_data.get("photos") or []
            if len(photos) > 5:
                form.add_error("photos", "Ko'pi bilan 5 ta yangi rasm tanlang.")
            else:
                item = form.save(commit=False)
                if photos:
                    if _is_vercel_env():
                        uploaded_urls = []
                        for photo in photos:
                            url = _upload_to_supabase_storage(photo, folder="koylaklar")
                            if not url:
                                messages.error(
                                    request,
                                    "Yangilangan rasmni Supabase Storage'ga yuklab bo'lmadi.",
                                )
                                return redirect("atelier:koylak_tahrirlash", pk=pk)
                            uploaded_urls.append(url)
                        item.image = uploaded_urls[0] if uploaded_urls else item.image
                        if hasattr(item, "image_url"):
                            item.image_url = uploaded_urls[0]
                        item.save()
                        item.rasmlar.all().delete()
                        for url in uploaded_urls[1:]:
                            rasm_kwargs = {"koylak": item, "image": url}
                            if hasattr(KoylakRasm, "image_url"):
                                rasm_kwargs["image_url"] = url
                            KoylakRasm.objects.create(**rasm_kwargs)
                    else:
                        item.image = photos[0]
                        item.save()
                        item.rasmlar.all().delete()
                        for photo in photos[1:]:
                            KoylakRasm.objects.create(koylak=item, image=photo)
                else:
                    item.save()
                messages.success(request, "Mahsulot ma'lumotlari yangilandi.")
                return redirect("atelier:chevar_kabinet")
    else:
        form = KoylakTahrirlashForm(instance=koylak)
    return render(request, "atelier/koylak_tahrirlash.html", {"form": form, "koylak": koylak})


@login_required
def koylak_ochirish(request, pk):
    chevar = _get_or_create_chevar_for_user(request.user)
    koylak = get_object_or_404(Koylak, pk=pk, chevar=chevar)
    if request.method == "POST":
        koylak.delete()
        messages.success(request, "Ko'ylak o'chirildi.")
    return redirect("atelier:chevar_kabinet")


@require_POST
def like_bosish(request, tur, pk):
    if tur not in LIKE_TURLARI:
        return JsonResponse({"error": "Noto'g'ri tur"}, status=404)
    model, like_model = LIKE_TURLARI[tur]
    queryset = model.objects.filter(is_active=True) if model is Chevar else model.objects.all()
    obj = get_object_or_404(queryset, pk=pk)
    like, yangi = like_model.objects.get_or_create(session_key=request.mehmon, **{tur: obj})
    if not yangi:
        like.delete()

    if request.headers.get("x-requested-with") == "fetch":
        return JsonResponse({"liked": yangi, "count": obj.likes.count()})
    orqaga = request.META.get("HTTP_REFERER", "")
    if not url_has_allowed_host_and_scheme(orqaga, {request.get_host()}, request.is_secure()):
        orqaga = "/"
    return redirect(orqaga)


@require_POST
def review_submit(request, tracking_id, token):
    order = get_object_or_404(Buyurtma, tracking_id=tracking_id)
    if not constant_time_compare(str(order.tracking_token), str(token)):
        return HttpResponseForbidden("Kuzatish havolasi yaroqsiz.")
    if order.status != "delivered":
        messages.error(request, "Sharh faqat buyurtma yetkazilgandan keyin qoldiriladi.")
        return redirect("atelier:order_track", tracking_id=tracking_id, token=token)
    if MijozSharhi.objects.filter(order=order).exists():
        messages.info(request, "Bu buyurtma uchun sharh allaqachon yuborilgan.")
        return redirect("atelier:order_track", tracking_id=tracking_id, token=token)
    form = MijozSharhiForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.order = order
        review.save()
        if order.chevar and order.chevar.user_id:
            Bildirishnoma.objects.create(
                user=order.chevar.user,
                title="Yangi mijoz sharhi",
                message="Sizning buyurtmangiz bo'yicha yangi sharh moderatsiyaga yuborildi.",
                url=reverse("atelier:chevar_kabinet"),
            )
        messages.success(request, "Rahmat! Sharhingiz administrator tekshiruvidan so'ng saytda ko'rinadi.")
    else:
        messages.error(request, "Baho va sharh matnini tekshiring.")
    return redirect("atelier:order_track", tracking_id=tracking_id, token=token)


STATUS_TRANSITIONS = {
    "new": {"confirmed", "cancelled"},
    "confirmed": {"sewing", "cancelled"},
    "sewing": {"ready", "cancelled"},
    "ready": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}


def order_track(request, tracking_id, token):
    order = get_object_or_404(Buyurtma, tracking_id=tracking_id)
    if not constant_time_compare(str(order.tracking_token), str(token)):
        return HttpResponseForbidden("Kuzatish havolasi yaroqsiz.")
    return render(
        request,
        "atelier/order_track.html",
        {
            "order": order,
            "history": order.tarix.all(),
            "can_cancel": order.status == "new",
            "token": token,
            "review_form": MijozSharhiForm() if order.status == "delivered" and not hasattr(order, "review") else None,
            "review_submitted": hasattr(order, "review"),
        },
    )


@require_POST
def order_cancel(request, tracking_id, token):
    order = get_object_or_404(Buyurtma, tracking_id=tracking_id)
    if not constant_time_compare(str(order.tracking_token), str(token)):
        return HttpResponseForbidden("Kuzatish havolasi yaroqsiz.")
    if order.status != "new":
        messages.error(request, "Faqat yangi buyurtmani bekor qilish mumkin.")
    else:
        order.status = "cancelled"
        order.save(update_fields=["status", "updated_at"])
        BuyurtmaTarixi.objects.create(buyurtma=order, status="cancelled", izoh="Mijoz tomonidan bekor qilindi")
        if order.chevar and order.chevar.user_id:
            Bildirishnoma.objects.create(
                user=order.chevar.user,
                title="Buyurtma bekor qilindi",
                message=f"{order.customer_name} buyurtmani bekor qildi.",
                url=reverse("atelier:chevar_kabinet"),
            )
        messages.success(request, "Buyurtma bekor qilindi.")
    return redirect("atelier:order_track", tracking_id=order.tracking_id, token=token)


@login_required
@require_POST
def order_update_status(request, pk):
    chevar = get_object_or_404(Chevar, user=request.user)
    order = get_object_or_404(chevar.buyurtmalar, pk=pk)
    new_status = request.POST.get("status", "")
    allowed = dict(BuyurtmaTarixi._meta.get_field("status").choices)
    if new_status == order.status:
        messages.info(request, "Buyurtma holati o'zgarmadi.")
    elif new_status not in allowed or new_status not in STATUS_TRANSITIONS.get(order.status, set()):
        messages.error(request, "Bu buyurtma uchun bunday holatga o'tish mumkin emas.")
    else:
        order.status = new_status
        order.save(update_fields=["status", "updated_at"])
        BuyurtmaTarixi.objects.create(buyurtma=order, status=new_status)
        messages.success(request, f"Buyurtma holati: {allowed[new_status]}.")
    return redirect("atelier:chevar_kabinet")


@login_required
@require_POST
def notification_read(request, pk):
    notification = get_object_or_404(Bildirishnoma, pk=pk, user=request.user)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    return redirect(notification.url or "atelier:chevar_kabinet")


def top_chevarlar(request):
    queryset = Chevar.objects.filter(is_active=True)
    return render(
        request,
        "atelier/top.html",
        {
            "tur": "chevar",
            "items": like_bilan(queryset, request, "chevar")[:10],
        },
    )


def top_koylaklar(request):
    queryset = Koylak.objects.select_related("chevar").filter(chevar__is_active=True)
    return render(
        request,
        "atelier/top.html",
        {
            "tur": "koylak",
            "items": like_bilan(queryset, request, "koylak")[:100],
        },
    )
