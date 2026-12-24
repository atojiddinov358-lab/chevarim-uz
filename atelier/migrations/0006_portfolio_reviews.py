from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("atelier", "0005_marketplace_upgrade")]

    operations = [
        migrations.CreateModel(
            name="ChevarPortfolio",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("image", models.ImageField(upload_to="chevars/portfolio/", verbose_name="Ish namunasi")),
                ("caption", models.CharField(blank=True, max_length=180, verbose_name="Izoh")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("chevar", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="portfolio", to="atelier.chevar", verbose_name="Chevar")),
            ],
            options={"verbose_name": "Portfolio rasmi", "verbose_name_plural": "Portfolio rasmlari", "ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="MijozSharhi",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("rating", models.PositiveSmallIntegerField(choices=[(1, "1/5"), (2, "2/5"), (3, "3/5"), (4, "4/5"), (5, "5/5")], verbose_name="Baho")),
                ("text", models.TextField(max_length=1200, verbose_name="Fikr-mulohaza")),
                ("is_approved", models.BooleanField(default=False, verbose_name="Saytda ko'rsatish")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("order", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="review", to="atelier.buyurtma", verbose_name="Buyurtma")),
            ],
            options={"verbose_name": "Mijoz sharhi", "verbose_name_plural": "Mijoz sharhlari", "ordering": ["-created_at"]},
        ),
    ]
