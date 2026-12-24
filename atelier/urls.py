from django.urls import path
from . import views

app_name = "atelier"

urlpatterns = [
    path("", views.home, name="home"),
    path("koylaklar/", views.koylaklar_list, name="koylaklar"),
    path("koylak/<int:pk>/", views.koylak_detail, name="koylak_detail"),
    path("chevarlar/", views.chevarlar_list, name="chevarlar"),
    path("saralanganlar/", views.favorites, name="favorites"),
    path("top-chevarlar/", views.top_chevarlar, name="top_chevarlar"),
    path("top-koylaklar/", views.top_koylaklar, name="top_koylaklar"),
    path("like/<str:tur>/<int:pk>/", views.like_bosish, name="like"),
    path("buyurtma/", views.buyurtma_page, name="buyurtma"),
    path("chevar-bol/", views.chevar_bol, name="chevar_bol"),
    path("chevar-kirish/", views.chevar_kirish, name="chevar_kirish"),
    path("chevar-chiqish/", views.chevar_chiqish, name="chevar_chiqish"),
    path("chevar-kabinet/", views.chevar_kabinet, name="chevar_kabinet"),
    path("chevar-kabinet/akkaunt/", views.chevar_akkaunt, name="chevar_akkaunt"),
    path("chevar-kabinet/koylak/<int:pk>/tahrirlash/", views.koylak_tahrirlash, name="koylak_tahrirlash"),
    path("chevar-kabinet/koylak/<int:pk>/ochirish/", views.koylak_ochirish, name="koylak_ochirish"),
    path("chevar-kabinet/buyurtma/<int:pk>/holat/", views.order_update_status, name="order_update_status"),
    path("chevar-kabinet/bildirishnoma/<int:pk>/oqildi/", views.notification_read, name="notification_read"),
    path("buyurtma/kuzatish/<uuid:tracking_id>/<uuid:token>/", views.order_track, name="order_track"),
    path("buyurtma/kuzatish/<uuid:tracking_id>/<uuid:token>/bekor/", views.order_cancel, name="order_cancel"),
    path("buyurtma/kuzatish/<uuid:tracking_id>/<uuid:token>/sharh/", views.review_submit, name="review_submit"),
]
