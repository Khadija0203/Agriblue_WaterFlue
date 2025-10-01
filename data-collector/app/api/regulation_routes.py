"""
Routes API pour les réglementations sur l'eau
"""

from fastapi import APIRouter, Query, HTTPException
from loguru import logger

from app.config import settings, POITIERS_CONFIG
from app.collectors.regulation_collector import regulation_collector
from app.models.regulation_data import RegulationResponse

router = APIRouter(prefix="/regulations", tags=["Regulations"])


@router.get("", response_model=RegulationResponse)
async def get_regulations(
    department: str = Query(
        default=POITIERS_CONFIG["department"],
        description="Numéro de département (ex: 86 pour la Vienne)",
        example="86"
    ),
    city: str = Query(
        default=None,
        description="Nom de la ville (optionnel)",
        example="Poitiers"
    )
):
    """
    Récupère les réglementations sur l'eau pour un département
    
    Source: Propluvia (site officiel du gouvernement français)
    
    Niveaux de restriction:
    - **none**: Aucune restriction
    - **vigilance**: Appel à la vigilance, usage responsable
    - **alerte**: Restrictions modérées (horaires, jours limités)
    - **alerte_renforcee**: Restrictions importantes (réduction 50%)
    - **crise**: Restrictions maximales (irrigation quasi-interdite)
    
    Cache: 24 heures (les restrictions changent rarement)
    """
    try:
        logger.info(f"📋 Demande réglementations pour département {department}")
        
        result = await regulation_collector.get_regulations_by_department(
            department=department,
            department_name=city
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Erreur récupération réglementations: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la récupération des réglementations: {str(e)}"
        )


@router.get("/poitiers", response_model=RegulationResponse)
async def get_regulations_poitiers():
    """
    Raccourci: Réglementations pour Poitiers (département 86 - Vienne)
    
    Équivalent à `/regulations?department=86&city=Poitiers`
    """
    try:
        logger.info("📋 Demande réglementations pour Poitiers")
        
        result = await regulation_collector.get_regulations_by_department(
            department=POITIERS_CONFIG["department"],
            department_name="Poitiers"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Erreur récupération réglementations Poitiers: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la récupération des réglementations: {str(e)}"
        )
