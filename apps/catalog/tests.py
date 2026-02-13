from __future__ import annotations

from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Categorie, Exemplaire, Livre


class CatalogViewsTests(TestCase):
    def test_reservation_requires_login(self):
        cat = Categorie.objects.create(nom="Test")
        livre = Livre.objects.create(titre="Livre", categorie=cat)
        Exemplaire.objects.create(livre=livre, code_barres="EX", statut=Exemplaire.Statut.EMPRUNTE)

        url = reverse("catalog:livre_reserver", args=[livre.id])
        resp = self.client.post(url)
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("accounts:login"), resp["Location"])

