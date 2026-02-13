from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.catalog.models import Auteur, Categorie, Exemplaire, Livre
from apps.circulation.models import Emprunt, Penalite, Reservation
from apps.circulation.services import (
    CirculationPermissionError,
    CirculationValidationError,
    approuver_reservation,
    creer_emprunt,
    creer_reservation,
    enregistrer_retour,
)


class CirculationServicesTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(
            email="bib@univ.test", password="pass12345", nom="Bib", prenom="Admin", role="BIBLIOTHECAIRE"
        )
        self.etudiant = User.objects.create_user(
            email="etu@univ.test", password="pass12345", nom="Etudiant", prenom="Alice", role="ETUDIANT"
        )
        self.etudiant2 = User.objects.create_user(
            email="etu2@univ.test", password="pass12345", nom="Etudiant", prenom="Bob", role="ETUDIANT"
        )

        cat = Categorie.objects.create(nom="Informatique")
        auteur = Auteur.objects.create(nom="Auteur")
        self.livre = Livre.objects.create(titre="Python", categorie=cat)
        self.livre.auteurs.add(auteur)

        self.ex1 = Exemplaire.objects.create(livre=self.livre, code_barres="EX1", statut=Exemplaire.Statut.DISPONIBLE)
        self.ex2 = Exemplaire.objects.create(livre=self.livre, code_barres="EX2", statut=Exemplaire.Statut.DISPONIBLE)

    def test_reservation_autorisee_meme_si_exemplaire_disponible(self):
        reservation = creer_reservation(livre=self.livre, adherent=self.etudiant)
        self.assertEqual(reservation.statut, Reservation.Statut.EN_ATTENTE)

    def test_reservation_interdit_doublon(self):
        self.ex1.statut = Exemplaire.Statut.EMPRUNTE
        self.ex1.save(update_fields=["statut"])
        self.ex2.statut = Exemplaire.Statut.EMPRUNTE
        self.ex2.save(update_fields=["statut"])

        creer_reservation(livre=self.livre, adherent=self.etudiant)
        with self.assertRaises(CirculationValidationError):
            creer_reservation(livre=self.livre, adherent=self.etudiant)

    def test_file_fifo_servie_au_retour(self):
        emprunt = creer_emprunt(code_barres_exemplaire="EX1", email_adherent=self.etudiant.email, acteur=self.staff)

        self.ex2.statut = Exemplaire.Statut.EMPRUNTE
        self.ex2.save(update_fields=["statut"])
        Emprunt.objects.create(
            exemplaire=self.ex2,
            adherent=self.etudiant2,
            date_emprunt=timezone.localdate(),
            date_retour_prevue=timezone.localdate() + timedelta(days=7),
        )

        res1 = creer_reservation(livre=self.livre, adherent=self.etudiant)
        creer_reservation(livre=self.livre, adherent=self.etudiant2)

        resultat = enregistrer_retour(id_emprunt=emprunt.id, acteur=self.staff)
        res_servie = resultat.reservation_servie
        self.assertIsNotNone(res_servie)
        self.assertEqual(res_servie.id, res1.id)
        self.assertEqual(res_servie.statut, Reservation.Statut.PRETE_A_RETIRER)
        self.assertIsNotNone(res_servie.exemplaire)
        self.assertEqual(res_servie.exemplaire.code_barres, "EX1")

    def test_emprunt_refuse_si_exemplaire_reserve_pour_autre(self):
        emprunt = creer_emprunt(code_barres_exemplaire="EX1", email_adherent=self.etudiant.email, acteur=self.staff)
        self.ex2.statut = Exemplaire.Statut.EMPRUNTE
        self.ex2.save(update_fields=["statut"])
        Emprunt.objects.create(
            exemplaire=self.ex2,
            adherent=self.etudiant2,
            date_emprunt=timezone.localdate(),
            date_retour_prevue=timezone.localdate() + timedelta(days=7),
        )

        creer_reservation(livre=self.livre, adherent=self.etudiant)
        enregistrer_retour(id_emprunt=emprunt.id, acteur=self.staff)

        with self.assertRaises(CirculationValidationError):
            creer_emprunt(code_barres_exemplaire="EX1", email_adherent=self.etudiant2.email, acteur=self.staff)

    def test_approuver_reservation_assigne_exemplaire(self):
        reservation = creer_reservation(livre=self.livre, adherent=self.etudiant)
        approuver_reservation(reservation_id=reservation.id, acteur=self.staff)
        reservation.refresh_from_db()
        self.assertEqual(reservation.statut, Reservation.Statut.PRETE_A_RETIRER)
        self.assertIsNotNone(reservation.exemplaire)
        self.assertEqual(reservation.exemplaire.statut, Exemplaire.Statut.EN_RESERVATION)

    def test_penalite_creee_si_retard(self):
        emprunt = creer_emprunt(code_barres_exemplaire="EX1", email_adherent=self.etudiant.email, acteur=self.staff)
        emprunt.date_retour_prevue = timezone.localdate() - timedelta(days=3)
        emprunt.save(update_fields=["date_retour_prevue"])

        resultat = enregistrer_retour(id_emprunt=emprunt.id, acteur=self.staff)
        self.assertIsNotNone(resultat.penalite)
        penalite = resultat.penalite
        assert penalite is not None
        self.assertEqual(penalite.jours_retard, 3)
        self.assertEqual(penalite.montant, Decimal("3.00"))

    def test_quota_etudiant_bloque(self):
        ex3 = Exemplaire.objects.create(livre=self.livre, code_barres="EX3", statut=Exemplaire.Statut.DISPONIBLE)
        ex4 = Exemplaire.objects.create(livre=self.livre, code_barres="EX4", statut=Exemplaire.Statut.DISPONIBLE)

        creer_emprunt(code_barres_exemplaire="EX1", email_adherent=self.etudiant.email, acteur=self.staff)
        creer_emprunt(code_barres_exemplaire="EX2", email_adherent=self.etudiant.email, acteur=self.staff)
        creer_emprunt(code_barres_exemplaire=ex3.code_barres, email_adherent=self.etudiant.email, acteur=self.staff)

        with self.assertRaises(CirculationValidationError):
            creer_emprunt(code_barres_exemplaire=ex4.code_barres, email_adherent=self.etudiant.email, acteur=self.staff)

    def test_permissions_services_staff_only(self):
        with self.assertRaises(CirculationPermissionError):
            creer_emprunt(code_barres_exemplaire="EX1", email_adherent=self.etudiant.email, acteur=self.etudiant)

        with self.assertRaises(CirculationPermissionError):
            enregistrer_retour(code_barres_exemplaire="EX1", acteur=self.etudiant)
