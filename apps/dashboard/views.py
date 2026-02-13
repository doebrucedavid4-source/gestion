from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import Utilisateur
from apps.catalog.models import Livre
from apps.circulation.models import Emprunt, Penalite, Reservation
from apps.accounts.models import Notification
from apps.circulation.services import (
    CirculationError,
    annuler_reservation,
    approuver_reservation,
    creer_emprunt,
    enregistrer_retour,
    marquer_penalite_payee,
)

from .forms import (
    AdherentCreateForm,
    AdherentPasswordForm,
    AdherentUpdateForm,
    EmpruntNouveauForm,
    RetourForm,
)


def _staff_check(user):
    return user.is_authenticated and user.is_staff


staff_required = user_passes_test(_staff_check, login_url="accounts:login")


@staff_required
def staff_dashboard(request):
    today = timezone.localdate()
    emprunts_actifs = Emprunt.objects.filter(date_retour_effective__isnull=True)
    kpi_emprunts_actifs = emprunts_actifs.count()

    kpi_res_attente = Reservation.objects.filter(statut=Reservation.Statut.EN_ATTENTE).count()
    kpi_res_prete = Reservation.objects.filter(statut=Reservation.Statut.PRETE_A_RETIRER).count()

    penalites_impayees = Penalite.objects.filter(statut=Penalite.Statut.IMPAYEE)
    kpi_penalites_impayees = penalites_impayees.count()
    kpi_montant_impaye = penalites_impayees.aggregate(total=Sum("montant"))["total"] or 0

    retards_liste = (
        Emprunt.objects.select_related("adherent", "exemplaire__livre")
        .filter(date_retour_effective__isnull=True, date_retour_prevue__lt=today)
        .order_by("date_retour_prevue", "id")[:10]
    )

    pretes_a_retirer = (
        Reservation.objects.select_related("adherent", "livre", "exemplaire")
        .filter(statut=Reservation.Statut.PRETE_A_RETIRER)
        .order_by("expires_at", "id")[:10]
    )

    return render(
        request,
        "staff/dashboard.html",
        {
            "kpi_emprunts_actifs": kpi_emprunts_actifs,
            "kpi_res_attente": kpi_res_attente,
            "kpi_res_prete": kpi_res_prete,
            "kpi_penalites_impayees": kpi_penalites_impayees,
            "kpi_montant_impaye": kpi_montant_impaye,
            "retards_liste": retards_liste,
            "pretes_a_retirer": pretes_a_retirer,
        },
    )


@staff_required
def adherents_list(request):
    User = get_user_model()
    q = (request.GET.get("q") or "").strip()
    role = (request.GET.get("role") or "").strip().upper()

    qs = User.objects.all()
    if role in {Utilisateur.Role.ETUDIANT, Utilisateur.Role.ENSEIGNANT}:
        qs = qs.filter(role=role)
    else:
        qs = qs.filter(role__in=[Utilisateur.Role.ETUDIANT, Utilisateur.Role.ENSEIGNANT])

    if q:
        qs = qs.filter(Q(email__icontains=q) | Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(matricule__icontains=q))

    qs = qs.order_by("nom", "prenom", "id")
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "staff/adherents_list.html", {"page_obj": page_obj, "q": q, "role": role})


@staff_required
def adherent_create(request):
    User = get_user_model()
    if request.method == "POST":
        form = AdherentCreateForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            matricule = (form.cleaned_data.get("matricule") or "").strip() or None

            if User.objects.filter(email=email).exists():
                form.add_error("email", "Cet email est déjà utilisé.")
            elif matricule and User.objects.filter(matricule=matricule).exists():
                form.add_error("matricule", "Ce matricule est déjà utilisé.")
            else:
                user = User(
                    email=email,
                    nom=form.cleaned_data["nom"],
                    prenom=form.cleaned_data["prenom"],
                    role=form.cleaned_data["role"],
                    matricule=matricule,
                    is_active=bool(form.cleaned_data.get("is_active")),
                )
                user.set_password(form.cleaned_data["password1"])
                user.save()
                messages.success(request, "Adhérent créé.")
                return redirect("dashboard:adherents_list")
    else:
        form = AdherentCreateForm()

    return render(request, "staff/adherent_form.html", {"form": form, "mode": "create"})


@staff_required
def adherent_edit(request, adherent_id: int):
    User = get_user_model()
    adherent = get_object_or_404(User, pk=adherent_id, role__in=[Utilisateur.Role.ETUDIANT, Utilisateur.Role.ENSEIGNANT])

    if request.method == "POST":
        form = AdherentUpdateForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            matricule = (form.cleaned_data.get("matricule") or "").strip() or None

            if User.objects.exclude(pk=adherent.pk).filter(email=email).exists():
                form.add_error("email", "Cet email est déjà utilisé.")
            elif matricule and User.objects.exclude(pk=adherent.pk).filter(matricule=matricule).exists():
                form.add_error("matricule", "Ce matricule est déjà utilisé.")
            else:
                adherent.email = email
                adherent.nom = form.cleaned_data["nom"]
                adherent.prenom = form.cleaned_data["prenom"]
                adherent.role = form.cleaned_data["role"]
                adherent.matricule = matricule
                adherent.is_active = bool(form.cleaned_data.get("is_active"))
                adherent.save()
                messages.success(request, "Adhérent mis à jour.")
                return redirect("dashboard:adherents_list")
    else:
        form = AdherentUpdateForm(
            initial={
                "email": adherent.email,
                "nom": adherent.nom,
                "prenom": adherent.prenom,
                "role": adherent.role,
                "matricule": adherent.matricule or "",
                "is_active": adherent.is_active,
            }
        )

    return render(
        request,
        "staff/adherent_form.html",
        {"form": form, "mode": "edit", "adherent": adherent},
    )


