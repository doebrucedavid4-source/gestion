from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .admin_forms import UtilisateurChangeForm, UtilisateurCreationForm
from .models import Notification, Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    add_form = UtilisateurCreationForm
    form = UtilisateurChangeForm
    model = Utilisateur

    ordering = ("email",)
    list_display = ("email", "nom", "prenom", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("email", "nom", "prenom", "matricule")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Informations", {"fields": ("nom", "prenom", "role", "matricule")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "nom",
                    "prenom",
                    "role",
                    "matricule",
                    "password1",
                    "password2",
                    "is_active",
                    "is_staff",
                    "is_superuser",
                ),
            },
        ),
    )

    readonly_fields = ("date_joined", "last_login")
    filter_horizontal = ("groups", "user_permissions")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "message", "is_read", "created_at")
    list_filter = ("is_read",)
    search_fields = ("user__email", "message")
