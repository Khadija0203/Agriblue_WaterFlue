# 🌱 AgriBlue WaterFlue - Pipeline de Collecte et Sauvegarde PostgreSQL

## 📋 Résumé

Ce document décrit la **pipeline complète** de collecte de données agricoles avec **persistence PostgreSQL** pour le projet AgriBlue WaterFlue.

La pipeline collecte automatiquement :
- ☁️ **Données météo** (OpenWeather)
- 🌱 **Type de sol** (SoilGrids ISRIC)
- 💧 **Humidité du sol** (Copernicus Sentinel-1)
- 📜 **Réglementations eau** (VigiEau)

Et les enregistre dans une base PostgreSQL pour utilisation par l'IA générative.

---

## 🏗️ Architecture Base de Données

### Tables Principales

1. **`locations`** - Emplacements géographiques (villes, parcelles)
2. **`weather_data`** - Données météorologiques
3. **`soil_data`** - Type et propriétés du sol
4. **`soil_moisture_data`** - Humidité du sol (satellite)
5. **`regulation_data`** - Réglementations d'eau
6. **`collected_data`** - Table principale qui lie toutes les données

### Vue Utile

- **`latest_complete_data`** - Vue des dernières données complètes par location

---

## 🚀 Démarrage Rapide

### Option 1 : Avec Docker (Recommandé)

```bash
# 1. Démarrer les services (PostgreSQL + Data Collector)
cd /path/to/Agriblue_WaterFlue
docker-compose up -d postgres data-collector

# 2. Vérifier que les services sont lancés
docker-compose ps

# 3. Tester la collecte de données
cd data-collector
python test_pipeline.py

# 4. Vérifier les données dans PostgreSQL
docker-compose exec postgres psql -U agriblue_user -d agriblue_db

# Dans psql:
SELECT * FROM locations;
SELECT * FROM collected_data ORDER BY collection_timestamp DESC LIMIT 5;
SELECT * FROM latest_complete_data;
```

### Option 2 : Sans Docker (Local)

```bash
# 1. Installer PostgreSQL localement
# Windows: https://www.postgresql.org/download/windows/
# Linux: sudo apt install postgresql
# Mac: brew install postgresql

# 2. Créer la base de données
psql -U postgres
CREATE DATABASE agriblue_db;
CREATE USER agriblue_user WITH PASSWORD 'changeme123';
GRANT ALL PRIVILEGES ON DATABASE agriblue_db TO agriblue_user;
\q

# 3. Initialiser le schéma
psql -U agriblue_user -d agriblue_db -f ../database/init/01_schema.sql

# 4. Installer les dépendances Python
cd data-collector
pip install -r requirements.txt

# 5. Configurer .env
cp .env.example .env
# Éditer .env avec vos clés API

# 6. Lancer le service
python -m app.main

# 7. Dans un autre terminal, tester
python test_pipeline.py
```

---

## 🔌 Endpoints API

### Collecte de Données

#### `POST /api/v1/data/save`

Collecte et sauvegarde toutes les données pour une localisation.

**Request Body:**
```json
{
  "city": "Poitiers",
  "latitude": 46.5802,
  "longitude": 0.3404,
  "department": "86",
  "department_name": "Vienne",
  "collect_weather": true,
  "collect_soil_type": true,
  "collect_soil_moisture": true,
  "collect_regulations": true
}
```

**Response:**
```json
{
  "collection_id": "uuid",
  "location_id": "uuid",
  "collection_timestamp": "2025-10-01T12:00:00Z",
  "collection_status": "complete",
  "collected_types": ["weather", "soil_type", "soil_moisture", "regulations"],
  "errors": [],
  "weather_data_id": "uuid",
  "soil_data_id": "uuid",
  "soil_moisture_data_id": "uuid",
  "regulation_data_id": "uuid",
  "message": "Successfully collected 4/4 data types"
}
```

#### `GET /api/v1/data/poitiers/save`

Raccourci pour collecter toutes les données pour Poitiers avec config par défaut.

**Exemple:**
```bash
curl http://localhost:8000/api/v1/data/poitiers/save
```

---

## 💾 Requêtes PostgreSQL Utiles

### Voir les dernières collections

```sql
SELECT 
    cd.collection_id,
    l.city,
    cd.collection_timestamp,
    cd.collection_status,
    cd.collected_types
FROM collected_data cd
JOIN locations l ON cd.location_id = l.id
ORDER BY cd.collection_timestamp DESC
LIMIT 10;
```

### Voir les données météo récentes

```sql
SELECT 
    l.city,
    w.temperature,
    w.humidity,
    w.wind_speed,
    w.data_timestamp
FROM weather_data w
JOIN locations l ON w.location_id = l.id
ORDER BY w.data_timestamp DESC
LIMIT 10;
```

### Voir l'humidité du sol

```sql
SELECT 
    l.city,
    sm.surface_moisture,
    sm.moisture_status,
    sm.data_timestamp
FROM soil_moisture_data sm
JOIN locations l ON sm.location_id = l.id
ORDER BY sm.data_timestamp DESC
LIMIT 10;
```

### Voir les réglementations

