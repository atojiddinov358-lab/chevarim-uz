from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("atelier", "0002_buyurtma_region_alter_chevar_city")]

    operations = [
        migrations.CreateModel(
            name="KoylakRasm",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("image", models.ImageField(upload_to="garments/gallery/", verbose_name="Qo'shimcha rasm")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("koylak", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="rasmlar", to="atelier.koylak", verbose_name="Ko'ylak")),
            ],
            options={"verbose_name": "Ko'ylak rasmi", "verbose_name_plural": "Ko'ylak rasmlari", "ordering": ["created_at", "id"]},
        ),
    ]
