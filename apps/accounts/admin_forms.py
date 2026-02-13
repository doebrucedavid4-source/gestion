from __future__ import annotations

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import ReadOnlyPasswordHashField

from .models import Utilisateur


class UtilisateurCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmation", widget=forms.PasswordInput)

    class Meta:
        model = Utilisateur
        fields = ("email", "nom", "prenom", "role", "matricule")

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Les deux mots de passe ne correspondent pas.")
        password_validation.validate_password(password2, self.instance)
        return password2

    def save(self, commit=True):
        user: Utilisateur = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
            self.save_m2m()
        return user


class UtilisateurChangeForm(forms.ModelForm):
    password = ReadOnlyPasswordHashField(label="Mot de passe", help_text="Les mots de passe ne sont pas stockés en clair.")

    class Meta:
        model = Utilisateur
        fields = (
            "email",
            "password",
            "nom",
            "prenom",
            "role",
            "matricule",
            "is_active",
            "is_staff",
            "is_superuser",
            "groups",
            "user_permissions",
        )

    def clean_password(self):
        return self.initial.get("password")
