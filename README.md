# 🌱 AgriBlue WaterFlue - Irrigation Intelligente

Plateforme d'irrigation intelligente basée sur l'IA pour optimiser la consommation d'eau agricole.

## 🏗️ Architecture

### Microservices
- **data-collector** (Port 8001) : Collecte des données satellite, météo et réglementaires
- **predictive-ai** (Port 8002) : Prédiction des besoins en eau via modèle LSTM
- **gen-ai-assistant** (Port 8003) : Chatbot Mistral pour recommandations personnalisées
- **api-gateway** (Port 8000) : Point d'entrée unique et routage
- **frontend** (Port 3000) : Interface utilisateur (optionnel)
- **postgres** (Port 5432) : Base de données centralisée

## 🚀 Démarrage rapide

### Prérequis
- Docker & Docker Compose
- Ollama installé localement (pour Mistral)
- Clés API : AppliSat, OpenWeather

### Installation

1. **Cloner le projet**
```bash
git clone <repo-url>
cd Agriblue_WaterFlue
```

2. **Configuration**
```bash
cp .env.example .env
# Éditer .env avec vos clés API
```

3. **Lancer Ollama (pour Mistral)**
```bash
ollama pull mistral:7b
```

4. **Démarrer les services**
```bash
docker-compose up -d
```

5. **Vérifier le statut**
```bash
docker-compose ps
```

## 📚 Documentation API

- **API Gateway** : http://localhost:8000/docs
- **Data Collector** : http://localhost:8001/docs
- **Predictive AI** : http://localhost:8002/docs
- **Gen AI Assistant** : http://localhost:8003/docs

## 🗄️ Structure du projet

```
project-root/
├── data-collector/        # Collecte de données
├── predictive-ai/         # IA prédictive (LSTM)
├── gen-ai-assistant/      # Chatbot Mistral
├── api-gateway/           # API Gateway
├── frontend/              # Interface utilisateur
├── database/              # Scripts PostgreSQL
├── docs/                  # Documentation
├── scripts/               # Scripts utilitaires
├── docker-compose.yml
└── README.md
```

## 🛠️ Développement

### Développer un microservice

```bash
cd data-collector
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Tests

```bash
pytest tests/
```

## 📊 Pipeline de données

1. **Collecte** : AppliSat + OpenWeather + Crawl4AI → PostgreSQL
2. **Prédiction** : LSTM lit PostgreSQL → Prévisions besoins en eau
3. **Recommandations** : Mistral combine prédictions + règles → Conseils
4. **Visualisation** : Frontend affiche données + chat

## 🔒 Sécurité

- Variables d'environnement pour secrets
- Communication interne via Docker network
- API Gateway pour authentification (à implémenter)

## 📈 Monitoring

```bash
# Logs temps réel
docker-compose logs -f

# Logs d'un service spécifique
docker-compose logs -f data-collector
```

## 🤝 Contribution

1. Fork le projet
2. Créer une branche (`git checkout -b feature/AmazingFeature`)
3. Commit (`git commit -m 'Add AmazingFeature'`)
4. Push (`git push origin feature/AmazingFeature`)
5. Ouvrir une Pull Request

## 📝 Licence

À définir

## 👥 Équipe

- **Collecte & Visualisation** : [Votre nom]
- **IA Prédictive & Générative** : [Partenaire]

---

**Version** : 0.1.0  
**Dernière mise à jour** : Octobre 2025