```sql
SELECT 
    l.city,
    l.department,
    r.restriction_level,
    r.irrigation_allowed,
    r.summary,
    r.data_timestamp
FROM regulation_data r
JOIN locations l ON r.location_id = l.id
ORDER BY r.data_timestamp DESC
LIMIT 10;
```

### Vue complète (toutes données)

```sql
SELECT * FROM latest_complete_data LIMIT 5;
```

---

## 🧪 Tests

### Test Complet

```bash
cd data-collector
python test_pipeline.py
```

### Test avec Localisation Personnalisée

```bash
python test_pipeline.py --full
```

### Test Individuel des Endpoints

```bash
# Weather
curl http://localhost:8000/api/v1/weather/current/poitiers

# Soil Type
curl http://localhost:8000/api/v1/soil/poitiers/type

# Soil Moisture
curl http://localhost:8000/api/v1/soil/poitiers/moisture

# Regulations
curl http://localhost:8000/api/v1/regulations/poitiers

# Full Collection & Save
curl -X GET http://localhost:8000/api/v1/data/poitiers/save
```

---

## 🔧 Configuration

### Variables d'Environnement

Fichier `.env` dans `data-collector/`:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://agriblue_user:changeme123@localhost:5432/agriblue_db

# API Keys
OPENWEATHER_API_KEY=your_key_here
SENTINEL_HUB_CLIENT_ID=your_client_id
SENTINEL_HUB_CLIENT_SECRET=your_client_secret
SENTINEL_HUB_INSTANCE_ID=your_instance_id
```

### Docker Compose

Fichier `.env` à la racine:

```bash
DB_PASSWORD=changeme123
OPENWEATHER_API_KEY=your_key_here
SENTINEL_HUB_CLIENT_ID=your_client_id
SENTINEL_HUB_CLIENT_SECRET=your_client_secret
SENTINEL_HUB_INSTANCE_ID=your_instance_id
```

---

## 🔍 Debugging

### Vérifier la Connexion PostgreSQL

```bash
# Avec Docker
docker-compose exec postgres psql -U agriblue_user -d agriblue_db -c "SELECT 1;"

# Local
psql -U agriblue_user -d agriblue_db -c "SELECT 1;"
```

### Voir les Logs du Service

```bash
# Docker
docker-compose logs -f data-collector

# Local
# Les logs s'affichent directement dans le terminal où vous avez lancé python -m app.main
```

### Réinitialiser la Base de Données

```bash
# Avec Docker
docker-compose down -v  # Supprime les volumes
docker-compose up -d postgres data-collector  # Recrée tout

# Local
psql -U agriblue_user -d agriblue_db
DROP SCHEMA public CASCADE;
CREATE SCHEMA public;
\q
psql -U agriblue_user -d agriblue_db -f ../database/init/01_schema.sql
```

---

## 📊 Monitoring

### Statistiques de Collection

```sql
-- Nombre de collections par ville
SELECT 
    l.city,
    COUNT(*) as collection_count,
    MAX(cd.collection_timestamp) as last_collection
FROM collected_data cd
JOIN locations l ON cd.location_id = l.id
GROUP BY l.city
ORDER BY collection_count DESC;

-- Taux de succès
SELECT 
    collection_status,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM collected_data), 2) as percentage
FROM collected_data
GROUP BY collection_status;

-- Types de données collectées
SELECT 
    jsonb_array_elements_text(collected_types) as data_type,
    COUNT(*) as count
FROM collected_data
GROUP BY data_type
ORDER BY count DESC;
```

---

## 🎯 Prochaines Étapes

1. ✅ Pipeline de collecte complète fonctionnelle
2. ✅ Persistence PostgreSQL opérationnelle
3. ⏳ Intégration avec Gen-AI Assistant
4. ⏳ Planification automatique des collectes (cron jobs)
5. ⏳ Dashboard de visualisation
6. ⏳ API de requête pour l'IA

---

## 📚 Documentation Complète

- API Documentation: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- PostgreSQL Schema: `database/init/01_schema.sql`
- SQLAlchemy Models: `app/models/db_models.py`
- Data Routes: `app/api/data_routes.py`

---

## 🤝 Utilisation par Gen-AI Assistant

L'IA générative pourra :

1. **Récupérer les données récentes** :
```sql
SELECT * FROM latest_complete_data 
WHERE city = 'Poitiers' 
ORDER BY collection_timestamp DESC 
LIMIT 1;
```

2. **Analyser les tendances** :
```sql
SELECT 
    DATE(collection_timestamp) as date,
    AVG(temperature) as avg_temp,
    AVG(soil_moisture) as avg_moisture
FROM latest_complete_data
WHERE city = 'Poitiers'
GROUP BY DATE(collection_timestamp)
ORDER BY date DESC
LIMIT 30;
```

3. **Fournir des recommandations** basées sur :
   - Météo actuelle et prévisions
   - Humidité du sol
   - Type de sol et capacité de rétention
   - Réglementations en vigueur

---

## 📞 Support

Pour toute question ou problème :
- Vérifier les logs : `docker-compose logs data-collector`
- Tester la connexion DB
- Vérifier les clés API dans `.env`
- Consulter la documentation OpenAPI : http://localhost:8000/docs
