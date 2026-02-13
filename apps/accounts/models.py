from __future__ import annotations

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


class UtilisateurManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        if not email:
            raise ValueError("L'email est obligatoire.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("role", Utilisateur.Role.BIBLIOTHECAIRE)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_staff", True)
        return self.create_user(email=email, password=password, **extra_fields)


class Utilisateur(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        ETUDIANT = "ETUDIANT", "Étudiant"
        ENSEIGNANT = "ENSEIGNANT", "Enseignant"
        BIBLIOTHECAIRE = "BIBLIOTHECAIRE", "Bibliothécaire"

    email = models.EmailField(unique=True)
    nom = models.CharField(max_length=150)
    prenom = models.CharField(max_length=150)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.ETUDIANT)
    matricule = models.CharField(max_length=50, unique=True, null=True, blank=True)
    photo_profil = models.ImageField(upload_to="profils/", null=True, blank=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UtilisateurManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nom", "prenom"]

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        update_fields_set = set(update_fields) if update_fields is not None else None

        if self.matricule == "":
            self.matricule = None
            if update_fields_set is not None:
                update_fields_set.add("matricule")

        desired_is_staff = True if self.is_superuser else self.role == self.Role.BIBLIOTHECAIRE
        if self.is_staff != desired_is_staff:
            self.is_staff = desired_is_staff
            if update_fields_set is not None:
                update_fields_set.add("is_staff")

        if update_fields_set is not None:
            kwargs["update_fields"] = list(update_fields_set)

        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.email} ({self.get_role_display()})"

    @property
    def nom_complet(self) -> str:
        return f"{self.prenom} {self.nom}".strip()


class Notification(models.Model):
    user = models.ForeignKey("accounts.Utilisateur", on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"Notification #{self.id} — {self.user.email}"
