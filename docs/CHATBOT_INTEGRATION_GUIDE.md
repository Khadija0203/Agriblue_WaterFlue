# 🎯 API Gateway - Guide d'Intégration Chatbot → IA Prédictive

## 🌟 Vue d'Ensemble

Ce document explique comment **le chatbot IA récupère les données pour l'IA prédictive** via l'API Gateway.

---

## 🔄 Architecture de Communication

```
┌─────────────────────────────────────────────────────────────┐
│                    CHATBOT (IA Générative)                  │
│                    Port 8003                                │
│                                                             │
│  User: "Dois-je irriguer mon champ à Poitiers ?"          │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           │ HTTP POST
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│              API GATEWAY (Orchestrateur)                    │
│              Port 8000                                      │
│                                                             │
│  Endpoint: POST /api/v1/predictions/irrigation             │
│                                                             │
│  📊 ÉTAPE 1: Récupération des Données                      │
│  ┌──────────────────────────────────────────┐             │
│  │  Stratégie Hybride:                      │             │
│  │  1. Vérifier cache PostgreSQL (< 1h)     │             │
│  │     ✅ Si trouvé → utiliser (rapide)     │             │
│  │     ❌ Si pas trouvé ou expiré →         │             │
│  │  2. Appeler Data Collector                │             │
│  │     - Collecte données fraîches           │             │
│  │     - Sauvegarde en BDD                   │             │
│  └──────────────────────────────────────────┘             │
│                           │                                 │
│  📈 ÉTAPE 2: Prédiction IA                                 │
│  ┌──────────────────────────────────────────┐             │
│  │  Appeler Predictive AI avec features:    │             │
│  │  - Météo (T°, humidité, ET0)             │             │
│  │  - Sol (texture, pH, rétention eau)      │             │
│  │  - Humidité du sol actuelle               │             │
│  │  - Réglementations                        │             │
│  └──────────────────────────────────────────┘             │
│                           │                                 │
│  💡 ÉTAPE 3: Génération Recommandations                    │
│  ┌──────────────────────────────────────────┐             │
│  │  - Alertes (restrictions, sécheresse)    │             │
│  │  - Recommandations agronomiques          │             │
│  │  - Timing d'irrigation optimal            │             │
│  └──────────────────────────────────────────┘             │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           │ Réponse JSON complète
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│           CHATBOT reçoit les prédictions                    │
│                                                             │
│  Formule une réponse en langage naturel:                   │
│  "D'après les dernières données, votre sol a une           │
│   humidité de 32%, ce qui est bas. Je recommande           │
│   12mm d'irrigation ce soir pour maintenir une             │
│   croissance optimale."                                     │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔑 Endpoint Principal pour le Chatbot

### `POST /api/v1/predictions/irrigation`

**URL complète:** `http://api-gateway:8000/api/v1/predictions/irrigation`

### Request depuis le Chatbot

```python
# Dans le code du chatbot (gen-ai-assistant)
import httpx

async def get_irrigation_prediction(latitude: float, longitude: float, city: str = None):
    """
    Appelle l'API Gateway pour obtenir des prédictions d'irrigation.
    """
    url = "http://api-gateway:8000/api/v1/predictions/irrigation"
    
    payload = {
        "latitude": latitude,
        "longitude": longitude,
        "city": city,
        "forecast_days": 7,
        "use_fresh_data": False  # Utilise cache si disponible
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        return response.json()
```

---

## 📊 Données Récupérées pour l'IA Prédictive

### Structure Complète de la Réponse

```json
{
  "prediction_id": "uuid",
  "location_id": "uuid",
  "latitude": 46.5802,
  "longitude": 0.3404,
  "city": "Poitiers",
  
  "current_data": {
    "location_id": "uuid",
    
    "weather": {
      "temperature": 18.5,
      "humidity": 65,
      "pressure": 1013,
      "wind_speed": 12.5,
      "cloudiness": 40,
      "et0_daily": 4.2,
      "forecast_5day": { ... }
    },
    
    "soil": {
      "texture_class": "Loam",
      "clay_percentage": 25.3,
      "sand_percentage": 40.2,
      "silt_percentage": 34.5,
      "ph_water": 6.8,
      "organic_carbon": 15.2,
      "water_retention_capacity": "medium",
      "drainage_class": "good"
    },
    
    "soil_moisture": {
      "surface_moisture": 0.32,
      "moisture_10cm": 0.28,
      "moisture_status": "low",
      "moisture_layers": { ... }
    },
    
    "regulations": {
      "department": "86",
      "restriction_level": "none",
      "irrigation_allowed": true,
      "summary": "Aucune restriction d'eau en vigueur"
    },
    
    "data_timestamp": "2025-10-02T14:30:00Z",
    "is_fresh": false
  },
  
  "daily_predictions": [
    {
      "date": "2025-10-02",
      "day_index": 0,
      "irrigation_needed_mm": 12.5,
      "water_deficit_mm": 8.3,
      "confidence": 0.85,
      "predicted_temperature": 18.5,
      "predicted_humidity": 65,
      "predicted_rainfall_mm": 0.0,
      "predicted_et0": 4.2,
      "should_irrigate": true,
      "irrigation_timing": "evening",
      "reason": "High temperature - irrigate in evening"
    }
  ],
  
  "total_irrigation_needed_mm": 85.4,
  "total_irrigation_days": 5,
  "average_daily_need_mm": 12.2,
  
  "alerts": [
    "🌵 Low soil moisture detected - irrigation strongly recommended"
  ],
  
  "recommendations": [
    "Irrigate primarily in the evening to minimize evaporation losses",
    "Monitor soil moisture regularly to optimize irrigation timing"
  ],
  
  "prediction_timestamp": "2025-10-02T14:35:00Z",
  "model_version": "1.0.0-lstm",
  "data_sources_used": ["OpenWeather", "SoilGrids", "Sentinel-1", "VigiEau"]
}
```

