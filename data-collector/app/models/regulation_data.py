"""
Modèles de données pour les réglementations sur l'eau
"""

from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import Optional, List
from enum import Enum


class RestrictionLevel(str, Enum):
    """Niveaux de restriction d'eau"""
    NONE = "none"
    VIGILANCE = "vigilance"
    ALERTE = "alerte"
    ALERTE_RENFORCEE = "alerte_renforcee"
    CRISE = "crise"


class RestrictionType(str, Enum):
    """Types de restrictions"""
    IRRIGATION_AGRICOLE = "irrigation_agricole"
    ARROSAGE_JARDINS = "arrosage_jardins"
    LAVAGE_VEHICULES = "lavage_vehicules"
    REMPLISSAGE_PISCINES = "remplissage_piscines"
    PRELEVEMENTS_DIVERS = "prelevements_divers"


class RestrictionDetail(BaseModel):
    """Détail d'une restriction"""
    level: RestrictionLevel = Field(..., description="Niveau d'alerte")
    type: RestrictionType = Field(..., description="Type de restriction")
    description: str = Field(..., description="Description détaillée de la restriction")
    time_slots: Optional[str] = Field(None, description="Créneaux horaires autorisés (ex: '20h-8h')")
    days_allowed: Optional[str] = Field(None, description="Jours autorisés (ex: 'lundi, mercredi, vendredi')")
    reduction_percent: Optional[int] = Field(None, ge=0, le=100, description="Réduction demandée en %")
    effective_date: Optional[date] = Field(None, description="Date d'entrée en vigueur")
    end_date: Optional[date] = Field(None, description="Date de fin (si connue)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "level": "vigilance",
                "type": "irrigation_agricole",
                "description": "Irrigation autorisée uniquement entre 20h et 8h",
                "time_slots": "20h-8h",
                "effective_date": "2024-08-01"
            }
        }


class RegulationSource(BaseModel):
    """Source de l'information réglementaire"""
    name: str = Field(..., description="Nom de la source (Propluvia, Préfecture, etc.)")
    url: str = Field(..., description="URL de la source")
    last_updated: Optional[datetime] = Field(None, description="Dernière mise à jour de la source")
    reliability: str = Field("official", description="Fiabilité de la source")


class DepartmentRegulation(BaseModel):
    """Réglementation pour un département"""
    department: str = Field(..., description="Numéro de département")
    department_name: str = Field(..., description="Nom du département")
    current_level: RestrictionLevel = Field(..., description="Niveau d'alerte actuel global")
    restrictions: List[RestrictionDetail] = Field(..., description="Liste des restrictions en vigueur")
    sources: List[RegulationSource] = Field(..., description="Sources des informations")
    last_check: datetime = Field(default_factory=datetime.utcnow, description="Dernière vérification")
    cache_expires_at: datetime = Field(..., description="Date d'expiration du cache")


class RegulationResponse(BaseModel):
    """Réponse complète pour les réglementations"""
    source: str = Field("web_scraping", description="Source des données")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage de la collecte")
    location: dict = Field(..., description="Localisation (département/ville)")
    regulation: DepartmentRegulation = Field(..., description="Réglementation du département")
    summary: str = Field(..., description="Résumé textuel de la situation")
    irrigation_allowed: bool = Field(..., description="Irrigation autorisée actuellement")
    recommended_actions: Optional[List[str]] = Field(None, description="Actions recommandées")


class RegulationSummary(BaseModel):
    """Résumé simplifié des restrictions"""
    department: str = Field(..., description="Département")
    level: RestrictionLevel = Field(..., description="Niveau d'alerte")
    irrigation_status: str = Field(..., description="Statut irrigation (autorisé/restreint/interdit)")
    main_restriction: str = Field(..., description="Restriction principale")
    time_slots: Optional[str] = Field(None, description="Créneaux autorisés si applicable")
