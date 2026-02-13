# AGENTS.md — Guide de collaboration

Ce fichier explique comment travailler efficacement sur ce dépôt. Il sert de référence rapide pour les outils, la structure du projet et les conventions.

**Contexte**
Application de gestion de bibliothèque universitaire en Python/Django avec base de données SQL.

**Objectifs fonctionnels**
- Gestion des adhérents (étudiants et enseignants).
- Recherche de livres (titre, auteur, catégorie).
- Emprunts et retours.
- Réservations (livres déjà empruntés).
- Pénalités de retard.
- Tableau de bord bibliothécaire.

**Structure du dépôt**
- `apps/` : applications Django du domaine (modèles, vues, formulaires).
- `bibliotheque_backend/` : configuration Django (settings, urls, wsgi/asgi).
- `templates/` : gabarits HTML.
- `static/` : fichiers statiques.
- `theme/` : éléments de thème UI.
- `legacy_flask/` : ancien code Flask (ne pas modifier sauf demande explicite).
- `manage.py` : point d’entrée Django.

**Démarrage rapide (local)**
1. Créer/activer un environnement virtuel Python.
2. Installer les dépendances : `pip install -r requirements.txt`
3. Copier `.env.example` vers `.env` et ajuster si besoin.
4. Lancer le serveur : `python manage.py runserver`

**Base de données**
- Par défaut : SQLite via `db.sqlite3`.
- Des exemples d’environnement existent : `.env.example` et `.env.mysql.example`.
- Si passage à MySQL, ajuster `DATABASES` dans `bibliotheque_backend/settings.py` et les variables d’environnement.

**Conventions de code**
- Python 3.x, Django.
- Nommage clair en français côté métier, en anglais pour les éléments techniques si besoin.
- Éviter les modifications dans `legacy_flask/` sans instruction.
- Préférer des modèles et migrations propres et versionnées.

**Tests**
- Si des tests existent, privilégier : `python manage.py test`
- Si tu ajoutes des fonctionnalités critiques, ajoute les tests associés.

**CI et scripts**
- `start.bat` et `start.ps1` existent pour le démarrage rapide sous Windows.
- `docker-compose.yml` peut être utilisé si besoin d’un environnement Docker.
## Guide détaillé pour comprendre le code

### Architecture générale
Le projet suit l'architecture Django classique :
- **Modèles** (`models.py`) : définissent les tables de la base de données (Utilisateurs, Livres, Emprunts, Réservations, Pénalités).
- **Vues** (`views.py`) : logique métier, traitent les requêtes HTTP et retournent des réponses (HTML rendues ou JSON).
- **Formulaires** (`forms.py`) : validation des données utilisateur provenant des formulaires HTML.
- **URLs** (`urls.py`) : routage des requêtes vers les vues appropriées.
- **Templates** (`templates/`) : fichiers HTML qui affichent les données que les vues envoient.
- **Services** (`services.py`, optionnel) : logique réutilisable (calcul de pénalités, gestion des réservations).

### Applications Django et leurs responsabilités

#### 1. `apps/accounts/` — Gestion des utilisateurs
**Responsabilité** : authentification, profils utilisateurs, notifications.

**Modèles clés** :
- `Utilisateur` : étend le modèle User de Django, contient photo, type (étudiant/enseignant).
- `Notification` : messages système pour alerter les utilisateurs (retard, réservation disponible, etc.).

**Fichiers importants** :
- `models.py` : définit Utilisateur et Notification.
- `views.py` : pages de connexion, inscription, profil utilisateur.
- `forms.py` : formulaires d'inscription, modification de profil.
- `urls.py` et `me_urls.py` : routes pour les pages utilisateur.
- `context_processors.py` : rend des données disponibles dans tous les templates (ex. notifications non lues).
- `admin.py` : interface d'administration pour gérer les utilisateurs.

**Flux typique** :
1. Utilisateur s'inscrit → formulaire validé → compte créé dans la BD.
2. Connexion → authentification Django.
3. Dashboard personnel affiche emprunts, réservations, pénalités.

---

#### 2. `apps/catalog/` — Catalogue des livres
**Responsabilité** : gestion du catalogue, recherche et affichage des livres.

**Modèles clés** :
- `Livre` : titre, auteur, ISBN, catégorie, nombre de copies disponibles, etc.

**Fichiers importants** :
- `models.py` : définit Livre et ses attributs.
- `views.py` : liste tous les livres, affiche détails d'un livre.
- `urls.py` : routes pour le catalogue (`/catalog/`, `/livre/<id>/`).
- `admin.py` : interface pour ajouter/modifier/supprimer des livres.