---

## 🤖 Utilisation dans le Chatbot

### Exemple d'Intégration

```python
# gen-ai-assistant/app/services/irrigation_service.py

from typing import Dict, Optional
import httpx
import logging

logger = logging.getLogger(__name__)

API_GATEWAY_URL = "http://api-gateway:8000/api/v1"


async def get_irrigation_advice(
    user_message: str,
    latitude: float,
    longitude: float,
    city: Optional[str] = None
) -> Dict:
    """
    Récupère les prédictions d'irrigation et génère une réponse conversationnelle.
    
    Args:
        user_message: Message de l'utilisateur
        latitude: Latitude du champ
        longitude: Longitude du champ
        city: Nom de la ville (optionnel)
    
    Returns:
        Dict contenant la réponse du chatbot et les données sources
    """
    
    try:
        # 1. Appeler l'API Gateway pour obtenir les prédictions
        logger.info(f"Fetching irrigation predictions for ({latitude}, {longitude})")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{API_GATEWAY_URL}/predictions/irrigation",
                json={
                    "latitude": latitude,
                    "longitude": longitude,
                    "city": city,
                    "forecast_days": 7,
                    "use_fresh_data": False
                }
            )
            response.raise_for_status()
            predictions = response.json()
        
        # 2. Extraire les informations clés
        current_data = predictions["current_data"]
        daily_predictions = predictions["daily_predictions"]
        alerts = predictions["alerts"]
        recommendations = predictions["recommendations"]
        
        # 3. Construire le contexte pour l'IA générative
        context = _build_context_for_llm(current_data, daily_predictions, alerts, recommendations)
        
        # 4. Générer une réponse conversationnelle avec Mistral/GPT
        chatbot_response = await _generate_conversational_response(
            user_message=user_message,
            context=context
        )
        
        return {
            "response": chatbot_response,
            "predictions": predictions,
            "data_sources": predictions["data_sources_used"],
            "confidence": _calculate_overall_confidence(daily_predictions)
        }
        
    except httpx.HTTPError as e:
        logger.error(f"Error calling API Gateway: {e}")
        return {
            "response": "Désolé, je ne peux pas obtenir les prédictions pour le moment. Veuillez réessayer.",
            "error": str(e)
        }


def _build_context_for_llm(current_data, daily_predictions, alerts, recommendations) -> str:
    """
    Construit un contexte textuel pour le LLM (Mistral/GPT).
    """
    
    weather = current_data["weather"]
    soil_moisture = current_data["soil_moisture"]
    regulations = current_data["regulations"]
    
    # Prochains jours nécessitant irrigation
    irrigation_days = [
        p for p in daily_predictions 
        if p["should_irrigate"]
    ]
    
    context = f"""
DONNÉES ACTUELLES:
- Température: {weather['temperature']}°C
- Humidité de l'air: {weather['humidity']}%
- Humidité du sol: {soil_moisture['surface_moisture'] * 100:.1f}% ({soil_moisture['moisture_status']})
- Évapotranspiration: {weather['et0_daily']}mm/jour
- Réglementations: {regulations['summary']}

PRÉDICTIONS SUR 7 JOURS:
- Nombre de jours nécessitant irrigation: {len(irrigation_days)}
- Besoin total en eau: {sum(p['irrigation_needed_mm'] for p in daily_predictions):.1f}mm

ALERTES:
{chr(10).join('- ' + alert for alert in alerts)}

RECOMMANDATIONS:
{chr(10).join('- ' + rec for rec in recommendations)}
"""
    
    return context


async def _generate_conversational_response(user_message: str, context: str) -> str:
    """
    Génère une réponse conversationnelle avec le LLM (Mistral/GPT).
    """
    
    # Prompt pour le LLM
    prompt = f"""
Tu es un assistant agronomique intelligent spécialisé en irrigation.

Contexte agricole:
{context}

Question de l'utilisateur: {user_message}

Réponds de manière claire, concise et conversationnelle. 
Utilise les données du contexte pour donner des conseils précis et actionnables.
"""
    
    # TODO: Appeler Mistral/GPT avec le prompt
    # Pour l'instant, réponse mock
    return f"D'après les données actuelles, votre sol a une humidité de {context}. Je vous recommande..."


def _calculate_overall_confidence(daily_predictions) -> float:
    """Calcule la confiance moyenne des prédictions."""
    if not daily_predictions:
        return 0.0
    return sum(p["confidence"] for p in daily_predictions) / len(daily_predictions)
```

