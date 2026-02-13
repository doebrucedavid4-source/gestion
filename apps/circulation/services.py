from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from typing import Optional

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.models import Notification, Utilisateur
from apps.catalog.models import Exemplaire, Livre

from .models import Emprunt, Penalite, ReglesBibliotheque, Reservation


class CirculationError(Exception):
    pass


class CirculationPermissionError(CirculationError):
    pass


class CirculationValidationError(CirculationError):
    pass


class CirculationNotFoundError(CirculationError):
    pass


@dataclass(frozen=True)
class RetourResultat:
    emprunt: Emprunt
    penalite: Optional[Penalite]
    reservation_servie: Optional[Reservation]


def get_regles() -> ReglesBibliotheque:
    return ReglesBibliotheque.get_solo()


def creer_reservation(*, livre: Livre, adherent: Utilisateur) -> Reservation:
    if adherent.role not in {Utilisateur.Role.ETUDIANT, Utilisateur.Role.ENSEIGNANT}:
        raise CirculationPermissionError("Seuls les adhérents (étudiant/enseignant) peuvent réserver.")

    if Reservation.objects.filter(
        livre=livre,
        adherent=adherent,
        statut__in=[Reservation.Statut.EN_ATTENTE, Reservation.Statut.PRETE_A_RETIRER],
    ).exists():
        raise CirculationValidationError("Tu as déjà une réservation active pour ce livre.")

    reservation = Reservation.objects.create(livre=livre, adherent=adherent, statut=Reservation.Statut.EN_ATTENTE)
    _notifier_bibliothecaires(message=f"Nouvelle réservation: {livre.titre}.")
    return reservation


def creer_emprunt(*, code_barres_exemplaire: str, email_adherent: str, acteur: Utilisateur) -> Emprunt:
    if not acteur.is_staff:
        raise CirculationPermissionError("Action réservée au bibliothécaire (staff).")

    User = get_user_model()
    try:
        adherent: Utilisateur = User.objects.get(email=email_adherent)  # type: ignore[assignment]
    except User.DoesNotExist as exc:
        raise CirculationNotFoundError("Adhérent introuvable.") from exc

    if adherent.role not in {Utilisateur.Role.ETUDIANT, Utilisateur.Role.ENSEIGNANT}:
        raise CirculationValidationError("L'emprunt est réservé aux étudiants/enseignants.")

    regles = get_regles()
    now = timezone.now()
    today = timezone.localdate()

    with transaction.atomic():
        try:
            exemplaire = (
                Exemplaire.objects.select_for_update()
                .select_related("livre")
                .get(code_barres=code_barres_exemplaire)
            )
        except Exemplaire.DoesNotExist as exc:
            raise CirculationNotFoundError("Exemplaire introuvable.") from exc

        if Emprunt.objects.filter(exemplaire=exemplaire, date_retour_effective__isnull=True).exists():
            raise CirculationValidationError("Cet exemplaire a déjà un emprunt actif.")

        quota = regles.quota_pour_role(adherent.role)
        emprunts_actifs = Emprunt.objects.filter(adherent=adherent, date_retour_effective__isnull=True).count()
        if emprunts_actifs >= quota:
            raise CirculationValidationError(f"Quota atteint ({emprunts_actifs}/{quota}).")

        total_impaye = (
            Penalite.objects.filter(adherent=adherent, statut=Penalite.Statut.IMPAYEE).aggregate(total=Sum("montant"))[
                "total"
            ]
            or Decimal("0.00")
        )
        if total_impaye > regles.seuil_blocage_penalites:
            raise CirculationValidationError("Emprunt bloqué: pénalités impayées.")

        reservation_a_consommer: Optional[Reservation] = None

        if exemplaire.statut == Exemplaire.Statut.DISPONIBLE:
            premiere_res = (
                Reservation.objects.select_for_update()
                .filter(livre=exemplaire.livre, statut=Reservation.Statut.EN_ATTENTE)
                .order_by("created_at", "id")
                .first()
            )
            if premiere_res and premiere_res.adherent_id != adherent.id:
                raise CirculationValidationError("Un autre adhérent est prioritaire via la file de réservation.")
            if premiere_res and premiere_res.adherent_id == adherent.id:
                reservation_a_consommer = premiere_res

        elif exemplaire.statut == Exemplaire.Statut.EN_RESERVATION:
            res = (
                Reservation.objects.select_for_update()
                .filter(exemplaire=exemplaire, statut=Reservation.Statut.PRETE_A_RETIRER)
                .order_by("-created_at", "-id")
                .first()
            )
            if not res:
                raise CirculationValidationError("Exemplaire en réservation sans réservation associée.")
            if res.adherent_id != adherent.id:
                raise CirculationValidationError("Cet exemplaire est réservé pour un autre adhérent.")
            if res.expires_at and res.expires_at < now:
                raise CirculationValidationError("Réservation expirée: merci de relancer la procédure.")
            reservation_a_consommer = res

        else:
            raise CirculationValidationError(f"Exemplaire indisponible (statut: {exemplaire.get_statut_display()}).")

        duree = regles.duree_pour_role(adherent.role)
        emprunt = Emprunt.objects.create(
            exemplaire=exemplaire,
            adherent=adherent,
            date_emprunt=today,
            date_retour_prevue=today + timedelta(days=duree),
        )

        exemplaire.statut = Exemplaire.Statut.EMPRUNTE
        exemplaire.save(update_fields=["statut"])

        if reservation_a_consommer:
            reservation_a_consommer.statut = Reservation.Statut.HONOREE
            reservation_a_consommer.expires_at = None
            reservation_a_consommer.save(update_fields=["statut", "expires_at"])

        return emprunt


