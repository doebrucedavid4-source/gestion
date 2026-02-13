from __future__ import annotations

from django.db import models


class Categorie(models.Model):
    nom = models.CharField(max_length=120, unique=True)

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"

    def __str__(self) -> str:
        return self.nom


class Auteur(models.Model):
    nom = models.CharField(max_length=150, db_index=True)

    class Meta:
        verbose_name = "Auteur"
        verbose_name_plural = "Auteurs"

    def __str__(self) -> str:
        return self.nom


class Livre(models.Model):
    titre = models.CharField(max_length=200, db_index=True)
    isbn = models.CharField(max_length=32, unique=True, null=True, blank=True)
    categorie = models.ForeignKey(Categorie, on_delete=models.SET_NULL, null=True, blank=True)
    auteurs = models.ManyToManyField(Auteur, related_name="livres", blank=True)
    description = models.TextField(blank=True)
    image_url = models.URLField(blank=True)

    class Meta:
        verbose_name = "Livre"
        verbose_name_plural = "Livres"

    def __str__(self) -> str:
        return self.titre

    @property
    def nb_exemplaires_total(self) -> int:
        return self.exemplaires.count()

    @property
    def nb_exemplaires_disponibles(self) -> int:
        return self.exemplaires.filter(statut=Exemplaire.Statut.DISPONIBLE).count()


class Exemplaire(models.Model):
    class Statut(models.TextChoices):
        DISPONIBLE = "DISPONIBLE", "Disponible"
        EMPRUNTE = "EMPRUNTE", "Emprunté"
        EN_RESERVATION = "EN_RESERVATION", "En réservation"
        PERDU = "PERDU", "Perdu"
        HS = "HS", "Hors service"

    livre = models.ForeignKey(Livre, on_delete=models.CASCADE, related_name="exemplaires")
    code_barres = models.CharField(max_length=64, unique=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.DISPONIBLE)
    localisation = models.CharField(max_length=120, blank=True)

    class Meta:
        verbose_name = "Exemplaire"
        verbose_name_plural = "Exemplaires"

    def __str__(self) -> str:
        return f"{self.code_barres} — {self.livre.titre} ({self.get_statut_display()})"
