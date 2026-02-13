from __future__ import annotations

from django.contrib import admin
from django.utils import timezone

from .models import Emprunt, Penalite, ReglesBibliotheque, Reservation


@admin.register(ReglesBibliotheque)
class ReglesBibliothequeAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not ReglesBibliotheque.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Emprunt)
class EmpruntAdmin(admin.ModelAdmin):
    list_display = ("id", "exemplaire", "adherent", "date_emprunt", "date_retour_prevue", "date_retour_effective")
    list_filter = ("date_emprunt", "date_retour_effective")
    search_fields = ("exemplaire__code_barres", "exemplaire__livre__titre", "adherent__email")


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("id", "livre", "adherent", "statut", "created_at", "expires_at", "exemplaire")
    list_filter = ("statut",)
    search_fields = ("livre__titre", "adherent__email", "exemplaire__code_barres")


@admin.register(Penalite)
class PenaliteAdmin(admin.ModelAdmin):
    list_display = ("id", "adherent", "emprunt", "montant", "jours_retard", "statut", "created_at", "paid_at")
    list_filter = ("statut",)
    search_fields = ("adherent__email", "emprunt__exemplaire__livre__titre", "emprunt__exemplaire__code_barres")
    actions = ["marquer_payee"]

    @admin.action(description="Marquer comme payée")
    def marquer_payee(self, request, queryset):
        queryset.update(statut=Penalite.Statut.PAYEE, paid_at=timezone.now())
