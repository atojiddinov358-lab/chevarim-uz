"""Supabase Storage uchun Django fayl ombori.

Django ImageField'lari shu klass orqali o'zi ishlaydi, shuning uchun
views.py ichida alohida yuklash kodi kerak emas.
"""
import mimetypes
import os
import posixpath
import urllib.error
import urllib.parse
import urllib.request
import uuid

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

mimetypes.add_type("image/avif", ".avif")
mimetypes.add_type("image/webp", ".webp")


@deconstructible
class SupabaseStorage(Storage):
    def __init__(self):
        # Diqqat: atribut nomi "url" bo'lmasligi kerak, aks holda url() metodi yo'qoladi.
        self.base_url = settings.SUPABASE_URL.rstrip("/")
        self.key = settings.SUPABASE_SERVICE_ROLE_KEY
        self.bucket = settings.SUPABASE_STORAGE_BUCKET

    def _endpoint(self, name, public=False):
        prefix = "public/" if public else ""
        path = urllib.parse.quote(name.lstrip("/"), safe="/")
        return f"{self.base_url}/storage/v1/object/{prefix}{self.bucket}/{path}"

    def _request(self, url, method, data=None, content_type=None):
        headers = {"Authorization": f"Bearer {self.key}", "apikey": self.key}
        if content_type:
            headers["Content-Type"] = content_type
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        return urllib.request.urlopen(req, timeout=20)

    def get_available_name(self, name, max_length=None):
        # Qisqa va takrorlanmas nom: ImageField (100 belgi) ga sig'adi.
        folder, filename = posixpath.split(name.replace("\\", "/"))
        ext = os.path.splitext(filename)[1].lower()
        return posixpath.join(folder, f"{uuid.uuid4().hex[:20]}{ext}")

    def _save(self, name, content):
        if not self.base_url or not self.key:
            raise RuntimeError("SUPABASE_URL yoki SUPABASE_SERVICE_ROLE_KEY sozlanmagan.")
        content.seek(0)
        content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
        try:
            with self._request(self._endpoint(name), "POST", content.read(), content_type):
                pass
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Supabase upload xatosi ({exc.code}): {body}") from exc
        return name

    def url(self, name):
        if not name:
            return ""
        if name.startswith(("http://", "https://")):
            return name  # bazada avval to'liq havola saqlangan yozuvlar
        return self._endpoint(name, public=True)

    def _open(self, name, mode="rb"):
        with urllib.request.urlopen(self.url(name), timeout=20) as response:
            return ContentFile(response.read(), name=name)

    def exists(self, name):
        return False  # nomlar uuid asosida, to'qnashuv bo'lmaydi

    def delete(self, name):
        if not name or name.startswith(("http://", "https://")):
            return
        try:
            with self._request(self._endpoint(name), "DELETE"):
                pass
        except urllib.error.URLError:
            pass
