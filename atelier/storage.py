import mimetypes
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class SupabaseStorage(Storage):
    def __init__(self, bucket=None, url=None, service_key=None):
        self.bucket = (bucket or getattr(settings, "SUPABASE_STORAGE_BUCKET", "media")).strip()
        self.url = (url or getattr(settings, "SUPABASE_URL", "")).rstrip("/")
        self.service_key = (service_key or getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")).strip()

    def _object_path(self, name: str) -> str:
        clean = name.lstrip("/").replace("\\", "/")
        return clean

    def _public_url(self, name: str) -> str:
        encoded = urllib.parse.quote(self._object_path(name), safe="/")
        return f"{self.url}/storage/v1/object/public/{self.bucket}/{encoded}"

    def _save(self, name, content):
        if not self.url or not self.service_key:
            raise RuntimeError("SUPABASE_URL yoki SUPABASE_SERVICE_ROLE_KEY sozlanmagan.")

        ext = os.path.splitext(name)[1].lower()
        object_name = self._object_path(name)
        if not os.path.basename(object_name):
            object_name = f"uploads/{uuid.uuid4().hex}{ext}"

        content.seek(0)
        data = content.read()
        content_type = (
            getattr(content, "content_type", None)
            or mimetypes.guess_type(object_name)[0]
            or "application/octet-stream"
        )

        encoded = urllib.parse.quote(object_name, safe="/")
        endpoint = f"{self.url}/storage/v1/object/{self.bucket}/{encoded}"

        req = urllib.request.Request(
            endpoint,
            data=data,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.service_key}",
                "apikey": self.service_key,
                "Content-Type": content_type,
                "x-upsert": "true",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30):
                pass
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Supabase upload xatosi ({exc.code}): {body}") from exc

        return object_name

    def _open(self, name, mode="rb"):
        req = urllib.request.Request(self._public_url(name), method="GET")
        with urllib.request.urlopen(req, timeout=30) as resp:
            return ContentFile(resp.read(), name=name)

    def exists(self, name):
        req = urllib.request.Request(self._public_url(name), method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status == 200
        except Exception:
            return False

    def url(self, name):
        if not name:
            return ""
        s = str(name).strip()
        if s.startswith(("http://", "https://")):
            return s
        if not self.url_base_check():
            return ""
        return self._public_url(s)

    def url_base_check(self):
        return bool(self.url and self.bucket)

    def delete(self, name):
        if not self.url or not self.service_key or not name:
            return
        encoded = urllib.parse.quote(self._object_path(name), safe="/")
        endpoint = f"{self.url}/storage/v1/object/{self.bucket}/{encoded}"
        req = urllib.request.Request(
            endpoint,
            method="DELETE",
            headers={
                "Authorization": f"Bearer {self.service_key}",
                "apikey": self.service_key,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=15):
                pass
        except Exception:
            pass
