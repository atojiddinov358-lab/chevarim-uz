from django.apps import AppConfig


def _patch_psycopg_server_cursors():
    try:
        import psycopg

        if not getattr(psycopg.Connection, "_chevarim_cursor_patched", False):
            _orig_cursor = psycopg.Connection.cursor

            def _cursor(self, *args, **kwargs):
                kwargs.pop("name", None)
                return _orig_cursor(self, *args, name="", **kwargs)

            psycopg.Connection.cursor = _cursor
            psycopg.Connection._chevarim_cursor_patched = True
    except Exception:
        pass


class AtelierConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "atelier"

    def ready(self):
        _patch_psycopg_server_cursors()
