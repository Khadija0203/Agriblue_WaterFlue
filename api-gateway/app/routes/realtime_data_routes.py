"""
Routes pour accéder aux données collectées en temps réel
Endpoints pour récupérer les données météo, sol, et environnementales
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Dict, Any, Optional
import logging
from datetime import datetime
import asyncpg
from ..config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/data", tags=["real-time-data"])

# Pool de connexions global
connection_pool = None

async def get_db_connection():
    """Dépendance pour obtenir une connexion à la base de données"""
    global connection_pool
    
    if connection_pool is None:
        db_url = f"postgresql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
        connection_pool = await asyncpg.create_pool(
            db_url,
            min_size=2,
            max_size=10,
            command_timeout=30
        )
    
    return connection_pool

@router.get("/latest", summary="Dernières données environnementales")
async def get_latest_data(
    location: str = Query(default="Poitiers", description="Ville pour laquelle récupérer les données"),
    pool = Depends(get_db_connection)
) -> Dict[str, Any]:
    """
    Récupère les dernières données collectées pour une localisation
    Inclut météo, humidité du sol, type de sol, et réglementation
    """
    try:
        async with pool.acquire() as connection:
            
            # Requête pour récupérer les dernières données
            query = """
            SELECT 
                l.city,
                l.latitude,
                l.longitude,
                l.department,
                -- Dernières données météo
                w.temperature,
                w.feels_like,
                w.humidity as air_humidity,
                w.pressure,
                w.wind_speed,
                w.wind_direction,
                w.cloudiness,
                w.weather_main,
                w.weather_description,
                w.et0_daily,
                w.data_timestamp as weather_timestamp,
                -- Dernières données d'humidité du sol
                sm.surface_moisture as soil_moisture_percent,
                sm.moisture_10cm,
                sm.moisture_status,
                sm.data_timestamp as soil_timestamp,
                -- Données de sol (type, texture)
                s.texture_class,
                s.sand_percentage,
                s.clay_percentage,
                s.silt_percentage,
                s.ph_water,
                s.water_retention_capacity,
                s.drainage_class,
                -- Réglementation
                r.restriction_level,
                r.irrigation_allowed,
                r.summary as regulation_summary,
                r.data_timestamp as regulation_timestamp
            FROM locations l
            LEFT JOIN LATERAL (
                SELECT * FROM weather_data 
                WHERE location_id = l.id 
                ORDER BY data_timestamp DESC 
                LIMIT 1
            ) w ON true
            LEFT JOIN LATERAL (
                SELECT * FROM soil_moisture_data 
                WHERE location_id = l.id 
                ORDER BY data_timestamp DESC 
                LIMIT 1
            ) sm ON true
            LEFT JOIN LATERAL (
                SELECT * FROM soil_data 
                WHERE location_id = l.id 
                ORDER BY data_timestamp DESC 
                LIMIT 1
            ) s ON true
            LEFT JOIN LATERAL (
                SELECT * FROM regulation_data 
                WHERE location_id = l.id 
                ORDER BY data_timestamp DESC 
                LIMIT 1
            ) r ON true
            WHERE LOWER(l.city) = LOWER($1)
            """
            
            result = await connection.fetchrow(query, location)
            
            if not result:
                raise HTTPException(
                    status_code=404, 
                    detail=f"Aucune donnée trouvée pour la localisation: {location}"
                )
            
            # Conversion en dictionnaire
            data = dict(result)
            
            # Formatage des données
            formatted_data = {
                "location": {
                    "city": data["city"],
                    "latitude": float(data["latitude"]) if data["latitude"] else None,
                    "longitude": float(data["longitude"]) if data["longitude"] else None,
                    "department": data["department"]
                },
                "weather": {
                    "temperature": float(data["temperature"]) if data["temperature"] else None,
                    "feels_like": float(data["feels_like"]) if data["feels_like"] else None,
                    "air_humidity": data["air_humidity"],
                    "pressure": data["pressure"],
                    "wind_speed": float(data["wind_speed"]) if data["wind_speed"] else None,
                    "wind_direction": data["wind_direction"],
                    "cloudiness": data["cloudiness"],
                    "weather_main": data["weather_main"],
                    "description": data["weather_description"],
                    "et0_daily": float(data["et0_daily"]) if data["et0_daily"] else None,
                    "timestamp": data["weather_timestamp"].isoformat() if data["weather_timestamp"] else None
                },
                "soil": {
                    "moisture_surface": float(data["soil_moisture_percent"]) if data["soil_moisture_percent"] else None,
                    "moisture_10cm": float(data["moisture_10cm"]) if data["moisture_10cm"] else None,
                    "moisture_status": data["moisture_status"],
                    "texture_class": data["texture_class"],
                    "sand_percentage": float(data["sand_percentage"]) if data["sand_percentage"] else None,
                    "clay_percentage": float(data["clay_percentage"]) if data["clay_percentage"] else None,
                    "silt_percentage": float(data["silt_percentage"]) if data["silt_percentage"] else None,
                    "ph": float(data["ph_water"]) if data["ph_water"] else None,
                    "water_retention": data["water_retention_capacity"],
                    "drainage": data["drainage_class"],
                    "timestamp": data["soil_timestamp"].isoformat() if data["soil_timestamp"] else None
                },
                "regulation": {
                    "restriction_level": data["restriction_level"],
                    "irrigation_allowed": data["irrigation_allowed"],
                    "summary": data["regulation_summary"],
                    "timestamp": data["regulation_timestamp"].isoformat() if data["regulation_timestamp"] else None
                },
                "retrieved_at": datetime.now().isoformat()
            }
            
            return {
                "status": "success",
                "data": formatted_data
            }
            
    except Exception as e:
        logger.error(f"❌ Erreur récupération données: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/weather/history", summary="Historique météorologique")
async def get_weather_history(
    location: str = Query(default="Poitiers", description="Ville"),
    days: int = Query(default=7, ge=1, le=30, description="Nombre de jours d'historique"),
    pool = Depends(get_db_connection)
) -> Dict[str, Any]:
    """Récupère l'historique météorologique des N derniers jours"""
    try:
        async with pool.acquire() as connection:
            
            query = """
            SELECT 
                wd.data_timestamp,
                wd.temperature,
                wd.feels_like,
                wd.humidity,
                wd.pressure,
                wd.wind_speed,
                wd.weather_main,
                wd.weather_description,
                wd.et0_daily
            FROM weather_data wd
            JOIN locations l ON wd.location_id = l.id
            WHERE LOWER(l.city) = LOWER($1)
            AND wd.data_timestamp >= NOW() - INTERVAL '%s days'
            ORDER BY wd.data_timestamp DESC
            """ % days
            
            results = await connection.fetch(query, location)
            
            if not results:
                raise HTTPException(
                    status_code=404,
                    detail=f"Aucun historique météo trouvé pour {location}"
                )
            
            history = []
            for row in results:
                history.append({
                    "timestamp": row["data_timestamp"].isoformat(),
                    "temperature": float(row["temperature"]) if row["temperature"] else None,
                    "feels_like": float(row["feels_like"]) if row["feels_like"] else None,
                    "humidity": row["humidity"],
                    "pressure": row["pressure"],
                    "wind_speed": float(row["wind_speed"]) if row["wind_speed"] else None,
                    "weather": row["weather_main"],
                    "description": row["weather_description"],
                    "et0_daily": float(row["et0_daily"]) if row["et0_daily"] else None
                })
            
            return {
                "status": "success",
                "location": location,
                "period_days": days,
                "data_points": len(history),
                "history": history
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur historique météo: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/soil/trends", summary="Tendances humidité du sol")
async def get_soil_moisture_trends(
    location: str = Query(default="Poitiers", description="Ville"),
    days: int = Query(default=7, ge=1, le=30, description="Nombre de jours"),
    pool = Depends(get_db_connection)
) -> Dict[str, Any]:
    """Analyse les tendances d'humidité du sol"""
    try:
        async with pool.acquire() as connection:
            
            query = """
            SELECT 
                sm.data_timestamp,
                sm.surface_moisture,
                sm.moisture_10cm,
                sm.moisture_status
            FROM soil_moisture_data sm
            JOIN locations l ON sm.location_id = l.id
            WHERE LOWER(l.city) = LOWER($1)
            AND sm.data_timestamp >= NOW() - INTERVAL '%s days'
            ORDER BY sm.data_timestamp DESC
            """ % days
            
            results = await connection.fetch(query, location)
            
            if not results:
                raise HTTPException(
                    status_code=404,
                    detail=f"Aucune donnée d'humidité trouvée pour {location}"
                )
            
            trends = []
            moistures = []
            
            for row in results:
                surface_moisture = float(row["surface_moisture"]) if row["surface_moisture"] else None
                trends.append({
                    "timestamp": row["data_timestamp"].isoformat(),
                    "surface_moisture": surface_moisture,
                    "moisture_10cm": float(row["moisture_10cm"]) if row["moisture_10cm"] else None,
                    "status": row["moisture_status"]
                })
                
                if surface_moisture is not None:
                    moistures.append(surface_moisture)
            
            # Analyse de tendance simple
            trend_analysis = {}
            if len(moistures) >= 2:
                recent_avg = sum(moistures[:5]) / min(5, len(moistures)) if moistures else 0
                older_avg = sum(moistures[-5:]) / min(5, len(moistures)) if moistures else 0
                
                if recent_avg > older_avg + 0.05:
                    trend_analysis = {
                        "trend": "increasing",
                        "message": "L'humidité du sol augmente",
                        "change": round(recent_avg - older_avg, 3)
                    }
                elif recent_avg < older_avg - 0.05:
                    trend_analysis = {
                        "trend": "decreasing", 
                        "message": "L'humidité du sol diminue",
                        "change": round(recent_avg - older_avg, 3)
                    }
                else:
                    trend_analysis = {
                        "trend": "stable",
                        "message": "L'humidité du sol est stable",
                        "change": round(recent_avg - older_avg, 3)
                    }
                
                trend_analysis.update({
                    "current_moisture": moistures[0] if moistures else None,
                    "average_moisture": round(sum(moistures) / len(moistures), 3) if moistures else None
                })
            
            return {
                "status": "success",
                "location": location,
                "period_days": days,
                "data_points": len(trends),
                "trends": trends,
                "analysis": trend_analysis
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur tendances sol: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/summary", summary="Résumé données environnementales")
async def get_environmental_summary(
    location: str = Query(default="Poitiers", description="Ville"),
    pool = Depends(get_db_connection)
) -> Dict[str, Any]:
    """Résumé condensé des conditions environnementales actuelles"""
    try:
        # Récupération des dernières données
        latest = await get_latest_data(location, pool)
        
        if latest["status"] != "success":
            raise HTTPException(status_code=404, detail="Données non disponibles")
        
        data = latest["data"]
        
        # Calcul d'un score d'irrigation (0-100)
        irrigation_score = 50  # Neutre par défaut
        
        # Facteurs météo
        if data["weather"]["temperature"]:
            if data["weather"]["temperature"] > 25:
                irrigation_score += 10
            elif data["weather"]["temperature"] < 10:
                irrigation_score -= 10
        
        if data["weather"]["air_humidity"]:
            if data["weather"]["air_humidity"] < 40:
                irrigation_score += 15
            elif data["weather"]["air_humidity"] > 80:
                irrigation_score -= 10
        
        # Facteurs sol
        if data["soil"]["moisture_surface"]:
            soil_moisture = data["soil"]["moisture_surface"]
            if soil_moisture < 25:
                irrigation_score += 25
            elif soil_moisture > 70:
                irrigation_score -= 20
        
        # Contraintes réglementaires
        if not data["regulation"]["irrigation_allowed"]:
            irrigation_score = 0
        
        # Limitation du score
        irrigation_score = max(0, min(100, irrigation_score))
        
        # Détermination de la recommandation
        if irrigation_score >= 75:
            recommendation = "Irrigation fortement recommandée"
            action = "irrigate_now"
        elif irrigation_score >= 50:
            recommendation = "Irrigation conseillée"
            action = "irrigate_soon"
        elif irrigation_score >= 25:
            recommendation = "Surveillance recommandée"
            action = "monitor"
        else:
            recommendation = "Pas d'irrigation nécessaire"
            action = "wait"
        
        return {
            "status": "success",
            "location": location,
            "summary": {
                "irrigation_score": irrigation_score,
                "recommendation": recommendation,
                "action": action,
                "conditions": {
                    "temperature": data["weather"]["temperature"],
                    "air_humidity": data["weather"]["air_humidity"],
                    "soil_moisture": data["soil"]["moisture_surface"],
                    "weather": data["weather"]["weather_main"],
                    "irrigation_allowed": data["regulation"]["irrigation_allowed"]
                },
                "last_updated": data["weather"]["timestamp"] or data["soil"]["timestamp"]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur résumé environnemental: {e}")
        raise HTTPException(status_code=500, detail=str(e))