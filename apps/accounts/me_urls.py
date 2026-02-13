from django.urls import path

from . import views

app_name = "me"

urlpatterns = [
    path("", views.home_redirect, name="home"),
    path("me/", views.me_profile, name="profile"),
    path("me/emprunts/", views.me_emprunts, name="emprunts"),
    path("me/reservations/", views.me_reservations, name="reservations"),
    path("me/penalites/", views.me_penalites, name="penalites"),
    path("me/notifications/", views.me_notifications, name="notifications"),
]
