import uuid

from django.conf import settings
from django.db import models

VILOYAT_CHOICES = [
    ("Toshkent shahri", "Toshkent shahri"),
    ("Toshkent viloyati", "Toshkent viloyati"),
    ("Andijon viloyati", "Andijon viloyati"),
    ("Farg'ona viloyati", "Farg'ona viloyati"),
    ("Namangan viloyati", "Namangan viloyati"),
    ("Samarqand viloyati", "Samarqand viloyati"),
    ("Buxoro viloyati", "Buxoro viloyati"),
    ("Xorazm viloyati", "Xorazm viloyati"),
    ("Qashqadaryo viloyati", "Qashqadaryo viloyati"),
    ("Surxondaryo viloyati", "Surxondaryo viloyati"),
    ("Navoiy viloyati", "Navoiy viloyati"),
    ("Jizzax viloyati", "Jizzax viloyati"),
    ("Sirdaryo viloyati", "Sirdaryo viloyati"),
    ("Qoraqalpog'iston Respublikasi", "Qoraqalpog'iston Respublikasi"),
]


class Chevar(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="chevar_profile",
        verbose_name="Foydalanuvchi akkaunti",
    )
    name = models.CharField("Chevar ismi", max_length=140)
    specialty = models.CharField("Yo'nalishi", max_length=160)
    city = models.CharField(
        "Viloyat / Hudud",
        max_length=100,
        choices=VILOYAT_CHOICES,
        default="Toshkent shahri",
    )
    experience_years = models.PositiveIntegerField("Tajriba (yil)", default=3)
    phone = models.CharField("Telefon raqami", max_length=35)
    bio = models.TextField("Qisqacha ma'lumot", blank=True)
    photo = models.ImageField("Rasm", upload_to="chevars/", blank=True, null=True)
    is_active = models.BooleanField("Faol", default=True)
    is_verified = models.BooleanField("Tasdiqlangan chevar", default=False)
    verification_requested = models.BooleanField("Tasdiqlash so'ralgan", default=False)
    telegram = models.CharField("Telegram username", max_length=80, blank=True)
    whatsapp = models.CharField("WhatsApp raqami", max_length=35, blank=True)
    instagram = models.CharField("Instagram username", max_length=80, blank=True)
    working_hours = models.CharField("Ish vaqti", max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Chevar"
        verbose_name_plural = "Chevarlar"
        ordering = ["-experience_years", "name"]

    def __str__(self):
        return f"{self.name} ({self.city})"


class Koylak(models.Model):
    CATEGORY_CHOICES = [
        ("national", "Milliy ko'ylak"),
        ("modern", "Zamonaviy ko'ylak"),
        ("evening", "Kechki / Tantanali"),
        ("everyday", "Kundalik ko'ylak"),
    ]

    chevar = models.ForeignKey(
        Chevar,
        on_delete=models.CASCADE,
        related_name="koylaks",
        verbose_name="Chevar",
    )
    title = models.CharField("Ko'ylak nomi", max_length=160)
    category = models.CharField("Turi", max_length=30, choices=CATEGORY_CHOICES, default="modern")
    description = models.TextField("Tavsif")
    price = models.DecimalField("Narxi (so'm)", max_digits=12, decimal_places=0)
    estimated_days = models.PositiveIntegerField("Tikish muddati (kun)", default=5)
    image = models.ImageField("Ko'ylak rasmi", upload_to="garments/", blank=True, null=True)
    is_featured = models.BooleanField("Bosh sahifada ko'rsatish", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Tikilgan ko'ylak"
        verbose_name_plural = "Tikilgan ko'ylaklar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} — {self.price} so'm"


class KoylakRasm(models.Model):
    koylak = models.ForeignKey(
        Koylak, on_delete=models.CASCADE, related_name="rasmlar", verbose_name="Ko'ylak"
    )
    image = models.ImageField("Qo'shimcha rasm", upload_to="garments/gallery/")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Ko'ylak rasmi"
        verbose_name_plural = "Ko'ylak rasmlari"
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.koylak.title} — rasm {self.pk}"


class Buyurtma(models.Model):
    STATUS_CHOICES = [
        ("new", "Yangi"),
        ("confirmed", "Qabul qilindi"),
        ("sewing", "Tikilmoqda"),
        ("ready", "Tayyor"),
        ("delivered", "Yetkazildi"),
        ("cancelled", "Bekor qilindi"),
    ]

    customer_name = models.CharField("Mijoz ismi", max_length=120)
    phone = models.CharField("Telefon raqami", max_length=35)
    region = models.CharField(
        "Viloyatingiz",
        max_length=100,
        choices=VILOYAT_CHOICES,
        default="Toshkent shahri",
    )
    chevar = models.ForeignKey(
        Chevar,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="buyurtmalar",
        verbose_name="Tanlangan chevar",
    )
    koylak = models.ForeignKey(
        Koylak,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="buyurtmalar",
        verbose_name="Tanlangan ko'ylak",
    )
    measurements_note = models.TextField("O'lchamlar va buyurtma izohi", blank=True)
    status = models.CharField("Holati", max_length=20, choices=STATUS_CHOICES, default="new")
    tracking_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    tracking_token = models.UUIDField(default=uuid.uuid4, editable=False)
    updated_at = models.DateTimeField("Yangilangan vaqt", auto_now=True)
    created_at = models.DateTimeField("Yaratilgan vaqt", auto_now_add=True)

    class Meta:
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.customer_name} ({self.region} · {self.phone})"


