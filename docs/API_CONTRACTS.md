# 📋 Contrats d'API - AgriBlue WaterFlue

Ce document définit les contrats d'API entre les microservices.

## API Gateway (Port 8000)

Point d'entrée unique pour les clients externes.

### Routes principales

```
/api/v1/data/*       → data-collector
/api/v1/predict/*    → predictive-ai
/api/v1/chat/*       → gen-ai-assistant
/health              → health checks
```

---

## Data Collector (Port 8001)

### POST /collect/satellite
Collecte des données satellite pour une zone.

**Request:**
```json
{
  "zone_id": "uuid",
  "date_range": {
    "start": "2025-10-01",
    "end": "2025-10-07"
  }
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "zone_id": "uuid",
    "ndvi": 0.75,
    "ndwi": 0.45,
    "capture_date": "2025-10-07T10:00:00Z"
  }
}
```

### POST /collect/weather
Collecte des données météo.

**Request:**
```json
{
  "zone_id": "uuid",
  "coordinates": {
    "lat": 48.8566,
    "lon": 2.3522
  }
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "temperature": 22.5,
    "humidity": 65,
    "precipitation": 0,
    "wind_speed": 15,
    "timestamp": "2025-10-07T10:00:00Z"
  }
}
```

### GET /data/latest/{zone_id}
Récupère les dernières données collectées.

**Response:**
```json
{
  "zone_id": "uuid",
  "weather": { /* ... */ },
  "satellite": { /* ... */ },
  "regulations": { /* ... */ }
}
```

---

## Predictive AI (Port 8002)

### POST /predict
Prédiction des besoins en eau.

**Request:**
```json
{
  "zone_id": "uuid",
  "prediction_days": 7
}
```

**Response:**
```json
{
  "zone_id": "uuid",
  "predictions": [
    {
      "date": "2025-10-08",
      "water_need_mm": 5.2,
      "confidence": 0.89
    },
    {
      "date": "2025-10-09",
      "water_need_mm": 4.8,
      "confidence": 0.87
    }
  ],
  "model_version": "v1.0.0"
}
```

### POST /train
Ré-entraînement du modèle.

**Request:**
```json
{
  "data_range": {
    "start": "2024-01-01",
    "end": "2025-10-01"
  },
  "hyperparameters": {
    "epochs": 100,
    "learning_rate": 0.001
  }
}
```

**Response:**
```json
{
  "status": "training_started",
  "job_id": "uuid",
  "estimated_duration": "30 minutes"
}
```

### GET /model/info
Informations sur le modèle actuel.

**Response:**
```json
{
  "version": "v1.0.0",
  "architecture": "LSTM",
  "trained_on": "2025-10-01",
  "metrics": {
    "rmse": 0.85,
    "mae": 0.62
  }
}
```

---

## Gen AI Assistant (Port 8003)

### POST /chat
Conversation avec le chatbot.

**Request:**
```json
{
  "user_id": "uuid",
  "message": "Quand dois-je arroser ma parcelle cette semaine ?",
  "zone_id": "uuid",
  "context": {
    "conversation_id": "uuid"
  }
}
```

**Response:**
```json
{
  "response": "Selon les prédictions, je recommande d'arroser mardi et vendredi...",
  "recommendations": [
    {
      "date": "2025-10-09",
      "action": "irrigation",
      "quantity_mm": 5.0
    }
  ],
  "confidence": 0.92,
  "conversation_id": "uuid"
}
```

### POST /recommend
Génération de recommandations sans conversation.

**Request:**
```json
{
  "zone_id": "uuid",
  "prediction_id": "uuid"
}
```

**Response:**
```json
{
  "recommendations": [
    {
      "date": "2025-10-09",
      "action": "irrigation",
      "quantity_mm": 5.0,
      "reason": "Prévision de déficit hydrique et absence de pluie"
    }
  ],
  "regulations_applied": [
    {
      "level": "vigilance",
      "description": "Restriction niveau 1: arrosage avant 9h ou après 20h"
    }
  ]
}
```

---

## Health Checks

Tous les services doivent exposer `/health`:

**Response:**
```json
{
  "status": "healthy",
  "service": "data-collector",
  "timestamp": "2025-10-07T10:00:00Z",
  "dependencies": {
    "database": "healthy",
    "external_apis": "healthy"
  }
}
```

---

## Codes d'erreur standardisés

| Code | Description |
|------|-------------|
| 200  | Success |
| 201  | Created |
| 400  | Bad Request (validation error) |
| 401  | Unauthorized |
| 403  | Forbidden |
| 404  | Not Found |
| 429  | Too Many Requests |
| 500  | Internal Server Error |
| 503  | Service Unavailable |

**Format d'erreur:**
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "zone_id is required",
    "details": { /* ... */ }
  }
}
```
