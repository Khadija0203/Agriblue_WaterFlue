# Frontend Streamlit pour AgriBlue WaterFlow
FROM python:3.11-slim

WORKDIR /app

# Installer les dépendances système
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copier les fichiers de dépendances
COPY requirements_streamlit.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements_streamlit.txt

# Copier le code de l'application
COPY . .

# Créer le dossier de configuration Streamlit
RUN mkdir -p /app/.streamlit

# Exposer le port Streamlit
EXPOSE 8501

# Healthcheck
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

# Commande pour démarrer l'application
CMD ["streamlit", "run", "streamlit_app.py", "--server.address=0.0.0.0"]