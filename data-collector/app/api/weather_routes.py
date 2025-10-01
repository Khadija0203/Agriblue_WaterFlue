"""
Routes API pour la collecte de données météorologiques
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from loguru import logger

from app.collectors.weather_collector import weather_collector
from app.models.weather_data import WeatherResponse, WeatherForecastResponse
from app.config import POITIERS_CONFIG

router = APIRouter(prefix="/weather", tags=["Météo"])


@router.get(
    "/current",
    response_model=WeatherResponse,
    summary="Météo actuelle pour une localisation",
    description="""
    Récupère les données météorologiques actuelles pour une localisation donnée.
    
    **Exemple avec Poitiers** (valeurs par défaut) :
    - Latitude: 46.5802
    - Longitude: 0.3404
    """
)
async def get_current_weather(
    latitude: float = Query(
        POITIERS_CONFIG["latitude"],
        ge=-90,
        le=90,
        description="Latitude en degrés décimaux"
    ),
    longitude: float = Query(
        POITIERS_CONFIG["longitude"],
        ge=-180,
        le=180,
        description="Longitude en degrés décimaux"
    ),
    city: str = Query(
        POITIERS_CONFIG["city"],
        description="Nom de la ville (pour affichage)"
    ),
    department: Optional[str] = Query(
        POITIERS_CONFIG["department"],
        description="Numéro de département"
    ),
    region: Optional[str] = Query(
        POITIERS_CONFIG["region"],
        description="Nom de la région"
    )
):
    """Récupère la météo actuelle"""
    try:
        logger.info(f"📡 Requête météo actuelle : {city} ({latitude}, {longitude})")
        
        result = await weather_collector.get_current_weather(
            latitude=latitude,
            longitude=longitude,
            city_name=city,
            department=department,
            region=region
        )
        
        return result
        
    except ValueError as e:
        logger.error(f"❌ Erreur de configuration: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Erreur collecte météo: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la collecte des données météo: {str(e)}"
        )


@router.get(
    "/forecast",
    response_model=WeatherForecastResponse,
    summary="Prévisions météo 5 jours",
    description="""
    Récupère les prévisions météorologiques sur 5 jours pour une localisation.
    
    Les prévisions incluent :
    - Températures min/max/moyenne
    - Précipitations prévues
    - Humidité et vent
    """
)
async def get_weather_forecast(
    latitude: float = Query(
        POITIERS_CONFIG["latitude"],
        ge=-90,
        le=90,
        description="Latitude en degrés décimaux"
    ),
    longitude: float = Query(
        POITIERS_CONFIG["longitude"],
        ge=-180,
        le=180,
        description="Longitude en degrés décimaux"
    ),
    city: str = Query(
        POITIERS_CONFIG["city"],
        description="Nom de la ville"
    ),
    department: Optional[str] = Query(
        POITIERS_CONFIG["department"],
        description="Numéro de département"
    ),
    region: Optional[str] = Query(
        POITIERS_CONFIG["region"],
        description="Nom de la région"
    ),
    days: int = Query(
        5,
        ge=1,
        le=5,
        description="Nombre de jours de prévisions (1-5)"
    )
):
    """Récupère les prévisions sur 5 jours"""
    try:
        logger.info(f"📡 Requête prévisions {days}j : {city} ({latitude}, {longitude})")
        
        result = await weather_collector.get_forecast(
            latitude=latitude,
            longitude=longitude,
            city_name=city,
            department=department,
            region=region,
            days=days
        )
        
        return result
        
    except ValueError as e:
        logger.error(f"❌ Erreur de configuration: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Erreur collecte prévisions: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la collecte des prévisions: {str(e)}"
        )


@router.get(
    "/poitiers/current",
    response_model=WeatherResponse,
    summary="Météo actuelle Poitiers (raccourci)",
    description="Raccourci pour récupérer la météo actuelle de Poitiers"
)
async def get_poitiers_current_weather():
    """Récupère la météo actuelle de Poitiers"""
    return await get_current_weather(
        latitude=POITIERS_CONFIG["latitude"],
        longitude=POITIERS_CONFIG["longitude"],
        city=POITIERS_CONFIG["city"],
        department=POITIERS_CONFIG["department"],
        region=POITIERS_CONFIG["region"]
    )


@router.get(
    "/poitiers/forecast",
    response_model=WeatherForecastResponse,
    summary="Prévisions Poitiers (raccourci)",
    description="Raccourci pour récupérer les prévisions 5 jours de Poitiers"
)
async def get_poitiers_forecast():
    """Récupère les prévisions de Poitiers"""
    return await get_weather_forecast(
        latitude=POITIERS_CONFIG["latitude"],
        longitude=POITIERS_CONFIG["longitude"],
        city=POITIERS_CONFIG["city"],
        department=POITIERS_CONFIG["department"],
        region=POITIERS_CONFIG["region"],
        days=5
    )
