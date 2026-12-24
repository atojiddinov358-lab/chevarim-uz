import uuid
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Buyurtma, BuyurtmaTarixi, Chevar, Koylak, MijozSharhi


User = get_user_model()


class OrderWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tailor_a", password="StrongPass123!x")
        self.chevar = Chevar.objects.create(
            user=self.user, name="Test chevar", specialty="Milliy liboslar",
            city="Andijon viloyati", phone="+998 90 123 45 67",
        )
        self.koylak = Koylak.objects.create(
            chevar=self.chevar, title="Test ko'ylak", category="national",
            description="Sinov mahsuloti", price=250000, estimated_days=5,
        )
        self.order = Buyurtma.objects.create(
            customer_name="Test mijoz", phone="+998 90 222 33 44",
            region="Andijon viloyati", chevar=self.chevar, koylak=self.koylak,
        )
        BuyurtmaTarixi.objects.create(buyurtma=self.order, status="new")

    def test_tracking_link_requires_secret_token(self):
        url = reverse("atelier:order_track", args=[self.order.tracking_id, uuid.uuid4()])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_tracking_link_shows_status_with_valid_token(self):
        url = reverse("atelier:order_track", args=[self.order.tracking_id, self.order.tracking_token])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Buyurtma holati")

    def test_tailor_can_advance_only_allowed_status(self):
        self.client.login(username="tailor_a", password="StrongPass123!x")
        url = reverse("atelier:order_update_status", args=[self.order.pk])
        response = self.client.post(url, {"status": "confirmed"})
        self.assertRedirects(response, reverse("atelier:chevar_kabinet"))
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "confirmed")
        self.assertTrue(BuyurtmaTarixi.objects.filter(buyurtma=self.order, status="confirmed").exists())

    def test_tailor_cannot_skip_order_states(self):
        self.client.login(username="tailor_a", password="StrongPass123!x")
        url = reverse("atelier:order_update_status", args=[self.order.pk])
        self.client.post(url, {"status": "delivered"})
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "new")

    def test_delivered_order_tracking_displays_review_form(self):
        self.order.status = "delivered"
        self.order.save(update_fields=["status", "updated_at"])
        url = reverse("atelier:order_track", args=[self.order.tracking_id, self.order.tracking_token])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Buyurtma haqida fikringiz")

    def test_product_detail_shows_only_approved_reviews(self):
        self.order.status = "delivered"
        self.order.save(update_fields=["status", "updated_at"])
        MijozSharhi.objects.create(order=self.order, rating=5, text="Tasdiqlangan sharh", is_approved=True)
        url = reverse("atelier:koylak_detail", args=[self.koylak.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tasdiqlangan sharh")

    def test_only_order_token_can_submit_delivered_review(self):
        self.order.status = "delivered"
        self.order.save(update_fields=["status", "updated_at"])
        url = reverse("atelier:review_submit", args=[self.order.tracking_id, self.order.tracking_token])
        response = self.client.post(url, {"rating": 5, "text": "Juda yaxshi tikilgan."})
        self.assertRedirects(response, reverse("atelier:order_track", args=[self.order.tracking_id, self.order.tracking_token]))
        review = MijozSharhi.objects.get(order=self.order)
        self.assertEqual(review.rating, 5)
        self.assertFalse(review.is_approved)

    def test_order_submission_creates_tracking_history(self):
        response = self.client.post(reverse("atelier:buyurtma"), {
            "customer_name": "Yangi mijoz",
            "phone": "+998 90 555 66 77",
            "region": "Andijon viloyati",
            "chevar": str(self.chevar.pk),
            "koylak": "",
            "measurements_note": "QA test",
        })
        self.assertEqual(response.status_code, 302)
        order = Buyurtma.objects.get(customer_name="Yangi mijoz")
        self.assertTrue(order.tracking_id)
        self.assertTrue(order.tracking_token)
        self.assertTrue(BuyurtmaTarixi.objects.filter(buyurtma=order, status="new").exists())
        self.assertIn(str(order.tracking_id), response["Location"])

    def test_new_order_cannot_be_reviewed(self):
        url = reverse("atelier:review_submit", args=[self.order.tracking_id, self.order.tracking_token])
        self.client.post(url, {"rating": 5, "text": "Juda yaxshi."})
        self.assertFalse(MijozSharhi.objects.filter(order=self.order).exists())

    def test_other_user_cannot_update_this_tailors_order(self):
        other = User.objects.create_user(username="tailor_b", password="StrongPass123!x")
        self.client.login(username="tailor_b", password="StrongPass123!x")
        url = reverse("atelier:order_update_status", args=[self.order.pk])
        response = self.client.post(url, {"status": "confirmed"})
        self.assertEqual(response.status_code, 404)


class AccountPageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tailor_x", password="StrongPass123!x", first_name="Eski")
        self.chevar = Chevar.objects.create(
            user=self.user, name="Eski", specialty="Milliy liboslar",
            city="Andijon viloyati", phone="+998 90 123 45 67",
        )
        self.client.login(username="tailor_x", password="StrongPass123!x")

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("atelier:chevar_akkaunt"))
        self.assertEqual(response.status_code, 302)

    def test_page_opens(self):
        response = self.client.get(reverse("atelier:chevar_akkaunt"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mening akkauntim")

    def test_update_username_and_name(self):
        response = self.client.post(reverse("atelier:chevar_akkaunt"), {
            "action": "update_account", "username": "yangi_login",
            "first_name": "Yangi", "last_name": "Ism", "email": "",
        })
        self.assertRedirects(response, reverse("atelier:chevar_akkaunt"))
        self.user.refresh_from_db()
        self.chevar.refresh_from_db()
        self.assertEqual(self.user.username, "yangi_login")
        self.assertEqual(self.chevar.name, "Yangi Ism")

    def test_username_taken_rejected(self):
        User.objects.create_user(username="band_login", password="StrongPass123!x")
        self.client.post(reverse("atelier:chevar_akkaunt"), {
            "action": "update_account", "username": "band_login",
            "first_name": "A", "last_name": "B", "email": "",
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "tailor_x")

    def test_change_password_keeps_session(self):
        response = self.client.post(reverse("atelier:chevar_akkaunt"), {
            "action": "change_password", "old_password": "StrongPass123!x",
            "new_password1": "BoshqaParol456!y", "new_password2": "BoshqaParol456!y",
        })
        self.assertRedirects(response, reverse("atelier:chevar_akkaunt"))
        self.assertEqual(self.client.get(reverse("atelier:chevar_akkaunt")).status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("BoshqaParol456!y"))

    def test_profile_form_lives_on_account_page_not_cabinet(self):
        self.assertContains(self.client.get(reverse("atelier:chevar_akkaunt")), "Chevar profilini tahrirlash")
        self.assertNotContains(self.client.get(reverse("atelier:chevar_kabinet")), "Chevar profilini tahrirlash")

    def test_profile_update_from_account_page(self):
        response = self.client.post(reverse("atelier:chevar_akkaunt"), {
            "action": "update_profile", "name": "Yangi nom", "specialty": "Bolalar liboslari",
            "city": "Andijon viloyati", "experience_years": 7, "phone": "+998 94 060 34 11",
            "bio": "", "telegram": "", "whatsapp": "", "instagram": "", "working_hours": "",
        })
        self.assertRedirects(response, reverse("atelier:chevar_akkaunt"))
        self.chevar.refresh_from_db()
        self.assertEqual(self.chevar.name, "Yangi nom")
        self.assertEqual(self.chevar.experience_years, 7)

    def test_admin_button_only_for_staff(self):
        self.assertNotContains(self.client.get(reverse("atelier:home")), "Admin panel")
        self.user.is_staff = True
        self.user.save()
        self.assertContains(self.client.get(reverse("atelier:home")), "Admin panel")


class MediaServingTests(TestCase):
    def test_uploaded_photo_url_opens_without_debug(self):
        from django.conf import settings
        from pathlib import Path
        folder = Path(settings.MEDIA_ROOT) / "chevars"
        folder.mkdir(parents=True, exist_ok=True)
        test_file = folder / "_media_test.txt"
        test_file.write_bytes(b"ok")
        try:
            response = self.client.get("/media/chevars/_media_test.txt")
            self.assertEqual(response.status_code, 200)
        finally:
            test_file.unlink()
