from __future__ import annotations

from django import forms
from django.contrib.auth import password_validation


class EmpruntNouveauForm(forms.Form):
    email_adherent = forms.EmailField(label="Email adhérent")
    code_barres_exemplaire = forms.CharField(label="Code-barres exemplaire", max_length=64)


class RetourForm(forms.Form):
    code_barres_exemplaire = forms.CharField(label="Code-barres exemplaire", max_length=64)


class AdherentCreateForm(forms.Form):
    email = forms.EmailField(label="Email")
    nom = forms.CharField(label="Nom", max_length=150)
    prenom = forms.CharField(label="Prénom", max_length=150)
    role = forms.ChoiceField(
        label="Type",
        choices=(("ETUDIANT", "Étudiant"), ("ENSEIGNANT", "Enseignant")),
    )
    matricule = forms.CharField(label="Matricule", max_length=50, required=False)
    is_active = forms.BooleanField(label="Actif", required=False, initial=True)
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmation", widget=forms.PasswordInput)

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Les deux mots de passe ne correspondent pas.")
        password_validation.validate_password(password2)
        return password2


class AdherentUpdateForm(forms.Form):
    email = forms.EmailField(label="Email")
    nom = forms.CharField(label="Nom", max_length=150)
    prenom = forms.CharField(label="Prénom", max_length=150)
    role = forms.ChoiceField(
        label="Type",
        choices=(("ETUDIANT", "Étudiant"), ("ENSEIGNANT", "Enseignant")),
    )
    matricule = forms.CharField(label="Matricule", max_length=50, required=False)
    is_active = forms.BooleanField(label="Actif", required=False)


class AdherentPasswordForm(forms.Form):
    password1 = forms.CharField(label="Nouveau mot de passe", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmation", widget=forms.PasswordInput)

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Les deux mots de passe ne correspondent pas.")
        password_validation.validate_password(password2)
        return password2