**Flux typique** :
1. Utilisateur accède à `/catalog/` → affiche liste paginée de livres.
2. Clique sur un livre → affiche détails + bouton pour emprunter/réserver.

---

#### 3. `apps/circulation/` — Emprunts, retours, réservations
**Responsabilité** : gestion des emprunts/retours, réservations quand un livre n'est pas disponible, calcul des pénalités pour retard.

**Modèles clés** :
- `Emprunt` : lien entre Utilisateur et Livre, date d'emprunt, date limite de retour, date réelle de retour.
- `Reservation` : Utilisateur attend qu'un Livre soit disponible.
- `Penalite` : montant dû si emprunt retourné en retard.

**Fichiers importants** :
- `models.py` : définit Emprunt, Reservation, Penalite.
- `services.py` : **contient la logique métier** (créer emprunt, calculer pénalité, libérer réservation).
- `views.py` : pages pour emprunter, retourner, voir réservations (côté bibliothécaire et utilisateur).
- `admin.py` : interface pour gérer emprunts et retours manuellement.
- `management/commands/expire_holds.py` : tâche périodique (cron) pour expirer les réservations non prélevées.

**Flux typique** :
1. Utilisateur clique "Emprunter" → vue crée un Emprunt (limite = aujourd'hui + 14 jours).
2. Date d'emprunt atteinte → tâche cron calcule pénalité si retard.
3. Utilisateur retourne livre → Emprunt marqué retourné, réservations libérées.

---

#### 4. `apps/dashboard/` — Interface bibliothécaire
**Responsabilité** : tableau de bord pour le personnel, gestion des adhérents, statistiques.

**Fichiers importants** :
- `views.py` : pages d'administration (liste adhérents, emprunts en retard, statistiques).
- `forms.py` : formulaires pour créer/modifier adhérents.
- `urls.py` : routes pour `/staff/dashboard/`, `/staff/adherents/`, etc.

**Accès** : réservé aux utilisateurs marqués comme staff/admin dans Django.

---

#### 5. `theme/` — Interface utilisateur (Tailwind CSS)
**Responsabilité** : thème visuel et styles CSS.

**Fichiers importants** :
- `static_src/tailwind.config.js` : configuration Tailwind.
- `static_src/src/styles.css` : feuille de styles personnalisée.
- `static/css/` : CSS compilés (générés automatiquement par Tailwind).

---

### Flux de données (simplifié)

```
Utilisateur HTTP Request
        ↓
    urls.py (routage)
        ↓
    views.py (logique)
        ↓
  (optionnel) services.py (métier)
        ↓
   models.py (BD)
        ↓
  templates/*.html (rendu HTML)
        ↓
    HTTP Response
```

---

### Commandes Django essentielles pour déboguer

```bash
# Lancer la console Python avec accès à tous les modèles
python manage.py shell

# Exemples dans la console :
# >>> from apps.catalog.models import Livre
# >>> Livre.objects.all()  # tous les livres
# >>> Livre.objects.filter(titre__icontains="Django")  # recherche
# >>> from apps.accounts.models import Utilisateur
# >>> Utilisateur.objects.filter(email="test@example.com").first()
```

```bash
# Afficher une requête SQL brute (debug)
python manage.py shell
>>> from django.db import connection
>>> connection.queries  # affiche les requêtes SQL exécutées
```

```bash
# Tester une vue spécifique
python manage.py test apps.catalog.tests  # lance les tests du catalogue
```

---

### Structure type d'une page

1. **Utilisateur accède à `/livre/5/`**
2. `urls.py` route vers `views.livre_detail(request, pk=5)`
3. Vue exécute :
   ```python
   livre = Livre.objects.get(pk=5)
   emprunts = Emprunt.objects.filter(livre=livre)
   context = {'livre': livre, 'emprunts': emprunts}
   return render(request, 'catalog/livre_detail.html', context)
   ```
4. Template `livre_detail.html` affiche les données via `{{ livre.titre }}`, etc.

---

### Base de données — tables principales

| Table | Description |
|-------|-------------|
| `accounts_utilisateur` | Comptes utilisateurs (étudiant, enseignant, staff) |
| `catalog_livre` | Catalogue de livres |
| `circulation_emprunt` | Emprunts en cours et historique |
| `circulation_reservation` | Réservations en attente |
| `circulation_penalite` | Pénalités pour retard |

Pour explorer la BD en direct :
```bash
python manage.py dbshell  # accès SQLite CLI (ou MySQL selon config)
```

---
**Contribution**
- Avant une grosse refonte, proposer un plan court et valider.
- Documenter les nouveaux paramètres d’environnement dans `.env.example`.
- Résumer les modifications dans `README.md` si elles affectent l’usage.

