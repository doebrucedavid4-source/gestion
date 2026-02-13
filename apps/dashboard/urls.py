from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("dashboard/", views.staff_dashboard, name="dashboard"),
    path("adherents/", views.adherents_list, name="adherents_list"),
    path("adherents/nouveau/", views.adherent_create, name="adherent_create"),
    path("adherents/<int:adherent_id>/edit/", views.adherent_edit, name="adherent_edit"),
    path("adherents/<int:adherent_id>/password/", views.adherent_password, name="adherent_password"),
    path("emprunts/nouveau/", views.emprunt_nouveau, name="emprunt_nouveau"),
    path("retours/", views.retour_exemplaire, name="retour"),
    path("reservations/", views.reservations_list, name="reservations_list"),
    path("reservations/livre/<int:livre_id>/", views.reservations_livre_detail, name="reservations_livre_detail"),
    path("reservations/<int:reservation_id>/annuler/", views.reservation_annuler, name="reservation_annuler"),
    path("reservations/<int:reservation_id>/approuver/", views.reservation_approuver, name="reservation_approuver"),
    path(
        "reservations/<int:reservation_id>/forcer-expiration/",
        views.reservation_forcer_expiration,
        name="reservation_forcer_expiration",
    ),
    path("penalites/", views.penalites_list, name="penalites_list"),
    path("penalites/<int:penalite_id>/payer/", views.penalite_payer, name="penalite_payer"),
    path("notifications/", views.notifications_list, name="notifications_list"),
]
