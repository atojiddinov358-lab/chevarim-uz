# CHEVARLAR.UZ — O'zbek hunarmandchiligi va zamonaviy moda

Django asosidagi chevarlar va tikilgan liboslar marketplace'i. Mavjud loyiha, URL'lar, modellarning asosiy qismi va mavjud SQLite ma'lumotlari saqlangan.

## Hozirgi funksiyalar

- Ko'ylaklar katalogi: matnli qidiruv, viloyat/tur/narx/verified filtrlari, saralash va sahifalash.
- Cookie orqali bir yilgacha saqlanadigan sevimli mahsulot va chevarlar sahifasi.
- Ko'ylak sahifasi: asosiy rasm, qo'shimcha rasmlar galereyasi va lightbox.
- Chevarlar katalogi, profil ma'lumotlari, aloqa havolalari va administrator tasdiqlaydigan verified badge.
- Chevar kabineti: mahsulot qo'shish (1–5 rasm), tahrirlash, o'chirish va profilni yangilash.
- Buyurtma yuborish, maxfiy tokenli kuzatish havolasi, holat tarixi va yangi buyurtma bildirishnomasi.
- Chevar buyurtmalarni qabul qilish, tikish, tayyorlash, yetkazish yoki ruxsat etilgan bosqichda bekor qilish holatlariga o'tkazishi mumkin.
- Portfolio galereyasi, yetkazilgan buyurtma tokeni bilan mijoz sharhi va admin moderatsiyasi.
- Django admin orqali mahsulotlar, chevarlar, buyurtmalar, tekshiruv, sharhlar va bildirishnomalarni boshqarish.
- SEO uchun meta/OG teglar, canonical, sitemap.xml va robots.txt.
- Production uchun PostgreSQL, Gunicorn va WhiteNoise konfiguratsiyasi.

## Lokal ishga tushirish (Ubuntu/Linux)

```bash
cd chevarim_uz
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py runserver
```

Brauzer: `http://127.0.0.1:8000/`

Admin yaratish:

```bash
python manage.py createsuperuser
```

> `db.sqlite3` ichida yuklangan loyiha ma'lumotlari bo'lishi mumkin. Uni o'chirmang yoki `flush` ishlatmang. Mavjud SQLite bazasini production PostgreSQL'ga ko'chirish kerak bo'lsa, avval alohida backup oling va ma'lumotlarni eksport/import qiling.

## Production muhit o'zgaruvchilari

Serverda quyidagilarni environment orqali kiriting:

- `DJANGO_DEBUG=0`
- `DJANGO_SECRET_KEY` — kuchli, maxfiy, tasodifiy qiymat
- `DOMAIN=chevarlar.uz`
- `DJANGO_ALLOWED_HOSTS=chevarlar.uz,www.chevarlar.uz`
- `DJANGO_CSRF_TRUSTED_ORIGINS=https://chevarlar.uz,https://www.chevarlar.uz`
- `DJANGO_HTTPS=1` (reverse proxy HTTPS'ni to'g'ri uzatayotgan bo'lsa)
- `DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME`
- `MEDIA_ROOT=/var/www/chevarim/media` (doimiy diskdagi katalog)

Production deploy:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn chevarim_uz.wsgi:application --bind 127.0.0.1:8000 --workers 2 --timeout 120
```

Nginx va systemd namunalari `deploy/` papkasida berilgan. Nginx yoki boshqa reverse proxy orqali HTTPS sertifikat bilan ulash tavsiya qilinadi. `media/` katalogi doimiy diskda saqlanishi va muntazam backup qilinishi shart. WhiteNoise faqat static fayllarni tarqatadi; foydalanuvchi yuklagan media fayllari uchun Nginx yoki persistent media storage sozlang.

## `.uz` domenni ulash

1. `chevarlar.uz` domenini akkreditatsiyalangan registratordan oling.
2. Hosting/VPS provayderi bergan IP manzilga DNS `A` yozuvini, `www` uchun `CNAME` yoki mos `A` yozuvini kiriting.
3. Serverda Nginx reverse proxy va HTTPS sertifikatini sozlang.
4. Yuqoridagi production environment qiymatlarini o'rnating.
5. PostgreSQL bazani yarating, migratsiyalarni bajaring va media fayllarni doimiy storage'ga ko'chiring.
6. Domen DNS tarqalishini kutib, HTTPS, admin, rasmlar va buyurtma oqimini tekshiring.

Domen sotib olinmagan yoki hostingga deploy qilinmagan. Ushbu repository deploy uchun tayyorlash konfiguratsiyasini beradi, lekin real domen/hosting ulanishi provayder hisoblari va DNS ruxsatlarini talab qiladi.

## Muhim eslatmalar

- `.secret_key` va `.env` repository'ga joylanmasin. Production'da `DJANGO_SECRET_KEY` majburiy.
- SQLite — lokal development uchun; production'da PostgreSQL tavsiya etiladi.
- Buyurtma kuzatish havolasidagi token maxfiy hisoblanadi. Mijozga yuborilgan havolani boshqalarga ulashmang.
- Telegram bot, SMS/email yuborish va tashqi to'lov provayderi credential talab qiladi; ular bu build'da ulanmagan.
- Mijoz akkaunti, xarid tasdiqlangan review tizimi va ichki chat hali to'liq joriy qilinmagan; mavjud funksiyalar haqida noto'g'ri va'da berilmaydi.

## Tekshiruv

Tekshiruv natijalari `TEST_REPORT.md` faylida qayd etilgan.

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

## Telefondan sinash (LAN)

```bash
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

Telefon va kompyuter bitta Wi-Fi'da bo'lsin, telefonda `http://<kompyuter-IP>:8000/` ni oching (IP: `hostname -I`).
Yuklangan rasmlar (`/media/`) endi `DEBUG=0` bo'lganda ham Django orqali beriladi. Serverda nginx `/media/` ni o'zi bersa, `SERVE_MEDIA=0` qo'ying.
