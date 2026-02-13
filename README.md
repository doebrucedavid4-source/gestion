# Gestion de bibliothèque (Django)

## Pré-requis
- Python 3.10+
- Tailwind CSS est compilé via `django-tailwind` (mode **binaire standalone** par défaut, donc pas besoin de Node).
- Base de données :
  - **SQLite** (par défaut, démarre tout de suite)
  - **MySQL/MariaDB** (optionnel, via `.env` + serveur MySQL/MariaDB)

## Lancer directement (Windows)
- Double-clique `start.bat` (ou exécute `.\start.ps1`).
  - Installe les dépendances, applique les migrations, build Tailwind si nécessaire, charge des données de démo et lance le serveur.
  - Options :
    - `.\start.ps1 -NoSeed` : ne charge pas les données de démo
    - `.\start.ps1 -RebuildTailwind` : force le rebuild CSS

## Démarrage manuel (dev)
1. Installer les dépendances :
   - `pip install -r requirements.txt`
2. (Optionnel) Configurer MySQL/MariaDB :
   - copier `.env.mysql.example` → `.env` et adapter
   - démarrer un serveur MySQL/MariaDB (ex: `docker-compose.yml` si Docker est installé)
3. Initialiser la base :
   - `python manage.py migrate`
4. (Optionnel) CSS :
   - `python manage.py tailwind build`
5. (Optionnel) Démo :
   - `python manage.py seed_demo`
6. Lancer :
   - `python manage.py runserver`

Pages utiles :
- Catalogue : `/catalog/`
- Mon compte : `/me/`
- Dashboard staff : `/staff/dashboard/`
- Admin : `/admin/`

## Données de démo
- `python manage.py seed_demo`
  - Crée des livres + exemplaires + 3 comptes de test (staff/étudiant/enseignant).
  - Par défaut : `bib@univ.test` / `pass12345` (staff, superuser).

## Legacy
L'ancien backend Flask est archivé dans `legacy_flask/` (référence uniquement).
