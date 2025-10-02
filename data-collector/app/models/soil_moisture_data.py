"""
Modèles de données pour l'humidité du sol (Copernicus Sentinel-1)
"""

from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import Optional

from app.models.base import LocationModel, BBoxModel


class SoilMoistureLayer(BaseModel):
    """Humidité du sol pour une profondeur"""
    depth_description: str = Field(..., description="Description de la profondeur")
    moisture_m3_m3: float = Field(..., ge=0, le=1, description="Humidité volumétrique (m³/m³)")
    saturation_percent: float = Field(..., ge=0, le=100, description="Pourcentage de saturation")


class SoilMoistureData(BaseModel):
    """Données d'humidité du sol"""
    surface_0_5cm: SoilMoistureLayer = Field(..., description="Humidité de surface (0-5cm)")
    root_zone_0_100cm: SoilMoistureLayer = Field(..., description="Zone racinaire (0-100cm)")
    measurement_date: date = Field(..., description="Date de mesure")
    quality: str = Field(..., description="Qualité de la mesure (good/medium/poor)")


class SoilMoistureResponse(BaseModel):
    """Réponse complète pour l'humidité du sol"""
    source: str = Field("copernicus_sentinel1", description="Source des données")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage de la collecte")
    location: LocationModel = Field(..., description="Localisation centrale")
    bbox: Optional[BBoxModel] = Field(None, description="Zone analysée")
    moisture_data: SoilMoistureData = Field(..., description="Données d'humidité")
    interpretation: str = Field(..., description="Interprétation de l'état hydrique")
    
    @property
    def stress_level(self) -> str:
        """Niveau de stress hydrique"""
        root_moisture = self.moisture_data.root_zone_0_100cm.moisture_m3_m3
        
        if root_moisture < 0.15:
            return "severe"  # Stress sévère
        elif root_moisture < 0.25:
            return "moderate"  # Stress modéré
        elif root_moisture < 0.35:
            return "low"  # Léger stress
        else:
            return "none"  # Pas de stress
    
    @property
    def irrigation_priority(self) -> str:
        """Priorité d'irrigation"""
        stress = self.stress_level
        
        if stress == "severe":
            return "urgent"
        elif stress == "moderate":
            return "high"
        elif stress == "low":
            return "medium"
        else:
            return "low"


class SoilMoistureSummary(BaseModel):
    """Résumé simplifié de l'humidité du sol"""
    surface_moisture: float = Field(..., description="Humidité de surface (m³/m³)")
    root_zone_moisture: float = Field(..., description="Humidité zone racinaire (m³/m³)")
    stress_level: str = Field(..., description="Niveau de stress (none/low/moderate/severe)")
    irrigation_needed: bool = Field(..., description="Irrigation nécessaire")
    measurement_date: date = Field(..., description="Date de mesure")
