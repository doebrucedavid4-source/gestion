from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.circulation.services import expire_holds


class Command(BaseCommand):
    help = "Expire les réservations PRETE_A_RETIRER arrivées à expiration et ré-assigne les exemplaires si possible."

    def handle(self, *args, **options):
        count = expire_holds()
        self.stdout.write(self.style.SUCCESS(f"{count} réservation(s) expirée(s)."))
