from __future__ import annotations

from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Utilisateur
from apps.catalog.models import Auteur, Categorie, Exemplaire, Livre
from apps.circulation.models import Emprunt
from apps.circulation.services import CirculationError, creer_emprunt, creer_reservation


@dataclass(frozen=True)
class DemoLivre:
    titre: str
    isbn: str
    categorie: str
    auteurs: list[str]
    codes_barres: list[str]
    image_url: str


class Command(BaseCommand):
    help = "Crée des données de démo (catégories, livres, exemplaires, comptes) de façon idempotente."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="pass12345",
            help="Mot de passe pour les comptes créés (défaut: pass12345).",
        )
        parser.add_argument("--staff-email", default="bib@univ.test", help="Email du bibliothécaire (superuser).")
        parser.add_argument("--etudiant-email", default="etu@univ.test", help="Email de l'étudiant.")
        parser.add_argument("--enseignant-email", default="ens@univ.test", help="Email de l'enseignant.")
        parser.add_argument(
            "--no-demo-flow",
            action="store_true",
            help="Ne crée pas le scénario emprunt+réservation (Clean Code).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        password: str = options["password"]
        staff_email: str = options["staff_email"]
        etu_email: str = options["etudiant_email"]
        ens_email: str = options["enseignant_email"]
        no_demo_flow: bool = options["no_demo_flow"]

        User = get_user_model()

        staff, staff_created = User.objects.get_or_create(
            email=staff_email,
            defaults={
                "nom": "Bibliothécaire",
                "prenom": "Admin",
                "role": Utilisateur.Role.BIBLIOTHECAIRE,
                "is_active": True,
                "is_superuser": True,
            },
        )
        staff_changed = False
        if staff.role != Utilisateur.Role.BIBLIOTHECAIRE:
            staff.role = Utilisateur.Role.BIBLIOTHECAIRE
            staff_changed = True
        if not staff.is_active:
            staff.is_active = True
            staff_changed = True
        if not staff.is_superuser:
            staff.is_superuser = True
            staff_changed = True
        if staff_created:
            staff.set_password(password)
            staff_changed = True
        if staff_changed:
            staff.save()

        etudiant, etu_created = User.objects.get_or_create(
            email=etu_email,
            defaults={
                "nom": "Etudiant",
                "prenom": "Alice",
                "role": Utilisateur.Role.ETUDIANT,
                "is_active": True,
            },
        )
        if etu_created:
            etudiant.set_password(password)
            etudiant.save()

        enseignant, ens_created = User.objects.get_or_create(
            email=ens_email,
            defaults={
                "nom": "Enseignant",
                "prenom": "Bob",
                "role": Utilisateur.Role.ENSEIGNANT,
                "is_active": True,
            },
        )
        if ens_created:
            enseignant.set_password(password)
            enseignant.save()

        self.stdout.write(self.style.SUCCESS("Comptes de démo prêts :"))
        self.stdout.write(f" - Staff (superuser): {staff.email}")
        self.stdout.write(f" - Étudiant: {etudiant.email}")
        self.stdout.write(f" - Enseignant: {enseignant.email}")
        if staff_created or etu_created or ens_created:
            self.stdout.write(self.style.WARNING(f"Mot de passe (comptes créés): {password}"))

        demo_livres = [
            DemoLivre(
                titre="Clean Code",
                isbn="9780132350884",
                categorie="Informatique",
                auteurs=["Robert C. Martin"],
                # 1 seul exemplaire pour pouvoir réserver dès qu'il est emprunté
                codes_barres=["CC-001"],
                image_url="https://covers.openlibrary.org/b/isbn/9780132350884-L.jpg",
            ),
            DemoLivre(
                titre="Python Crash Course",
                isbn="9781593279288",
                categorie="Informatique",
                auteurs=["Eric Matthes"],
                codes_barres=["PY-001", "PY-002"],
                image_url="https://covers.openlibrary.org/b/isbn/9781593279288-L.jpg",
            ),
            DemoLivre(
                titre="Introduction to Algorithms",
                isbn="9780262046305",
                categorie="Informatique",
                auteurs=["Thomas H. Cormen", "Charles E. Leiserson", "Ronald L. Rivest", "Clifford Stein"],
                codes_barres=["CLRS-001", "CLRS-002"],
                image_url="https://covers.openlibrary.org/b/isbn/9780262046305-L.jpg",
            ),
            DemoLivre(
                titre="Le Petit Prince",
                isbn="9780156013987",
                categorie="Littérature",
                auteurs=["Antoine de Saint-Exupéry"],
                codes_barres=["LPP-001", "LPP-002"],
                image_url="https://covers.openlibrary.org/b/isbn/9780156013987-L.jpg",
            ),
        ]

        for demo in demo_livres:
            categorie, _ = Categorie.objects.get_or_create(nom=demo.categorie)
            auteurs = [Auteur.objects.get_or_create(nom=a)[0] for a in demo.auteurs]

            livre, livre_created = Livre.objects.get_or_create(
                isbn=demo.isbn,
                defaults={
                    "titre": demo.titre,
                    "categorie": categorie,
                    "description": "",
                    "image_url": demo.image_url,
                },
            )
            if not livre_created:
                livre.titre = demo.titre
                livre.categorie = categorie
                livre.image_url = demo.image_url
                livre.save(update_fields=["titre", "categorie", "image_url"])
            livre.auteurs.set(auteurs)

            for code in demo.codes_barres:
                Exemplaire.objects.get_or_create(
                    code_barres=code,
                    defaults={"livre": livre, "statut": Exemplaire.Statut.DISPONIBLE, "localisation": ""},
                )

        self.stdout.write(self.style.SUCCESS(f"{len(demo_livres)} livre(s) de démo prêts."))

        if no_demo_flow:
            return

        # Scénario: Clean Code est emprunté par l'étudiant, puis réservé par l'enseignant.
        clean_code = Livre.objects.get(isbn="9780132350884")
        ex = Exemplaire.objects.get(code_barres="CC-001")

        emprunt_actif_existe = Emprunt.objects.filter(exemplaire=ex, date_retour_effective__isnull=True).exists()
        if not emprunt_actif_existe and ex.statut == Exemplaire.Statut.DISPONIBLE:
            try:
                creer_emprunt(code_barres_exemplaire=ex.code_barres, email_adherent=etudiant.email, acteur=staff)
            except CirculationError:
                pass

        # Réservation uniquement si plus aucun exemplaire disponible.
        if not clean_code.exemplaires.filter(statut=Exemplaire.Statut.DISPONIBLE).exists():
            try:
                creer_reservation(livre=clean_code, adherent=enseignant)
            except CirculationError:
                pass

        self.stdout.write(self.style.SUCCESS("Scénario de démo appliqué (si possible)."))
