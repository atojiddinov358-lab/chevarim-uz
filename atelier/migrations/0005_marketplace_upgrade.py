import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def populate_tracking_tokens(apps, schema_editor):
    Buyurtma = apps.get_model("atelier", "Buyurtma")
    BuyurtmaTarixi = apps.get_model("atelier", "BuyurtmaTarixi")
    for order in Buyurtma.objects.all().iterator():
        order.tracking_id = uuid.uuid4()
        order.tracking_token = uuid.uuid4()
        order.save(update_fields=["tracking_id", "tracking_token"])
        BuyurtmaTarixi.objects.create(
            buyurtma_id=order.pk,
            status=order.status,
            izoh="Avvaldan mavjud buyurtma holati",
        )


class Migration(migrations.Migration):
    dependencies = [("atelier", "0004_chevarlike_koylaklike")]

    operations = [
        migrations.AddField(model_name="chevar", name="is_verified", field=models.BooleanField(default=False, verbose_name="Tasdiqlangan chevar")),
        migrations.AddField(model_name="chevar", name="verification_requested", field=models.BooleanField(default=False, verbose_name="Tasdiqlash so'ralgan")),
        migrations.AddField(model_name="chevar", name="telegram", field=models.CharField(blank=True, max_length=80, verbose_name="Telegram username")),
        migrations.AddField(model_name="chevar", name="whatsapp", field=models.CharField(blank=True, max_length=35, verbose_name="WhatsApp raqami")),
        migrations.AddField(model_name="chevar", name="instagram", field=models.CharField(blank=True, max_length=80, verbose_name="Instagram username")),
        migrations.AddField(model_name="chevar", name="working_hours", field=models.CharField(blank=True, max_length=120, verbose_name="Ish vaqti")),
        migrations.AlterField(model_name="buyurtma", name="status", field=models.CharField(choices=[("new", "Yangi"), ("confirmed", "Qabul qilindi"), ("sewing", "Tikilmoqda"), ("ready", "Tayyor"), ("delivered", "Yetkazildi"), ("cancelled", "Bekor qilindi")], default="new", max_length=20, verbose_name="Holati")),
        migrations.AddField(model_name="buyurtma", name="tracking_id", field=models.UUIDField(null=True, editable=False)),
        migrations.AddField(model_name="buyurtma", name="tracking_token", field=models.UUIDField(null=True, editable=False)),
        migrations.AddField(model_name="buyurtma", name="updated_at", field=models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqt")),
        migrations.CreateModel(name="BuyurtmaTarixi", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("status", models.CharField(choices=[("new", "Yangi"), ("confirmed", "Qabul qilindi"), ("sewing", "Tikilmoqda"), ("ready", "Tayyor"), ("delivered", "Yetkazildi"), ("cancelled", "Bekor qilindi")], max_length=20, verbose_name="Holati")), ("izoh", models.CharField(blank=True, max_length=240, verbose_name="Izoh")), ("created_at", models.DateTimeField(auto_now_add=True)), ("buyurtma", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="tarix", to="atelier.buyurtma"))], options={"verbose_name": "Buyurtma holati tarixi", "verbose_name_plural": "Buyurtma holati tarixi", "ordering": ["created_at", "id"]}),
        migrations.CreateModel(name="Bildirishnoma", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("title", models.CharField(max_length=160, verbose_name="Sarlavha")), ("message", models.CharField(max_length=300, verbose_name="Xabar")), ("url", models.CharField(blank=True, max_length=300, verbose_name="Havola")), ("is_read", models.BooleanField(default=False, verbose_name="O'qilgan")), ("created_at", models.DateTimeField(auto_now_add=True)), ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bildirishnomalar", to=settings.AUTH_USER_MODEL))], options={"verbose_name": "Bildirishnoma", "verbose_name_plural": "Bildirishnomalar", "ordering": ["-created_at"]}),
        migrations.RunPython(populate_tracking_tokens, migrations.RunPython.noop),
        migrations.AlterField(model_name="buyurtma", name="tracking_id", field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
        migrations.AlterField(model_name="buyurtma", name="tracking_token", field=models.UUIDField(default=uuid.uuid4, editable=False)),
        migrations.AddIndex(model_name="bildirishnoma", index=models.Index(fields=["user", "is_read", "-created_at"], name="bild_user_read_date")),
    ]
