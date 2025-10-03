# Script PowerShell pour démarrer l'interface Streamlit AgriBlue

Write-Host "🌱 Démarrage de l'interface AgriBlue WaterFlow..." -ForegroundColor Green

# Vérifier si Python est installé
try {
    $pythonVersion = python --version
    Write-Host "✅ Python détecté: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python n'est pas installé ou non trouvé dans le PATH" -ForegroundColor Red
    exit 1
}

# Créer l'environnement virtuel si nécessaire
if (!(Test-Path "venv")) {
    Write-Host "📦 Création de l'environnement virtuel..." -ForegroundColor Yellow
    python -m venv venv
}

# Activer l'environnement virtuel
Write-Host "🔄 Activation de l'environnement virtuel..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

# Installer les dépendances
Write-Host "📥 Installation des dépendances..." -ForegroundColor Yellow
pip install -r requirements_streamlit.txt

# Démarrer Streamlit
Write-Host "🚀 Démarrage de l'interface Streamlit..." -ForegroundColor Green
Write-Host "📱 L'interface sera disponible sur: http://localhost:8501" -ForegroundColor Cyan
Write-Host "🛑 Appuyez sur Ctrl+C pour arrêter" -ForegroundColor Yellow

streamlit run streamlit_app.py