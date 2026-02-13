from __future__ import annotations

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class DashboardPermissionsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(
            email="bib@univ.test", password="pass12345", nom="Bib", prenom="Admin", role="BIBLIOTHECAIRE"
        )
        self.etudiant = User.objects.create_user(
            email="etu@univ.test", password="pass12345", nom="Etudiant", prenom="Alice", role="ETUDIANT"
        )

    def test_staff_pages_require_staff(self):
        urls = [reverse("dashboard:dashboard"), reverse("dashboard:adherents_list")]

        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse("accounts:login"), resp["Location"])

        self.client.force_login(self.etudiant)
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse("accounts:login"), resp["Location"])

        self.client.force_login(self.staff)
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)
