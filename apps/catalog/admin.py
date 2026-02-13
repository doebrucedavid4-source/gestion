from __future__ import annotations

from django.contrib import admin

from .models import Auteur, Categorie, Exemplaire, Livre


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    search_fields = ("nom",)


@admin.register(Auteur)
class AuteurAdmin(admin.ModelAdmin):
    search_fields = ("nom",)


class ExemplaireInline(admin.TabularInline):
    model = Exemplaire
    extra = 0


@admin.register(Livre)
class LivreAdmin(admin.ModelAdmin):
    list_display = ("titre", "categorie", "isbn")
    list_filter = ("categorie",)
    search_fields = ("titre", "isbn", "auteurs__nom", "categorie__nom")
    filter_horizontal = ("auteurs",)
    inlines = [ExemplaireInline]


@admin.register(Exemplaire)
class ExemplaireAdmin(admin.ModelAdmin):
    list_display = ("code_barres", "livre", "statut", "localisation")
    list_filter = ("statut", "livre__categorie")
    search_fields = ("code_barres", "livre__titre", "livre__isbn")
