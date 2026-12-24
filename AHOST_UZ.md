# CHEVARLAR.UZ — ahost.uz ga joylash

Paket tayyor: `venv`, kesh va maxfiy `.env` olib tashlangan, `staticfiles` oldindan yig'ilgan,
`passenger_wsgi.py` va `.env.ahost.example` qo'shilgan. Testlar (19 ta) o'tgan.

**Talab:** Python 3.10 yoki yangi (Django 5.1 shuni talab qiladi). Hosting Python ilovani qo'llab-quvvatlashi shart.

---
## A) Hosting cPanel'da "Setup Python App" bo'lsa (eng oson)

1. cPanel -> **File Manager**: `public_html` dan TASHQARIDA, masalan `/home/USER/chevarim` papka oching.
   Zip ichidagi hamma narsani (manage.py turgan papka mazmunini) shu yerga yuklab, Extract qiling.
2. `.env.ahost.example` ni `.env` deb nomlang va ichini to'ldiring:
   - `DJANGO_SECRET_KEY` — uzun tasodifiy kalit
   - `DOMAIN`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` — o'z domeningiz
   - `DJANGO_HTTPS=0` (SSL yoqilgach 1 qilasiz)
3. cPanel -> **Setup Python App** -> Create Application:
   - Python version: 3.10+ (eng yangisi)
   - Application root: `chevarim`
   - Application URL: domeningiz
   - Startup file: `passenger_wsgi.py`, Entry point: `application`
4. Ilova sahifasida "Run Pip Install" yoki terminalda:
   ```bash
   source /home/USER/virtualenv/chevarim/3.x/bin/activate
   cd ~/chevarim
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser     # yangi admin yarating
   ```
5. **Restart** bosing. Saytni oching.
6. cPanel -> **SSL/TLS Status** -> AutoSSL/Let's Encrypt yoqing. `https://` ishlagach `.env` da
   `DJANGO_HTTPS=1` qiling va Restart qiling.

Agar `DJANGO_HTTPS=1` dan keyin "redirect loop" bo'lsa: hosting `X-Forwarded-Proto` yubormayapti.
`DJANGO_HTTPS=0` ga qaytaring va HTTPS yo'naltirishni `deploy/htaccess-public_html.txt` orqali qiling.

---
## B) Hosting VPS bo'lsa

`deploy/DEPLOY.md` ga qarang (Gunicorn + systemd + Nginx + Certbot, hammasi tayyor).

---
## Domen (.uz) sozlamasi
- Domen ahost.uz'da olingan bo'lsa, DNS ni ular panelida bog'laydilar; tashqarida olingan bo'lsa,
  ahost bergan **nameserver** yoki **A record (IP)** ni registratorda kiriting.
- `@` va `www` ikkalasi ham yo'naltirilsin. Tarqalishi 5 daqiqadan 24 soatgacha.
- DNS tarqalguncha sinash uchun vaqtincha `.env` ga hosting bergan vaqtinchalik manzilni
  `DJANGO_ALLOWED_HOSTS` ga qo'shing.

## Muhim xavfsizlik
- `db.sqlite3` da hozirgi demo ma'lumotlar va lokal admin bor. Joylagach **yangi superuser yarating**
  va eskisining parolini almashtiring (admin panelda Users).
- `.env` va `db.sqlite3` ni `public_html` ichiga qo'ymang.
- Rasmlar `media/` papkasida; zaxira nusxa olib turing (`deploy/backup_chevarim.sh`).
