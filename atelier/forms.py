from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import Buyurtma, Chevar, ChevarPortfolio, Koylak, MijozSharhi, VILOYAT_CHOICES

SPECIALTY_CHOICES = [
    ("Milliy va tantanali ko'ylaklar", "Milliy va tantanali ko'ylaklar"),
    ("Zamonaviy ayollar ko'ylagi", "Zamonaviy ayollar ko'ylagi"),
    ("Kelin va nikoh liboslari", "Kelin va nikoh liboslari"),
    ("Kundalik va ofis liboslari", "Kundalik va ofis liboslari"),
    ("Bolalar liboslari", "Bolalar liboslari"),
]


class TelInput(forms.TextInput):
    input_type = "tel"  # telefonda raqamli klaviatura va + chiqadi


def uz_phone(value):
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    if len(digits) == 9:
        digits = "998" + digits
    if len(digits) != 12 or not digits.startswith("998"):
        raise forms.ValidationError("Raqamni to'liq kiriting: +998 90 123 45 67")
    return f"+998 {digits[3:5]} {digits[5:8]} {digits[8:10]} {digits[10:]}"


class BuyurtmaForm(forms.ModelForm):
    class Meta:
        model = Buyurtma
        fields = ["customer_name", "phone", "region", "chevar", "koylak", "measurements_note"]
        widgets = {
            "customer_name": forms.TextInput(attrs={
                "class": "form-input",
                "placeholder": "Ismingiz",
                "required": True,
            }),
            "phone": TelInput(attrs={
                "class": "form-input",
                "placeholder": "+998 90 123 45 67",
                "required": True,
            }),
            "region": forms.Select(attrs={"class": "form-input"}),
            "chevar": forms.Select(attrs={"class": "form-input"}),
            "koylak": forms.Select(attrs={"class": "form-input"}),
            "measurements_note": forms.Textarea(attrs={
                "class": "form-input form-textarea",
                "rows": 3,
                "placeholder": "O'lcham va izoh...",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["chevar"].queryset = Chevar.objects.filter(is_active=True)
        self.fields["koylak"].queryset = Koylak.objects.filter(chevar__is_active=True).select_related("chevar")
        self.fields["chevar"].required = False
        self.fields["koylak"].required = False

    def clean(self):
        cleaned = super().clean()
        chevar, koylak = cleaned.get("chevar"), cleaned.get("koylak")
        if chevar and koylak and koylak.chevar_id != chevar.pk:
            self.add_error("koylak", "Tanlangan ko'ylak ushbu chevarga tegishli emas.")
        return cleaned

    def clean_phone(self):
        return uz_phone(self.cleaned_data.get("phone"))


class ChevarBolishForm(forms.Form):
    username = forms.CharField(
        label="Login (username)",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-input", "required": True}),
    )
    password = forms.CharField(
        label="Parol",
        widget=forms.PasswordInput(attrs={"class": "form-input", "required": True}),
    )
    name = forms.CharField(
        label="Chevar ismi",
        max_length=140,
        widget=forms.TextInput(attrs={"class": "form-input", "required": True}),
    )
    specialty = forms.ChoiceField(
        label="Yo'nalishi",
        choices=SPECIALTY_CHOICES,
        widget=forms.Select(attrs={"class": "form-input"}),
    )
    city = forms.ChoiceField(
        label="Viloyat / Hudud",
        choices=VILOYAT_CHOICES,
        widget=forms.Select(attrs={"class": "form-input"}),
    )
    experience_years = forms.IntegerField(
        label="Tajriba (yil)",
        min_value=0,
        max_value=60,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "form-input"}),
    )
    phone = forms.CharField(
        label="Telefon raqami",
        max_length=35,
        widget=TelInput(attrs={"class": "form-input", "placeholder": "+998 90 123 45 67", "required": True}),
    )
    bio = forms.CharField(
        label="Qisqacha ma'lumot",
        required=False,
        widget=forms.Textarea(attrs={"class": "form-input", "rows": 3}),
    )
    photo = forms.ImageField(
        label="Rasm",
        required=False,
        widget=forms.ClearableFileInput(attrs={"class": "form-input"}),
    )

    def clean_username(self):
        username = (self.cleaned_data.get("username") or "").strip().replace(" ", "_")
        if len(username) < 3:
            raise forms.ValidationError("Login kamida 3 ta belgidan iborat bo'lishi kerak.")
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Bu login allaqachon band.")
        return username

    def clean_password(self):
        password = self.cleaned_data.get("password") or ""
        if len(password) < 8:
            raise forms.ValidationError("Parol kamida 8 ta belgidan iborat bo'lishi kerak.")
        validate_password(password, user=User(username=self.cleaned_data.get("username", "")))
        return password

    def clean_phone(self):
        return uz_phone(self.cleaned_data.get("phone"))

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Profil rasmi 5 MB dan kichik bo'lishi kerak.")
        return photo


class ChevarProfilForm(forms.ModelForm):
    class Meta:
        model = Chevar
        fields = ["name", "specialty", "city", "experience_years", "phone", "bio", "photo", "telegram", "whatsapp", "instagram", "working_hours"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-input"}),
            "specialty": forms.Select(choices=SPECIALTY_CHOICES, attrs={"class": "form-input"}),
            "city": forms.Select(attrs={"class": "form-input"}),
            "experience_years": forms.NumberInput(attrs={"class": "form-input", "min": 0, "max": 60}),
            "phone": TelInput(attrs={"class": "form-input"}),
            "bio": forms.Textarea(attrs={"class": "form-input", "rows": 3}),
            "photo": forms.ClearableFileInput(attrs={"class": "form-input"}),
            "telegram": forms.TextInput(attrs={"class": "form-input", "placeholder": "username"}),
            "whatsapp": TelInput(attrs={"class": "form-input", "placeholder": "+998 90 123 45 67"}),
            "instagram": forms.TextInput(attrs={"class": "form-input", "placeholder": "username"}),
            "working_hours": forms.TextInput(attrs={"class": "form-input", "placeholder": "Du–Sh, 09:00–18:00"}),
        }

    def clean_phone(self):
        return uz_phone(self.cleaned_data.get("phone"))

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Profil rasmi 5 MB dan kichik bo'lishi kerak.")
        return photo


class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    widget = MultipleImageInput

    def clean(self, data, initial=None):
        if not data:
            if not self.required:
                return []
            raise forms.ValidationError("Kamida bitta rasm tanlang.")
        files = data if isinstance(data, (list, tuple)) else [data]
        if len(files) < 1:
            raise forms.ValidationError("Kamida bitta rasm tanlang.")
        if len(files) > 5:
            raise forms.ValidationError("Ko'pi bilan 5 ta rasm yuklash mumkin.")
        cleaned_files = [super(MultipleImageField, self).clean(item, initial) for item in files]
        for uploaded in cleaned_files:
            if uploaded.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Har bir rasm hajmi 5 MB dan oshmasligi kerak.")
        return cleaned_files


class KoylakQoshishForm(forms.ModelForm):
    photos = MultipleImageField(
        label="Ko'ylak rasmlari (1–5 ta)",
        required=True,
        help_text="1–5 ta rasm yuklang. Birinchi rasm asosiy rasm bo'ladi. Har biri 5 MB gacha.",
        widget=MultipleImageInput(attrs={"class": "form-input", "accept": "image/*", "multiple": True}),
    )

    class Meta:
        model = Koylak
        fields = ["title", "category", "description", "price", "estimated_days", "is_featured"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-input", "required": True}),
            "category": forms.Select(attrs={"class": "form-input"}),
            "description": forms.Textarea(attrs={"class": "form-input", "rows": 3, "required": True}),
            "price": forms.NumberInput(attrs={"class": "form-input", "min": 1000, "required": True}),
            "estimated_days": forms.NumberInput(attrs={"class": "form-input", "min": 1, "max": 120}),
            "is_featured": forms.CheckboxInput(attrs={"style": "width:auto; margin-left:8px;"}),
        }

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price < 1000:
            raise forms.ValidationError("Narx kamida 1 000 so'm bo'lishi kerak.")
        return price

    def clean_estimated_days(self):
        days = self.cleaned_data["estimated_days"]
        if not 1 <= days <= 120:
            raise forms.ValidationError("Tikish muddati 1–120 kun oralig'ida bo'lishi kerak.")
        return days


class KoylakTahrirlashForm(forms.ModelForm):
    photos = MultipleImageField(
        label="Yangi galereya rasmlari (ixtiyoriy, 1–5 ta)",
        required=False,
        widget=MultipleImageInput(attrs={"class": "form-input", "accept": "image/*", "multiple": True}),
    )

    class Meta:
        model = Koylak
        fields = ["title", "category", "description", "price", "estimated_days", "is_featured"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-input"}),
            "category": forms.Select(attrs={"class": "form-input"}),
            "description": forms.Textarea(attrs={"class": "form-input", "rows": 4}),
            "price": forms.NumberInput(attrs={"class": "form-input", "min": 1000}),
            "estimated_days": forms.NumberInput(attrs={"class": "form-input", "min": 1, "max": 120}),
            "is_featured": forms.CheckboxInput(attrs={"style": "width:auto"}),
        }

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price < 1000:
            raise forms.ValidationError("Narx kamida 1 000 so'm bo'lishi kerak.")
        return price

    def clean_estimated_days(self):
        days = self.cleaned_data["estimated_days"]
        if not 1 <= days <= 120:
            raise forms.ValidationError("Tikish muddati 1–120 kun oralig'ida bo'lishi kerak.")
        return days


class ChevarPortfolioForm(forms.ModelForm):
    class Meta:
        model = ChevarPortfolio
        fields = ["image", "caption"]
        widgets = {
            "image": forms.ClearableFileInput(attrs={"class": "form-input", "accept": "image/*"}),
            "caption": forms.TextInput(attrs={"class": "form-input", "placeholder": "Ish haqida qisqa izoh"}),
        }

    def clean_image(self):
        image = self.cleaned_data["image"]
        if image.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Rasm hajmi 5 MB dan oshmasligi kerak.")
        return image


class MijozSharhiForm(forms.ModelForm):
    class Meta:
        model = MijozSharhi
        fields = ["rating", "text"]
        widgets = {
            "rating": forms.Select(attrs={"class": "form-input"}),
            "text": forms.Textarea(attrs={"class": "form-input", "rows": 4, "maxlength": 1200, "placeholder": "Xizmat va tikuv sifati haqida fikringiz..."}),
        }


class AkkauntForm(forms.ModelForm):
    """Chevarning o'z akkaunti: login, ism, familiya va email."""

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email"]
        labels = {
            "username": "Login (username)",
            "first_name": "Ism",
            "last_name": "Familiya",
            "email": "Email (ixtiyoriy)",
        }
        help_texts = {"username": ""}
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-input", "autocomplete": "username"}),
            "first_name": forms.TextInput(attrs={"class": "form-input"}),
            "last_name": forms.TextInput(attrs={"class": "form-input"}),
            "email": forms.EmailInput(attrs={"class": "form-input"}),
        }

    def clean_username(self):
        username = (self.cleaned_data.get("username") or "").strip().replace(" ", "_")
        if len(username) < 3:
            raise forms.ValidationError("Login kamida 3 ta belgidan iborat bo'lishi kerak.")
        if User.objects.filter(username__iexact=username).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Bu login allaqachon band.")
        return username
