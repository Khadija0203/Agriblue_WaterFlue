# Gen AI Assistant Service - RAG + Mistral Chatbot
FROM python:3.11-slim

WORKDIR /app

# Installer les dépendances système
RUN apt-get update && apt-get install -y \
    curl \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copier les fichiers de dépendances
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Télécharger modèle spaCy français
RUN python -m spacy download fr_core_news_sm

# Copier le code de l'application
COPY ./app /app

# Créer les dossiers nécessaires
RUN mkdir -p /app/knowledge /app/models

# Exposer le port FastAPI
EXPOSE 8000

# Healthcheck
HEALTHCHECK CMD curl --fail http://localhost:8000/health

# Commande pour démarrer l'application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]