class KoylakLike(models.Model):
    koylak = models.ForeignKey(Koylak, on_delete=models.CASCADE, related_name="likes", verbose_name="Ko'ylak")
    session_key = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Ko'ylak like"
        verbose_name_plural = "Ko'ylak likelari"
        constraints = [models.UniqueConstraint(fields=["koylak", "session_key"], name="bitta_koylak_like")]


class ChevarLike(models.Model):
    chevar = models.ForeignKey(Chevar, on_delete=models.CASCADE, related_name="likes", verbose_name="Chevar")
    session_key = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Chevar like"
        verbose_name_plural = "Chevar likelari"
        constraints = [models.UniqueConstraint(fields=["chevar", "session_key"], name="bitta_chevar_like")]


class BuyurtmaTarixi(models.Model):
    buyurtma = models.ForeignKey(Buyurtma, on_delete=models.CASCADE, related_name="tarix")
    status = models.CharField("Holati", max_length=20, choices=Buyurtma.STATUS_CHOICES)
    izoh = models.CharField("Izoh", max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Buyurtma holati tarixi"
        verbose_name_plural = "Buyurtma holati tarixi"
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.buyurtma.tracking_id} — {self.get_status_display()}"


class Bildirishnoma(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bildirishnomalar")
    title = models.CharField("Sarlavha", max_length=160)
    message = models.CharField("Xabar", max_length=300)
    url = models.CharField("Havola", max_length=300, blank=True)
    is_read = models.BooleanField("O'qilgan", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Bildirishnoma"
        verbose_name_plural = "Bildirishnomalar"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "is_read", "-created_at"], name="bild_user_read_date")]

    def __str__(self):
        return self.title


class ChevarPortfolio(models.Model):
    chevar = models.ForeignKey(Chevar, on_delete=models.CASCADE, related_name="portfolio", verbose_name="Chevar")
    image = models.ImageField("Ish namunasi", upload_to="chevars/portfolio/")
    caption = models.CharField("Izoh", max_length=180, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Portfolio rasmi"
        verbose_name_plural = "Portfolio rasmlari"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.chevar.name} — portfolio {self.pk}"


class MijozSharhi(models.Model):
    order = models.OneToOneField(Buyurtma, on_delete=models.CASCADE, related_name="review", verbose_name="Buyurtma")
    rating = models.PositiveSmallIntegerField("Baho", choices=[(i, f"{i}/5") for i in range(1, 6)])
    text = models.TextField("Fikr-mulohaza", max_length=1200)
    is_approved = models.BooleanField("Saytda ko'rsatish", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Mijoz sharhi"
        verbose_name_plural = "Mijoz sharhlari"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.rating}/5 — {self.order.customer_name}"
