# 📡 Data Collector - MVP Poitiers

Microservice de collecte de données agricoles pour la zone pilote de **Poitiers** (Vienne - 86).

## 🎯 Objectif MVP

Valider la collecte de données depuis 3 sources pour une zone géographique précise avant généralisation.

## 📍 Zone Pilote : Poitiers

- **Ville** : Poitiers
- **Coordonnées** : 46.5802°N, 0.3404°E
- **Département** : Vienne (86)
- **Région** : Nouvelle-Aquitaine
- **Bbox** : (46.50, 0.28) → (46.66, 0.40)

## 🌊 Sources de données

### 1. 🌤️ OpenWeather - Météo
- Météo actuelle
- Prévisions 5 jours
- Données : température, humidité, précipitations, vent, évapotranspiration

### 2. 🌱 SoilGrids ISRIC - Type de Sol
- Type de sol (texture, classification USDA)
- Propriétés chimiques (pH, carbone organique)
- Propriétés physiques (densité, capacité de rétention)
- Résolution : 250m
- **Gratuit, pas de clé API**

### 3. 🛰️ Copernicus Sentinel-1 - Humidité du Sol
- Données radar SAR (VV/VH polarization)
- Estimation humidité du sol (0-10cm profondeur)
- Niveau de stress hydrique
- Résolution : 10m
- **Authentification OAuth2 requise** (voir `SENTINEL_HUB_SETUP.md`)

### 4. 📜 Web Scraping - Réglementations
- Restrictions d'eau département Vienne
- Niveaux d'alerte (vigilance, alerte, crise)
- Sources : Propluvia, Préfecture Vienne

## 🚀 Installation

### Prérequis
- Python 3.11+
- Docker (optionnel)
- Clés API : OpenWeather, AppliSat

### Installation locale

```bash
# Créer environnement virtuel
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Installer dépendances
pip install -r requirements.txt

# Configurer variables d'environnement
cp .env.example .env
# Éditer .env avec vos clés API
```

### Installation Docker

```bash
# Build
docker build -t agriblue-data-collector .

# Run
docker run -p 8001:8000 --env-file .env agriblue-data-collector
```

## 📚 API Endpoints

### Base URL
```
http://localhost:8001
```

### Documentation interactive
- **Swagger UI** : http://localhost:8001/docs
- **ReDoc** : http://localhost:8001/redoc

### Endpoints disponibles

#### Health & Config
```bash
# Health check
GET /health

# Configuration Poitiers
GET /api/v1/config/poitiers
```

#### ✅ Météo (Phase 3 - Implémenté)
```bash
# Météo actuelle pour n'importe quelle localisation
GET /api/v1/weather/current?latitude=46.5802&longitude=0.3404

# Raccourci Poitiers
GET /api/v1/weather/poitiers/current

# Prévisions 5 jours
GET /api/v1/weather/forecast?latitude=46.5802&longitude=0.3404
GET /api/v1/weather/poitiers/forecast
```

#### ✅ Type de Sol (Phase 4 - Implémenté)
```bash
# Type de sol pour n'importe quelle localisation
GET /api/v1/soil/type?latitude=46.5802&longitude=0.3404

# Raccourci Poitiers
GET /api/v1/soil/poitiers/type
```

#### ✅ Humidité du Sol (Phase 5 - Implémenté)
```bash
# Humidité du sol via Sentinel-1 pour n'importe quelle localisation
GET /api/v1/soil/moisture?latitude=46.5802&longitude=0.3404&location_name=Poitiers

# Raccourci Poitiers
GET /api/v1/soil/poitiers/moisture
```

#### ⏳ Réglementations (Phase 6 - À implémenter)
```bash
# Restrictions département Vienne
GET /api/v1/regulations/vienne
```

#### ⏳ Dashboard Consolidé (Phase 7 - À implémenter)
```bash
# Toutes les données Poitiers
GET /api/v1/poitiers/dashboard
```

## 🧪 Tests

```bash
# Tous les tests
pytest tests/ -v

# Tests spécifiques
pytest tests/test_weather.py -v
pytest tests/test_satellite.py -v
pytest tests/test_regulations.py -v
```

## 📊 Exemple de réponse

### Dashboard Poitiers complet
```json
{
  "location": {
    "city": "Poitiers",
    "department": "86",
    "coordinates": {"lat": 46.5802, "lon": 0.3404}
  },
  "timestamp": "2024-10-01T14:30:00Z",
  "weather": {
    "temperature": 22.5,
    "precipitation_mm": 0,
    "humidity": 65,
    "wind_speed_kmh": 12.5
  },
  "satellite": {
    "ndvi_mean": 0.68,
    "ndwi": 0.32,
    "cloud_cover": 12
  },
  "regulations": {
    "level": "vigilance",
    "irrigation_allowed": "20h-8h"
  }
}
```

## 📝 TODO MVP

### Phase 1 : Configuration ✅
- [x] requirements.txt
- [x] Dockerfile
- [x] .env.example
- [x] config.py
- [x] main.py
- [x] Modèles de base

### Phase 2 : Modèles Pydantic
- [ ] weather_data.py
- [ ] satellite_data.py
- [ ] regulation_data.py

### Phase 3 : Collecteur Météo
- [ ] weather_collector.py
- [ ] weather_routes.py
- [ ] Tests

### Phase 4 : Collecteur Satellite
- [ ] satellite_collector.py
- [ ] satellite_routes.py
- [ ] Tests

### Phase 5 : Scraper Réglementations
- [ ] regulation_scraper.py
- [ ] regulation_routes.py
- [ ] Tests

### Phase 6 : Dashboard Consolidé
- [ ] poitiers_routes.py
- [ ] Tests d'intégration

### Phase 7 : Validation
- [ ] Tests complets
- [ ] Documentation
- [ ] Samples JSON

## 🔄 Prochaines étapes (après MVP)

1. ✅ Validation avec données réelles Poitiers
2. 🔄 Généralisation : support autres villes
3. 💾 Intégration PostgreSQL
4. 📈 Monitoring et logs avancés
5. 🔐 Authentification et sécurité

## 👥 Équipe

- **Développeur** : [Votre nom]
- **Zone pilote** : Poitiers, Vienne (86)

---

**Version** : 0.1.0 (MVP)  
**Dernière mise à jour** : Octobre 2025
