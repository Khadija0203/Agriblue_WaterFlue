#!/bin/bash

# Script d'installation et configuration initiale du projet AgriBlue WaterFlue

set -e

echo "🌱 Configuration du projet AgriBlue WaterFlue..."

# Vérification des dépendances
echo "📋 Vérification des dépendances..."

if ! command -v docker &> /dev/null; then
    echo "❌ Docker n'est pas installé. Veuillez l'installer: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose n'est pas installé. Veuillez l'installer: https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✅ Docker et Docker Compose sont installés"

# Création du fichier .env
if [ ! -f .env ]; then
    echo "📝 Création du fichier .env..."
    cp .env.example .env
    echo "⚠️  N'oubliez pas de remplir vos clés API dans le fichier .env"
else
    echo "✅ Le fichier .env existe déjà"
fi

# Création des dossiers nécessaires
echo "📁 Création des dossiers pour les données..."
mkdir -p predictive-ai/data
mkdir -p database/init
mkdir -p database/migrations

# Création des fichiers .gitkeep
touch predictive-ai/data/.gitkeep
touch database/migrations/.gitkeep

# Vérification d'Ollama (pour Mistral)
echo "🤖 Vérification d'Ollama..."
if command -v ollama &> /dev/null; then
    echo "✅ Ollama est installé"
    echo "📥 Téléchargement du modèle Mistral (si nécessaire)..."
    ollama pull mistral:7b
else
    echo "⚠️  Ollama n'est pas installé. Le service gen-ai-assistant nécessite Ollama."
    echo "   Installez Ollama depuis: https://ollama.ai/"
fi

echo ""
echo "✅ Configuration terminée!"
echo ""
echo "🚀 Pour démarrer le projet:"
echo "   1. Éditez le fichier .env avec vos clés API"
echo "   2. Lancez: docker-compose up -d"
echo "   3. Vérifiez: docker-compose ps"
echo ""
echo "📚 Documentation API:"
echo "   - API Gateway: http://localhost:8000/docs"
echo "   - Data Collector: http://localhost:8001/docs"
echo "   - Predictive AI: http://localhost:8002/docs"
echo "   - Gen AI Assistant: http://localhost:8003/docs"
