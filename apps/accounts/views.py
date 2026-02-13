from __future__ import annotations

from collections import defaultdict

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import redirect, render

from apps.circulation.models import Emprunt, Penalite, Reservation
from .models import Notification

from .forms import ProfilePhotoForm, RegisterForm


def home_redirect(request):
    if request.user.is_authenticated:
        return redirect("catalog:livre_list")
    return redirect("accounts:login")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("me:profile")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Compte créé avec succès.")
            return redirect("me:profile")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


@login_required
def me_profile(request):
    if request.method == "POST":
        form = ProfilePhotoForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Photo de profil mise à jour.")
            return redirect("me:profile")
    else:
        form = ProfilePhotoForm(instance=request.user)

    emprunts_actifs = Emprunt.objects.filter(adherent=request.user, date_retour_effective__isnull=True).count()
    reservations_actives = Reservation.objects.filter(
        adherent=request.user, statut__in=[Reservation.Statut.EN_ATTENTE, Reservation.Statut.PRETE_A_RETIRER]
    ).count()
    penalites_impayees = Penalite.objects.filter(adherent=request.user, statut=Penalite.Statut.IMPAYEE).count()
    return render(
        request,
        "accounts/me_profile.html",
        {
            "emprunts_actifs": emprunts_actifs,
            "reservations_actives": reservations_actives,
            "penalites_impayees": penalites_impayees,
            "photo_form": form,
        },
    )


@login_required
def me_emprunts(request):
    emprunts_actifs = (
        Emprunt.objects.select_related("exemplaire__livre")
        .filter(adherent=request.user, date_retour_effective__isnull=True)
        .order_by("date_retour_prevue", "id")
    )
    historique = (
        Emprunt.objects.select_related("exemplaire__livre")
        .filter(adherent=request.user, date_retour_effective__isnull=False)
        .order_by("-date_retour_effective", "-id")[:50]
    )
    return render(request, "accounts/me_emprunts.html", {"emprunts_actifs": emprunts_actifs, "historique": historique})


@login_required
def me_reservations(request):
    reservations_qs = (
        Reservation.objects.select_related("livre", "exemplaire")
        .filter(adherent=request.user)
        .order_by("-created_at", "-id")
    )
    reservations = list(reservations_qs)

    attente = [r for r in reservations if r.statut == Reservation.Statut.EN_ATTENTE]
    if attente:
        livre_ids = {r.livre_id for r in attente}
        files = (
            Reservation.objects.filter(livre_id__in=livre_ids, statut=Reservation.Statut.EN_ATTENTE)
            .order_by("livre_id", "created_at", "id")
            .values_list("livre_id", "id")
        )
        ordre_par_livre: dict[int, list[int]] = defaultdict(list)
        for livre_id, reservation_id in files:
            ordre_par_livre[livre_id].append(reservation_id)

        position: dict[int, int] = {}
        for livre_id, ids in ordre_par_livre.items():
            for idx, rid in enumerate(ids, start=1):
                position[rid] = idx

        for r in reservations:
            r.queue_position = position.get(r.id)  # type: ignore[attr-defined]

    return render(request, "accounts/me_reservations.html", {"reservations": reservations})


@login_required
def me_penalites(request):
    penalites = Penalite.objects.select_related("emprunt__exemplaire__livre").filter(adherent=request.user)
    total_impaye = (
        Penalite.objects.filter(adherent=request.user, statut=Penalite.Statut.IMPAYEE).aggregate(total=Sum("montant"))[
            "total"
        ]
        or 0
    )
    return render(request, "accounts/me_penalites.html", {"penalites": penalites, "total_impaye": total_impaye})


@login_required
def me_notifications(request):
    notifications = Notification.objects.filter(user=request.user).order_by("-created_at", "-id")
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return render(request, "accounts/notifications.html", {"notifications": notifications})