---

## 📝 Exemple de Conversation Complète

### User Input
```
"Bonjour, j'ai un champ de maïs à Poitiers. 
Dois-je irriguer aujourd'hui ?"
```

### Chatbot Process

1. **Extraction de l'Intent:**
   - Type: Demande de conseil d'irrigation
   - Localisation: Poitiers (lat: 46.5802, lon: 0.3404)

2. **Appel API Gateway:**
   ```python
   predictions = await get_irrigation_prediction(
       latitude=46.5802,
       longitude=0.3404,
       city="Poitiers"
   )
   ```

3. **Réception des Données:**
   - Météo: 18.5°C, 65% humidité
   - Sol: Loam, pH 6.8
   - Humidité du sol: 32% (low)
   - Prédiction: 12.5mm irrigation nécessaire

4. **Génération Réponse:**
   ```
   Bonjour ! D'après les dernières données pour votre champ à Poitiers :
   
   🌡️ Conditions actuelles:
   - Température: 18.5°C
   - Humidité du sol: 32% (faible)
   - Évapotranspiration: 4.2mm/jour
   
   💧 Recommandation:
   OUI, je recommande d'irriguer aujourd'hui avec environ 12mm d'eau.
   
   ⏰ Timing optimal: Ce soir (pour réduire l'évaporation)
   
   📊 Prévisions 7 jours:
   - 5 jours nécessiteront une irrigation
   - Besoin total: 85mm
   
   ✅ Bonne nouvelle: Aucune restriction d'eau en vigueur dans la Vienne (86).
   
   Voulez-vous plus de détails sur les prévisions des prochains jours ?
   ```

---

## 🔧 Configuration du Chatbot

### Variables d'Environnement

```env
# gen-ai-assistant/.env

# API Gateway URL (Docker network)
API_GATEWAY_URL=http://api-gateway:8000

# LLM Configuration
MISTRAL_MODEL=mistral:7b
OLLAMA_HOST=http://host.docker.internal:11434

# Database (si nécessaire)
POSTGRES_HOST=postgres
POSTGRES_DB=agriblue_db
```

---

## 🎯 Points Clés pour le Chatbot

### ✅ À Faire

1. **Toujours passer les coordonnées GPS** de l'utilisateur à l'API Gateway
2. **Interpréter** les prédictions pour générer une réponse conversationnelle
3. **Mentionner les alertes** (restrictions d'eau, sécheresse)
4. **Donner des conseils actionnables** (timing, quantité d'eau)
5. **Utiliser `use_fresh_data=false`** par défaut (économise temps et quotas)

### ❌ À Éviter

1. **Ne pas** essayer de collecter les données météo/sol directement
2. **Ne pas** refaire les calculs de prédiction (c'est le rôle de l'IA Prédictive)
3. **Ne pas** appeler Data Collector directement (passer par API Gateway)
4. **Ne pas** ignorer les alertes de restrictions d'eau

---

## 🧪 Tests d'Intégration

### Test 1: Vérifier la Connectivité

```python
# Dans le chatbot
async def test_api_gateway_connection():
    async with httpx.AsyncClient() as client:
        response = await client.get("http://api-gateway:8000/api/v1/health")
        assert response.status_code == 200
        print("✅ API Gateway accessible")
```

### Test 2: Requête de Prédiction Complète

```python
async def test_prediction_request():
    payload = {
        "latitude": 46.5802,
        "longitude": 0.3404,
        "city": "Poitiers",
        "forecast_days": 7
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            "http://api-gateway:8000/api/v1/predictions/irrigation",
            json=payload
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "prediction_id" in data
        assert "current_data" in data
        assert "daily_predictions" in data
        assert len(data["daily_predictions"]) == 7
        
        print("✅ Prédiction reçue avec succès")
        print(f"   - Jours d'irrigation: {data['total_irrigation_days']}")
        print(f"   - Besoin total: {data['total_irrigation_needed_mm']}mm")
```

---

## 🎉 Résumé

### Pour le Chatbot IA:

1. **Appelle** `POST /api/v1/predictions/irrigation` avec les coordonnées GPS
2. **Reçois** toutes les données nécessaires (météo, sol, humidité, réglementations)
3. **Reçois** les prédictions d'irrigation sur 7 jours
4. **Utilise** ces données pour générer une réponse conversationnelle
5. **C'est tout !** L'API Gateway gère toute la complexité:
   - Cache intelligent
   - Collecte de données externes
   - Appel à l'IA Prédictive
   - Génération d'alertes et recommandations

---

**L'API Gateway est votre guichet unique pour toutes les données agricoles ! 🚀**
