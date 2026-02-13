param(
  [switch]$NoSeed,
  [switch]$RebuildTailwind
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "=== Bibliothèque (Django) — démarrage dev ==="

if (!(Test-Path ".\\.env") -and (Test-Path ".\\.env.example")) {
  Copy-Item ".\\.env.example" ".\\.env"
  Write-Host "Créé: .env (depuis .env.example)."
}

$python = ".\\.venv\\Scripts\\python.exe"

if (!(Test-Path $python)) {
  Write-Host "Création du venv (.venv)..."

  if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 -m venv .venv
  } elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python -m venv .venv
  } else {
    throw "Python introuvable. Installe Python 3.10+ puis relance."
  }
}

Write-Host "Installation des dépendances Python..."
& $python -m pip install -r requirements.txt

Write-Host "Migrations..."
& $python manage.py migrate

$cssPath = ".\\theme\\static\\css\\dist\\styles.css"
$needsTailwind = $RebuildTailwind -or !(Test-Path $cssPath) -or ((Get-Item $cssPath).Length -lt 1000)
if ($needsTailwind) {
  Write-Host "Build Tailwind (standalone)..."
  & $python manage.py tailwind build
} else {
  Write-Host "Tailwind déjà compilé: $cssPath"
}

if (-not $NoSeed) {
  Write-Host "Données de démo..."
  & $python manage.py seed_demo
}

Write-Host "Page principale: http://127.0.0.1:8000/"
Write-Host "Serveur: http://127.0.0.1:8000/catalog/"
Write-Host "Admin:   http://127.0.0.1:8000/admin/"
Write-Host ""

& $python manage.py runserver

