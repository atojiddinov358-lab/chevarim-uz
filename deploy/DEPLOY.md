# CHEVARIM.UZ — serverga joylash (Ubuntu 22.04/24.04 VPS)

Domen: `chevarim.uz` (boshqa bo'lsa, hamma joyda almashtiring).

## 0. Oldindan
1. Domenni registratordan oling (`whois -h whois.cctld.uz chevarim.uz` — band emasligini tekshiring).
2. DNS: `A` yozuvi `chevarim.uz` -> VPS IP, `www` uchun ham `A` (yoki CNAME).
3. VPS'ga ssh orqali kiring.

## 1. Paketlar
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nginx certbot python3-certbot-nginx
```

## 2. Loyihani joylash (venv'siz zip)
```bash
sudo mkdir -p /var/www/chevarim /etc/chevarim
# zip'ni serverga yuklang (scp), keyin:
sudo unzip chevarim_uz_deploy.zip -d /var/www/chevarim/
# natija: /var/www/chevarim/chevarim_uz/manage.py
sudo python3 -m venv /var/www/chevarim/venv
sudo /var/www/chevarim/venv/bin/pip install -r /var/www/chevarim/chevarim_uz/requirements.txt
```

## 3. Rasmlar (media) doimiy papkada
```bash
sudo mkdir -p /var/www/chevarim/media
sudo cp -r /var/www/chevarim/chevarim_uz/media/. /var/www/chevarim/media/
```

## 4. Sozlamalar
```bash
sudo cp /var/www/chevarim/chevarim_uz/deploy/chevarim.env.example /etc/chevarim/chevarim.env
sudo nano /etc/chevarim/chevarim.env      # DJANGO_SECRET_KEY ni almashtiring!
python3 -c "import secrets; print(secrets.token_urlsafe(64))"   # kalit yaratish
sudo chown root:www-data /etc/chevarim/chevarim.env && sudo chmod 640 /etc/chevarim/chevarim.env
```
Hozircha `DJANGO_HTTPS=0` qoldiring.

## 5. Baza, static, ruxsatlar
```bash
cd /var/www/chevarim/chevarim_uz
set -a; source /etc/chevarim/chevarim.env; set +a
sudo -E /var/www/chevarim/venv/bin/python manage.py migrate
sudo -E /var/www/chevarim/venv/bin/python manage.py collectstatic --noinput
sudo -E /var/www/chevarim/venv/bin/python manage.py createsuperuser
sudo chown -R www-data:www-data /var/www/chevarim
```

## 6. Gunicorn (systemd)
```bash
sudo cp deploy/chevarim.service /etc/systemd/system/chevarim.service
sudo systemctl daemon-reload
sudo systemctl enable --now chevarim
sudo systemctl status chevarim
```

## 7. Nginx
```bash
sudo cp deploy/nginx-chevarim.conf /etc/nginx/sites-available/chevarim
sudo ln -s /etc/nginx/sites-available/chevarim /etc/nginx/sites-enabled/chevarim
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```
Brauzerda `http://chevarim.uz` ochilishini tekshiring.

## 8. HTTPS (Certbot)
```bash
sudo certbot --nginx -d chevarim.uz -d www.chevarim.uz
```
So'ng `/etc/chevarim/chevarim.env` da `DJANGO_HTTPS=1` qiling:
```bash
sudo nano /etc/chevarim/chevarim.env
sudo systemctl restart chevarim
```
`https://chevarim.uz` ni tekshiring (sayt, admin, rasm yuklash, buyurtma).

## 9. HSTS ni asta oshirish
`DJANGO_HSTS_SECONDS`: 300 -> (1 hafta barqaror) -> 2592000 -> (1 oy) -> 31536000.
`DJANGO_HSTS_SUBDOMAINS` va `DJANGO_HSTS_PRELOAD` ni faqat to'liq ishonch bo'lsa `1` qiling.

## Tekshiruv
```bash
set -a; source /etc/chevarim/chevarim.env; set +a
/var/www/chevarim/venv/bin/python manage.py check --deploy
sudo journalctl -u chevarim -n 50 --no-pager      # xatolar logi
```

## Zaxira (backup) — muntazam
- `/var/www/chevarim/media/` papkasi
- Baza: SQLite bo'lsa `chevarim_uz/db.sqlite3`; PostgreSQL bo'lsa `pg_dump`

## Muammo bo'lsa
- 400 Bad Request -> `DJANGO_ALLOWED_HOSTS` domenga mos emas.
- CSRF xatosi -> `DJANGO_CSRF_TRUSTED_ORIGINS` (https:// bilan) tekshiring.
- Cheksiz redirect -> `DJANGO_HTTPS=1` bo'lib, lekin HTTPS/sertifikat hali yo'q (yoki Nginx `X-Forwarded-Proto` yo'q).
- Rasm ko'rinmasa -> `MEDIA_ROOT`, Nginx `/media/` alias va papka ruxsatlarini (www-data) tekshiring.
