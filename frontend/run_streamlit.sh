#!/bin/bash

# Script de lancement pour l'interface Streamlit AgriBlue

echo "🌱 Démarrage de l'interface AgriBlue WaterFlow..."

# Vérifier si Python est installé
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 n'est pas installé"
    exit 1
fi

# Installer les dépendances si nécessaire
if [ ! -d "venv" ]; then
    echo "📦 Création de l'environnement virtuel..."
    python3 -m venv venv
fi

# Activer l'environnement virtuel
echo "🔄 Activation de l'environnement virtuel..."
source venv/bin/activate

# Installer les dépendances
echo "📥 Installation des dépendances..."
pip install -r requirements_streamlit.txt

# Démarrer Streamlit
echo "🚀 Démarrage de l'interface Streamlit..."
echo "📱 L'interface sera disponible sur: http://localhost:8501"
echo "🛑 Appuyez sur Ctrl+C pour arrêter"

streamlit run streamlit_app.py