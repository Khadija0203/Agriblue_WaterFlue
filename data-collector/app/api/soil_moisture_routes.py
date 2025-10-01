"""
Routes FastAPI pour l'humidité du sol
"""

from fastapi import APIRouter, HTTPException, Query
from app.collectors.soil_moisture_collector import soil_moisture_collector
from app.models.soil_moisture_data import SoilMoistureResponse
from app.config import POITIERS_CONFIG

router = APIRouter(prefix="/soil", tags=["Soil Moisture"])


@router.get(
    "/moisture",
    response_model=SoilMoistureResponse,
    summary="Obtenir l'humidité du sol pour une localisation",
    description="""
    Récupère les données d'humidité du sol en temps réel via Sentinel-1.
    
    Utilise les données radar SAR de Copernicus Sentinel-1 pour estimer
    l'humidité du sol dans les 5-10 premiers centimètres.
    
    **Sources de données:**
    - Sentinel-1 GRD (Ground Range Detected)
    - Polarisations VV et VH
    - Résolution: 10m
    - Fréquence de passage: 6-12 jours
    
    **Par défaut:** Poitiers (46.5802, 0.3404)
    """
)
async def get_soil_moisture(
    latitude: float = Query(
        default=POITIERS_CONFIG["latitude"],
        description="Latitude du point de mesure",
        ge=-90,
        le=90
    ),
    longitude: float = Query(
        default=POITIERS_CONFIG["longitude"],
        description="Longitude du point de mesure",
        ge=-180,
        le=180
    ),
    location_name: str = Query(
        default=None,
        description="Nom optionnel de la localisation"
    )
):
    """
    Endpoint générique pour récupérer l'humidité du sol.
    Accepte n'importe quelle coordonnée géographique.
    """
    try:
        result = await soil_moisture_collector.get_soil_moisture(
            latitude=latitude,
            longitude=longitude,
            location_name=location_name
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )


@router.get(
    "/poitiers/moisture",
    response_model=SoilMoistureResponse,
    summary="Obtenir l'humidité du sol pour Poitiers (MVP)",
    description="""
    Raccourci pour récupérer l'humidité du sol à Poitiers.
    
    **Zone pilote:** Poitiers, Vienne (86)
    - Latitude: 46.5802
    - Longitude: 0.3404
    
    Utilise les mêmes données Sentinel-1 que l'endpoint générique.
    """
)
async def get_poitiers_soil_moisture():
    """
    Raccourci Poitiers pour le MVP.
    """
    try:
        result = await soil_moisture_collector.get_soil_moisture(
            latitude=POITIERS_CONFIG["latitude"],
            longitude=POITIERS_CONFIG["longitude"],
            location_name=POITIERS_CONFIG["city"]
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )
