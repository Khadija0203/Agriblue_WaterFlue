# Guide de Test - Pipeline de Collecte de Données

## 📋 Prérequis

- Docker et Docker Compose installés
- Les conteneurs `postgres` et `data-collector` lancés
- Port 8001 disponible pour l'API
- Port 5432 disponible pour PostgreSQL

## 🚀 Lancement des Conteneurs

```bash
# Depuis la racine du projet
docker-compose up -d

# Vérifier que les conteneurs sont lancés
docker-compose ps
```

## ✅ Tests à Effectuer

### 🚀 Option Rapide : Script Automatisé (Recommandé)

**Sur Windows PowerShell :**
```powershell
cd data-collector
.\run_tests.ps1
```

Ce script exécute automatiquement les 7 tests et affiche un résumé.

### 🔧 Option Manuelle : Tests Individuels

---

### Test 1 : Santé du Service (Health Check)

Vérifie que l'API est opérationnelle et que toutes les clés API sont configurées.

```bash
curl http://localhost:8001/health
```

**Résultat attendu :**
```json
{
  "status": "healthy",
  "database": "connected",
  "openweather_api_configured": true,
  "sentinel_hub_configured": true
}
```

---

### Test 2 : Collecteur Météo

Teste la récupération des données météo actuelles et prévisions.

```bash
curl "http://localhost:8001/weather/current?lat=46.5802&lon=0.3404"
curl "http://localhost:8001/weather/forecast?lat=46.5802&lon=0.3404"
```

**Résultat attendu :** Données météo avec température, humidité, précipitations, etc.

---

### Test 3 : Collecteur Type de Sol

Teste la récupération du type de sol depuis SoilGrids ISRIC.

```bash
curl "http://localhost:8001/soil/type?lat=46.5802&lon=0.3404"
```

**Résultat attendu :** Types de sol avec pourcentages (clay, sand, silt) et données organiques.

---

### Test 4 : Collecteur Humidité du Sol

Teste la récupération de l'humidité du sol depuis Sentinel-1 SAR.

```bash
curl "http://localhost:8001/soil/moisture?lat=46.5802&lon=0.3404"
```

**Résultat attendu :** Valeurs d'humidité du sol (VV, VH polarization) ou message de cache si données récentes.

---

### Test 5 : Collecteur Réglementations

Teste la récupération des restrictions d'eau depuis VigiEau.

```bash
curl http://localhost:8001/regulations/
curl http://localhost:8001/regulations/poitiers
```

**Résultat attendu :** Restrictions d'eau par département avec niveaux (NONE, VIGILANCE, ALERT, ALERT_REINFORCED, CRISIS).

---

### Test 6 : Pipeline Complet - Collecte et Sauvegarde 🎯

**TEST PRINCIPAL** : Collecte toutes les données et les sauvegarde dans PostgreSQL.

```bash
curl http://localhost:8001/api/v1/data/poitiers/save
```

**Résultat attendu :**
```json
{
  "success": true,
  "message": "Data collected and saved successfully",
  "collection_status": "complete",
  "location_id": "uuid-de-la-location",
  "weather_data_id": "uuid-des-donnees-meteo",
  "soil_data_id": "uuid-des-donnees-sol",
  "soil_moisture_data_id": "uuid-humidite-sol",
  "regulation_data_id": "uuid-regulations",
  "collected_at": "2025-10-02T..."
}
```

**Indicateurs de succès :**
- ✅ `"success": true`
- ✅ `"collection_status": "complete"`
- ✅ Tous les UUID présents (5 au total)

---

### Test 7 : Vérification PostgreSQL

Connectez-vous à la base de données pour vérifier la persistance.

```bash
# Se connecter à PostgreSQL
docker-compose exec postgres psql -U agriblue_user -d agriblue_db
```

**Requêtes SQL de vérification :**

```sql
-- Vérifier les locations
SELECT id, city, latitude, longitude, created_at 
FROM locations 
ORDER BY created_at DESC 
LIMIT 5;

-- Vérifier les données météo
SELECT id, location_id, temperature, humidity, created_at 
FROM weather_data 
ORDER BY created_at DESC 
LIMIT 5;

-- Vérifier les données de sol
SELECT id, location_id, soil_type, organic_carbon, created_at 
FROM soil_data 
ORDER BY created_at DESC 
LIMIT 5;

-- Vérifier l'humidité du sol
SELECT id, location_id, moisture_value, measurement_date, created_at 
FROM soil_moisture_data 
ORDER BY created_at DESC 
LIMIT 5;

-- Vérifier les réglementations
SELECT id, location_id, department, current_level, created_at 
FROM regulation_data 
ORDER BY created_at DESC 
LIMIT 5;

-- Vérifier les collections complètes
SELECT id, location_id, weather_data_id, soil_data_id, 
       soil_moisture_data_id, regulation_data_id, collected_at 
FROM collected_data 
ORDER BY collected_at DESC 
LIMIT 5;

-- Vue complète des dernières données
SELECT * FROM latest_complete_data LIMIT 1;

-- Quitter PostgreSQL
\q
```

---

## 🔍 Dépannage

### Erreur 404 sur les endpoints

```bash
# Vérifier les logs
docker-compose logs data-collector
```

### Base de données non accessible

```bash
# Vérifier l'état de PostgreSQL
docker-compose exec postgres pg_isready -U agriblue_user -d agriblue_db

# Vérifier les logs PostgreSQL
docker-compose logs postgres
```

### Erreurs de clés API

```bash
# Vérifier les variables d'environnement
docker-compose exec data-collector env | grep -E "OPENWEATHER|SENTINEL"
```

### Réinitialiser la base de données

```bash
# Arrêter les conteneurs
docker-compose down

# Supprimer le volume PostgreSQL
docker volume rm agriblue_waterflue_postgres_data

# Relancer
docker-compose up -d
```

---

## 📊 Logs et Monitoring

```bash
# Logs en temps réel
docker-compose logs -f data-collector

# Logs PostgreSQL
docker-compose logs -f postgres

# Statistiques des conteneurs
docker stats
```

---

## 🎯 Checklist de Validation

Avant de passer à la suite, vérifiez :

- [ ] Test 1 : Health check réussi
- [ ] Test 2 : Données météo récupérées
- [ ] Test 3 : Type de sol récupéré
- [ ] Test 4 : Humidité du sol récupérée
- [ ] Test 5 : Réglementations récupérées
- [ ] Test 6 : Pipeline complet avec `collection_status: "complete"`
- [ ] Test 7 : Données persistées dans PostgreSQL (6 tables remplies)
- [ ] Aucune erreur dans les logs `docker-compose logs data-collector`
- [ ] Base de données accessible et responsive

---

## 📝 Rapporter les Résultats

Partagez les résultats de chaque test, en particulier :

1. **Test 6 (Pipeline complet)** : Le JSON de réponse complet
2. **Test 7 (PostgreSQL)** : Le nombre de lignes dans chaque table
3. **Logs** : Les 50 dernières lignes si erreurs : `docker-compose logs --tail=50 data-collector`

