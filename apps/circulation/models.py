from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.catalog.models import Exemplaire, Livre


class ReglesBibliotheque(models.Model):
    quota_etudiant = models.PositiveIntegerField(default=3)
    quota_enseignant = models.PositiveIntegerField(default=5)
    duree_etudiant_jours = models.PositiveIntegerField(default=14)
    duree_enseignant_jours = models.PositiveIntegerField(default=30)
    penalite_par_jour = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("1.00"))
    delai_retrait_reservation_jours = models.PositiveIntegerField(default=2)
    seuil_blocage_penalites = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))

    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Règles de la bibliothèque"
        verbose_name_plural = "Règles de la bibliothèque"

    def save(self, *args, **kwargs):
        self.pk = 1
        return super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls) -> "ReglesBibliotheque":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def quota_pour_role(self, role: str) -> int:
        if role == "ENSEIGNANT":
            return self.quota_enseignant
        return self.quota_etudiant

    def duree_pour_role(self, role: str) -> int:
        if role == "ENSEIGNANT":
            return self.duree_enseignant_jours
        return self.duree_etudiant_jours


class Emprunt(models.Model):
    exemplaire = models.ForeignKey(Exemplaire, on_delete=models.PROTECT, related_name="emprunts")
    adherent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="emprunts")
    date_emprunt = models.DateField(default=timezone.localdate)
    date_retour_prevue = models.DateField()
    date_retour_effective = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Emprunt"
        verbose_name_plural = "Emprunts"
        ordering = ["-date_emprunt", "-id"]

    def __str__(self) -> str:
        return f"Emprunt #{self.id} — {self.exemplaire.code_barres} → {self.adherent.email}"

    @property
    def est_actif(self) -> bool:
        return self.date_retour_effective is None

    @property
    def est_en_retard(self) -> bool:
        return self.est_actif and self.date_retour_prevue < timezone.localdate()


class Reservation(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente"
        PRETE_A_RETIRER = "PRETE_A_RETIRER", "Prête à retirer"
        ANNULEE = "ANNULEE", "Annulée"
        EXPIREE = "EXPIREE", "Expirée"
        HONOREE = "HONOREE", "Honorée"

    livre = models.ForeignKey(Livre, on_delete=models.PROTECT, related_name="reservations")
    adherent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reservations")
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    exemplaire = models.ForeignKey(
        Exemplaire, on_delete=models.PROTECT, null=True, blank=True, related_name="reservations"
    )
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"Reservation #{self.id} — {self.livre.titre} → {self.adherent.email} ({self.get_statut_display()})"

    @property
    def est_active(self) -> bool:
        return self.statut in {self.Statut.EN_ATTENTE, self.Statut.PRETE_A_RETIRER}

    @property
    def est_expiree(self) -> bool:
        return self.statut == self.Statut.PRETE_A_RETIRER and self.expires_at and self.expires_at < timezone.now()


class Penalite(models.Model):
    class Statut(models.TextChoices):
        IMPAYEE = "IMPAYEE", "Impayée"
        PAYEE = "PAYEE", "Payée"

    adherent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="penalites")
    emprunt = models.ForeignKey(Emprunt, on_delete=models.PROTECT, related_name="penalites")
    jours_retard = models.PositiveIntegerField(default=0)
    taux_par_jour = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))
    montant = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.IMPAYEE)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Pénalité"
        verbose_name_plural = "Pénalités"
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"Penalite #{self.id} — {self.montant} ({self.get_statut_display()})"
