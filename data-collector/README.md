# 📡 Data Collector Microservice

**AgriBlue WaterFlue** - Service de collecte de données agricoles pour l'irrigation intelligente

**MVP focalisé sur Poitiers** (Vienne - 86) avec API générique acceptant n'importe quelle localisation.

---

## 🌱 Sources de Données

| Source | Type | Authentification | Statut | Description |
|--------|------|------------------|--------|-------------|
| **OpenWeather** | API REST | API Key | ✅ Opérationnel | Météo actuelle + prévisions 5 jours |
| **SoilGrids ISRIC** | API REST | Aucune (gratuit) | ✅ Opérationnel | Type de sol et propriétés pédologiques |
| **Copernicus Sentinel-1** | API REST | OAuth2 | ✅ Opérationnel | Humidité du sol via radar SAR |
| **Propluvia** | Web Scraping | Aucune | 🚧 À venir | Restrictions d'eau par département |

---

## 🚀 Démarrage Rapide

### 1. Installation
```bash
cd data-collector
pip install -r requirements.txt
```

### 2. Configuration
```bash
cp .env.example .env
# Éditer .env et remplir les clés API
```

### 3. Lancement
```bash
# Mode développement (auto-reload)
python -m app.main

# Ou avec uvicorn directement
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Documentation API
- **Swagger UI** : http://localhost:8000/docs
- **ReDoc** : http://localhost:8000/redoc

---

## 📊 API Endpoints

### Météo (OpenWeather)
```http
# Générique
GET /api/v1/weather/current?latitude=46.5802&longitude=0.3404&location_name=Poitiers
GET /api/v1/weather/forecast?latitude=46.5802&longitude=0.3404&location_name=Poitiers

# Raccourcis Poitiers
GET /api/v1/weather/poitiers/current
GET /api/v1/weather/poitiers/forecast
```

### Type de Sol (SoilGrids)
```http
# Générique
GET /api/v1/soil/type?latitude=46.5802&longitude=0.3404&location_name=Poitiers

# Raccourci Poitiers
GET /api/v1/soil/poitiers/type
```

### Humidité du Sol (Sentinel-1)
```http
# Générique
GET /api/v1/soil/moisture?latitude=46.5802&longitude=0.3404&location_name=Poitiers

# Raccourci Poitiers
GET /api/v1/soil/poitiers/moisture
```

### Utilitaires
```http
GET /                           # Informations service
GET /health                     # Health check
GET /api/v1/config/poitiers     # Configuration zone pilote
```

---

## ⚙️ Configuration

### Variables d'Environnement Requises

```bash
# OpenWeather (obligatoire pour météo)
OPENWEATHER_API_KEY=your-api-key-here

# Copernicus Sentinel Hub (obligatoire pour humidité du sol)
SENTINEL_HUB_CLIENT_ID=your-client-id-here
SENTINEL_HUB_CLIENT_SECRET=your-client-secret-here
SENTINEL_HUB_INSTANCE_ID=your-instance-id-here
```

### Obtenir les Credentials

#### OpenWeather
1. Créer un compte sur https://openweathermap.org/
2. Aller dans "API keys"
3. Copier la clé dans `.env`

#### Sentinel Hub (Copernicus)
Voir documentation détaillée : [`SENTINEL_HUB_SETUP.md`](SENTINEL_HUB_SETUP.md)

1. Créer un compte sur https://dataspace.copernicus.eu/
2. Configurer Sentinel Hub Dashboard
3. Créer une OAuth Client Application
4. Copier les credentials dans `.env`

---

## 🏗️ Structure du Projet

```
data-collector/
├── Dockerfile                      # Image Docker Python 3.11
├── requirements.txt                # Dépendances Python
├── .env.example                    # Template configuration
├── SENTINEL_HUB_SETUP.md          # Guide Sentinel Hub
├── REAL_vs_SIMULATION.md          # Architecture réelle vs simulation
├── README_MVP_PHASE5_COMPLETE.md  # Documentation Phase 5
│
├── app/
│   ├── __init__.py
│   ├── main.py                    # Point d'entrée FastAPI
│   ├── config.py                  # Configuration (Pydantic Settings)
│   │
│   ├── api/                       # Routes FastAPI
│   │   ├── weather_routes.py     # ✅ Endpoints météo
│   │   ├── soil_routes.py        # ✅ Endpoints type de sol
│   │   └── soil_moisture_routes.py # ✅ Endpoints humidité sol
│   │
│   ├── collectors/                # Collecteurs de données
│   │   ├── weather_collector.py        # ✅ OpenWeather
│   │   ├── soil_type_collector.py      # ✅ SoilGrids ISRIC
│   │   └── soil_moisture_collector.py  # ✅ Sentinel Hub
│   │
│   ├── models/                    # Modèles Pydantic
│   │   ├── base.py               # Modèles de base
│   │   ├── weather_data.py       # Données météo
│   │   ├── soil_data.py          # Type de sol
│   │   ├── soil_moisture_data.py # Humidité du sol
│   │   ├── satellite_data.py     # Données satellite
│   │   └── regulation_data.py    # Réglementations eau
│   │
│   └── utils/
│       └── logger.py             # Utilitaires logging
│
└── tests/                         # Tests (à venir Phase 8)
    └── __init__.py
