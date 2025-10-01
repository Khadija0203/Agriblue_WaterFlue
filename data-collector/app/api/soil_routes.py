"""
Routes API pour la collecte de données de type de sol
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from loguru import logger

from app.collectors.soil_type_collector import soil_type_collector
from app.models.soil_data import SoilTypeResponse
from app.config import POITIERS_CONFIG

router = APIRouter(prefix="/soil", tags=["Sol"])


@router.get(
    "/type",
    response_model=SoilTypeResponse,
    summary="Type de sol pour une localisation",
    description="""
    Récupère les données pédologiques (type de sol) via SoilGrids ISRIC.
    
    **Données collectées** :
    - Texture (argile, sable, limon)
    - pH du sol
    - Carbone organique
    - Profondeurs : surface (0-5cm) et zone racinaire (0-30cm)
    
    **Source** : SoilGrids 2.0 (résolution 250m)
    **Gratuit** : Pas de clé API nécessaire
    **Cache** : Données statiques mise en cache permanent
    """
)
async def get_soil_type(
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
    """Récupère le type de sol"""
    try:
        logger.info(f"📡 Requête type de sol : {city} ({latitude}, {longitude})")
        
        result = await soil_type_collector.get_soil_type(
            latitude=latitude,
            longitude=longitude,
            city_name=city,
            department=department,
            region=region
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Erreur collecte type de sol: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la collecte du type de sol: {str(e)}"
        )


@router.get(
    "/poitiers/type",
    response_model=SoilTypeResponse,
    summary="Type de sol Poitiers (raccourci)",
    description="Raccourci pour récupérer le type de sol de Poitiers"
)
async def get_poitiers_soil_type():
    """Récupère le type de sol de Poitiers"""
    return await get_soil_type(
        latitude=POITIERS_CONFIG["latitude"],
        longitude=POITIERS_CONFIG["longitude"],
        city=POITIERS_CONFIG["city"],
        department=POITIERS_CONFIG["department"],
        region=POITIERS_CONFIG["region"]
    )