def enregistrer_retour(
    *, code_barres_exemplaire: str | None = None, id_emprunt: int | None = None, acteur: Utilisateur
) -> RetourResultat:
    if not acteur.is_staff:
        raise CirculationPermissionError("Action réservée au bibliothécaire (staff).")

    if not code_barres_exemplaire and not id_emprunt:
        raise CirculationValidationError("code_barres_exemplaire ou id_emprunt requis.")

    regles = get_regles()
    today = timezone.localdate()
    now = timezone.now()

    with transaction.atomic():
        if id_emprunt:
            try:
                emprunt = (
                    Emprunt.objects.select_for_update()
                    .select_related("exemplaire__livre", "adherent")
                    .get(pk=id_emprunt, date_retour_effective__isnull=True)
                )
            except Emprunt.DoesNotExist as exc:
                raise CirculationNotFoundError("Emprunt actif introuvable.") from exc
            exemplaire = emprunt.exemplaire
        else:
            try:
                exemplaire = (
                    Exemplaire.objects.select_for_update().select_related("livre").get(code_barres=code_barres_exemplaire)
                )
            except Exemplaire.DoesNotExist as exc:
                raise CirculationNotFoundError("Exemplaire introuvable.") from exc

            try:
                emprunt = (
                    Emprunt.objects.select_for_update()
                    .select_related("adherent")
                    .get(exemplaire=exemplaire, date_retour_effective__isnull=True)
                )
            except Emprunt.DoesNotExist as exc:
                raise CirculationNotFoundError("Aucun emprunt actif pour cet exemplaire.") from exc

        emprunt.date_retour_effective = today
        emprunt.save(update_fields=["date_retour_effective"])

        jours_retard = 0
        if today > emprunt.date_retour_prevue:
            jours_retard = (today - emprunt.date_retour_prevue).days

        penalite: Optional[Penalite] = None
        if jours_retard > 0:
            taux = regles.penalite_par_jour
            penalite = Penalite.objects.create(
                adherent=emprunt.adherent,
                emprunt=emprunt,
                jours_retard=jours_retard,
                taux_par_jour=taux,
                montant=(Decimal(jours_retard) * taux),
                statut=Penalite.Statut.IMPAYEE,
            )

        livre = exemplaire.livre
        reservation_servie = _assigner_reservation_si_besoin(exemplaire=exemplaire, livre=livre, regles=regles, now=now)

        return RetourResultat(emprunt=emprunt, penalite=penalite, reservation_servie=reservation_servie)


def annuler_reservation(*, reservation_id: int, acteur: Utilisateur, forcer_expiration: bool = False) -> Reservation:
    if not acteur.is_staff:
        raise CirculationPermissionError("Action réservée au bibliothécaire (staff).")

    now = timezone.now()
    regles = get_regles()

    with transaction.atomic():
        try:
            reservation = (
                Reservation.objects.select_for_update()
                .select_related("livre", "exemplaire")
                .get(pk=reservation_id)
            )
        except Reservation.DoesNotExist as exc:
            raise CirculationNotFoundError("Réservation introuvable.") from exc

        if reservation.statut not in {Reservation.Statut.EN_ATTENTE, Reservation.Statut.PRETE_A_RETIRER}:
            raise CirculationValidationError("Seules les réservations actives peuvent être modifiées.")

        exemplaire = reservation.exemplaire
        livre = reservation.livre

        reservation.statut = Reservation.Statut.EXPIREE if forcer_expiration else Reservation.Statut.ANNULEE
        reservation.exemplaire = None
        reservation.expires_at = None
        reservation.save(update_fields=["statut", "exemplaire", "expires_at"])

        if exemplaire:
            _assigner_reservation_si_besoin(exemplaire=exemplaire, livre=livre, regles=regles, now=now)

        return reservation


def approuver_reservation(*, reservation_id: int, acteur: Utilisateur) -> Reservation:
    if not acteur.is_staff:
        raise CirculationPermissionError("Action réservée au bibliothécaire (staff).")

    now = timezone.now()
    regles = get_regles()

    with transaction.atomic():
        try:
            reservation = (
                Reservation.objects.select_for_update()
                .select_related("livre", "adherent")
                .get(pk=reservation_id)
            )
        except Reservation.DoesNotExist as exc:
            raise CirculationNotFoundError("Réservation introuvable.") from exc

        if reservation.statut != Reservation.Statut.EN_ATTENTE:
            raise CirculationValidationError("Seules les réservations en attente peuvent être approuvées.")

        exemplaire = (
            Exemplaire.objects.select_for_update()
            .filter(livre=reservation.livre, statut=Exemplaire.Statut.DISPONIBLE)
            .order_by("id")
            .first()
        )
        if not exemplaire:
            raise CirculationValidationError("Aucun exemplaire disponible pour approuver la réservation.")

        reservation.statut = Reservation.Statut.PRETE_A_RETIRER
        reservation.exemplaire = exemplaire
        reservation.expires_at = now + timedelta(days=regles.delai_retrait_reservation_jours)
        reservation.save(update_fields=["statut", "exemplaire", "expires_at"])

        exemplaire.statut = Exemplaire.Statut.EN_RESERVATION
        exemplaire.save(update_fields=["statut"])

        Notification.objects.create(
            user=reservation.adherent,
            message=f"Ta réservation est prête: {reservation.livre.titre}.",
            url="/me/reservations/",
        )

        return reservation


def marquer_penalite_payee(*, penalite_id: int, acteur: Utilisateur) -> Penalite:
    if not acteur.is_staff:
        raise CirculationPermissionError("Action réservée au bibliothécaire (staff).")

    with transaction.atomic():
        try:
            penalite = Penalite.objects.select_for_update().get(pk=penalite_id)
        except Penalite.DoesNotExist as exc:
            raise CirculationNotFoundError("Pénalité introuvable.") from exc

        if penalite.statut == Penalite.Statut.PAYEE:
            return penalite

        penalite.statut = Penalite.Statut.PAYEE
        penalite.paid_at = timezone.now()
        penalite.save(update_fields=["statut", "paid_at"])
        return penalite


def expire_holds(*, now=None) -> int:
    now = now or timezone.now()
    regles = get_regles()

    count = 0
    with transaction.atomic():
        expired = (
            Reservation.objects.select_for_update()
            .select_related("livre", "exemplaire")
            .filter(statut=Reservation.Statut.PRETE_A_RETIRER, expires_at__lt=now)
            .order_by("expires_at", "id")
        )

        for reservation in expired:
            exemplaire = reservation.exemplaire
            livre = reservation.livre

            reservation.statut = Reservation.Statut.EXPIREE
            reservation.exemplaire = None
            reservation.expires_at = None
            reservation.save(update_fields=["statut", "exemplaire", "expires_at"])
            count += 1

            if exemplaire:
                _assigner_reservation_si_besoin(exemplaire=exemplaire, livre=livre, regles=regles, now=now)

    return count


def _assigner_reservation_si_besoin(
    *, exemplaire: Exemplaire, livre: Livre, regles: ReglesBibliotheque, now
) -> Optional[Reservation]:
    prochaine = (
        Reservation.objects.select_for_update()
        .filter(livre=livre, statut=Reservation.Statut.EN_ATTENTE)
        .order_by("created_at", "id")
        .first()
    )

    if prochaine:
        prochaine.statut = Reservation.Statut.PRETE_A_RETIRER
        prochaine.exemplaire = exemplaire
        prochaine.expires_at = now + timedelta(days=regles.delai_retrait_reservation_jours)
        prochaine.save(update_fields=["statut", "exemplaire", "expires_at"])

        exemplaire.statut = Exemplaire.Statut.EN_RESERVATION
        exemplaire.save(update_fields=["statut"])
        return prochaine

    exemplaire.statut = Exemplaire.Statut.DISPONIBLE
    exemplaire.save(update_fields=["statut"])
    return None


def _notifier_bibliothecaires(*, message: str) -> None:
    staff_users = Utilisateur.objects.filter(is_staff=True, is_active=True)
    Notification.objects.bulk_create(
        [Notification(user=user, message=message, url="/staff/reservations/") for user in staff_users]
    )