```

---

## 📈 Progression du Développement

### ✅ Phases Complétées

#### Phase 1 : Configuration de Base ✅
- Requirements Python (FastAPI, httpx, pydantic)
- Dockerfile Python 3.11-slim
- Configuration avec Pydantic Settings
- Point d'entrée FastAPI avec CORS

#### Phase 2 : Modèles Pydantic ✅
- Modèles de base (LocationModel, BBoxModel)
- Modèles météo (WeatherData, WeatherForecast)
- Modèles sol (SoilData, SoilMoistureData)
- Modèles réglementations (RegulationData)

#### Phase 3 : Collecteur Météo ✅
- Intégration OpenWeather API
- Météo actuelle + prévisions 5 jours
- Calcul ET0 simplifié (évapotranspiration)
- Routes génériques + raccourcis Poitiers

#### Phase 4 : Collecteur Type de Sol ✅
- Intégration SoilGrids ISRIC (gratuit)
- Propriétés texture (argile, sable, limon)
- Classification USDA (12 classes)
- Interprétation agronomique

#### Phase 5 : Collecteur Humidité du Sol ✅
- Intégration Sentinel Hub (OAuth2)
- Données Sentinel-1 SAR (VV/VH backscatter)
- Calcul humidité volumétrique (m³/m³)
- Niveaux de stress hydrique + priorités irrigation

### 🚧 Phases À Venir

#### Phase 6 : Scraper Réglementations
- Scraping Propluvia (BeautifulSoup)
- Restrictions par département
- Cache 24h pour performance

#### Phase 7 : Dashboard Consolidé
- Endpoint `/api/v1/dashboard`
- Agrégation toutes sources
- Recommandations irrigation intelligentes

#### Phase 8 : Tests et Validation
- Tests unitaires (pytest)
- Tests intégration avec données Poitiers
- Échantillons JSON
- Documentation API complète

---

## 🧪 Tests et Validation

### Compilation
```bash
# Test import collecteur météo
python -c "from app.collectors.weather_collector import WeatherCollector; print('✅ OK')"

# Test import collecteur sol
python -c "from app.collectors.soil_type_collector import SoilTypeCollector; print('✅ OK')"

# Test import collecteur humidité
python -c "from app.collectors.soil_moisture_collector import SoilMoistureCollector; print('✅ OK')"
```

### Démarrage Application
```bash
python -m app.main
# INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

---

## 🐳 Docker

### Build
```bash
docker build -t agriblue-data-collector:latest .
```

### Run
```bash
docker run -p 8000:8000 \
  -e OPENWEATHER_API_KEY=your-key \
  -e SENTINEL_HUB_CLIENT_ID=your-id \
  -e SENTINEL_HUB_CLIENT_SECRET=your-secret \
  -e SENTINEL_HUB_INSTANCE_ID=your-instance \
  agriblue-data-collector:latest
```

### Docker Compose
```bash
cd ..  # Retour à la racine du projet
docker-compose up data-collector
```

---

## 📚 Documentation Complémentaire

- **Configuration Sentinel Hub** : [`SENTINEL_HUB_SETUP.md`](SENTINEL_HUB_SETUP.md)
- **Architecture Réelle vs Simulation** : [`REAL_vs_SIMULATION.md`](REAL_vs_SIMULATION.md)
- **Phase 5 Complète** : [`README_MVP_PHASE5_COMPLETE.md`](README_MVP_PHASE5_COMPLETE.md)
- **API Contracts** : [`../docs/API_CONTRACTS.md`](../docs/API_CONTRACTS.md)
- **Architecture Globale** : [`../docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md)

---

## 🔧 Technologies

- **Python 3.11** : Langage de développement
- **FastAPI 0.104.1** : Framework REST API moderne
- **Uvicorn** : Serveur ASGI haute performance
- **httpx 0.25.1** : Client HTTP async
- **Pydantic 2.5.0** : Validation données
- **Loguru** : Logging avancé
- **Docker** : Containerisation

---

## 📞 Support

Pour toute question sur la configuration ou l'utilisation, consulter :
1. La documentation Swagger UI : http://localhost:8000/docs
2. Les fichiers README spécifiques (SENTINEL_HUB_SETUP.md, etc.)
3. Les logs de l'application (logging détaillé avec Loguru)

---

**🌱 AgriBlue WaterFlue** - Irrigation Intelligente pour l'Agriculture Durable
