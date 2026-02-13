from __future__ import annotations

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Utilisateur


class RegisterForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("email", "nom", "prenom", "role", "matricule")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].choices = [
            (Utilisateur.Role.ETUDIANT, "Étudiant"),
            (Utilisateur.Role.ENSEIGNANT, "Enseignant"),
        ]


class EmailAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"autofocus": True}))


class ProfilePhotoForm(forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ("photo_profil",)