@staff_required
def adherent_password(request, adherent_id: int):
    User = get_user_model()
    adherent = get_object_or_404(User, pk=adherent_id, role__in=[Utilisateur.Role.ETUDIANT, Utilisateur.Role.ENSEIGNANT])

    if request.method == "POST":
        form = AdherentPasswordForm(request.POST)
        if form.is_valid():
            adherent.set_password(form.cleaned_data["password1"])
            adherent.save(update_fields=["password"])
            messages.success(request, "Mot de passe mis à jour.")
            return redirect("dashboard:adherents_list")
    else:
        form = AdherentPasswordForm()

    return render(request, "staff/adherent_password.html", {"form": form, "adherent": adherent})


@staff_required
def emprunt_nouveau(request):
    if request.method == "POST":
        form = EmpruntNouveauForm(request.POST)
        if form.is_valid():
            try:
                emprunt = creer_emprunt(
                    code_barres_exemplaire=form.cleaned_data["code_barres_exemplaire"],
                    email_adherent=form.cleaned_data["email_adherent"],
                    acteur=request.user,
                )
            except CirculationError as exc:
                messages.error(request, str(exc))
            else:
                messages.success(request, f"Emprunt créé (#{emprunt.id}).")
                return redirect("dashboard:emprunt_nouveau")
    else:
        form = EmpruntNouveauForm()

    return render(request, "staff/emprunt_nouveau.html", {"form": form})


@staff_required
def retour_exemplaire(request):
    if request.method == "POST":
        form = RetourForm(request.POST)
        if form.is_valid():
            try:
                resultat = enregistrer_retour(
                    code_barres_exemplaire=form.cleaned_data["code_barres_exemplaire"], acteur=request.user
                )
            except CirculationError as exc:
                messages.error(request, str(exc))
            else:
                msg = f"Retour enregistré (emprunt #{resultat.emprunt.id})."
                if resultat.penalite:
                    msg += f" Pénalité créée: {resultat.penalite.montant}."
                if resultat.reservation_servie:
                    msg += f" Réservation servie: #{resultat.reservation_servie.id}."
                messages.success(request, msg)
                return redirect("dashboard:retour")
    else:
        form = RetourForm()

    return render(request, "staff/retour.html", {"form": form})


@staff_required
def reservations_list(request):
    livres = (
        Livre.objects.annotate(
            nb_attente=Count("reservations", filter=Q(reservations__statut=Reservation.Statut.EN_ATTENTE)),
            nb_prete=Count("reservations", filter=Q(reservations__statut=Reservation.Statut.PRETE_A_RETIRER)),
        )
        .filter(Q(nb_attente__gt=0) | Q(nb_prete__gt=0))
        .order_by("titre", "id")
    )
    return render(request, "staff/reservations.html", {"livres": livres})


@staff_required
def reservations_livre_detail(request, livre_id: int):
    livre = get_object_or_404(Livre, pk=livre_id)
    reservations = (
        Reservation.objects.select_related("adherent", "exemplaire")
        .filter(livre=livre, statut__in=[Reservation.Statut.EN_ATTENTE, Reservation.Statut.PRETE_A_RETIRER])
        .order_by("created_at", "id")
    )
    return render(request, "staff/reservation_detail.html", {"livre": livre, "reservations": reservations})


@staff_required
def reservation_annuler(request, reservation_id: int):
    if request.method != "POST":
        return redirect("dashboard:reservations_list")
    try:
        annuler_reservation(reservation_id=reservation_id, acteur=request.user, forcer_expiration=False)
    except CirculationError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Réservation annulée.")
    return redirect("dashboard:reservations_list")


@staff_required
def reservation_forcer_expiration(request, reservation_id: int):
    if request.method != "POST":
        return redirect("dashboard:reservations_list")
    try:
        annuler_reservation(reservation_id=reservation_id, acteur=request.user, forcer_expiration=True)
    except CirculationError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Réservation expirée.")
    return redirect("dashboard:reservations_list")


@staff_required
def reservation_approuver(request, reservation_id: int):
    if request.method != "POST":
        return redirect("dashboard:reservations_list")
    try:
        approuver_reservation(reservation_id=reservation_id, acteur=request.user)
    except CirculationError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Réservation approuvée et prête à retirer.")
    return redirect("dashboard:reservations_list")


@staff_required
def penalites_list(request):
    penalites = (
        Penalite.objects.select_related("adherent", "emprunt__exemplaire__livre")
        .filter(statut=Penalite.Statut.IMPAYEE)
        .order_by("-created_at", "-id")
    )
    return render(request, "staff/penalites.html", {"penalites": penalites})


@staff_required
def notifications_list(request):
    notifications = Notification.objects.filter(user=request.user).order_by("-created_at", "-id")
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return render(request, "staff/notifications.html", {"notifications": notifications})


@staff_required
def penalite_payer(request, penalite_id: int):
    if request.method != "POST":
        return redirect("dashboard:penalites_list")
    try:
        marquer_penalite_payee(penalite_id=penalite_id, acteur=request.user)
    except CirculationError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Pénalité marquée comme payée.")
    return redirect("dashboard:penalites_list")
