"""
Modèles de données pour le type de sol (SoilGrids ISRIC)
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict

from app.models.base import LocationModel


class SoilTextureClass(BaseModel):
    """Classification texturale du sol"""
    name: str = Field(..., description="Nom de la classe (Loam, Clay, Sand, etc.)")
    clay_percent: float = Field(..., ge=0, le=100, description="Pourcentage d'argile")
    sand_percent: float = Field(..., ge=0, le=100, description="Pourcentage de sable")
    silt_percent: float = Field(..., ge=0, le=100, description="Pourcentage de limon")


class SoilChemistry(BaseModel):
    """Propriétés chimiques du sol"""
    ph: float = Field(..., ge=0, le=14, description="pH du sol")
    organic_carbon_percent: float = Field(..., ge=0, description="Carbone organique en %")
    cec_cmol_kg: Optional[float] = Field(None, description="Capacité d'échange cationique (cmol/kg)")


class SoilPhysicalProperties(BaseModel):
    """Propriétés physiques du sol"""
    bulk_density_kg_dm3: Optional[float] = Field(None, description="Densité apparente (kg/dm³)")
    coarse_fragments_percent: Optional[float] = Field(None, description="Fragments grossiers %")
    available_water_capacity: Optional[float] = Field(None, description="Réserve utile en eau (mm)")


class SoilDepthLayer(BaseModel):
    """Données sol pour une profondeur donnée"""
    depth_range: str = Field(..., description="Plage de profondeur (ex: 0-5cm, 0-30cm)")
    texture: SoilTextureClass = Field(..., description="Texture du sol")
    chemistry: SoilChemistry = Field(..., description="Propriétés chimiques")
    physical: Optional[SoilPhysicalProperties] = Field(None, description="Propriétés physiques")


class SoilTypeData(BaseModel):
    """Données complètes du type de sol"""
    surface_layer: SoilDepthLayer = Field(..., description="Couche de surface (0-5cm)")
    root_zone_layer: SoilDepthLayer = Field(..., description="Zone racinaire (0-30cm)")
    interpretation: str = Field(..., description="Interprétation agronomique")


class SoilTypeResponse(BaseModel):
    """Réponse complète pour le type de sol"""
    source: str = Field("soilgrids_isric", description="Source des données")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage de la collecte")
    location: LocationModel = Field(..., description="Localisation")
    soil_data: SoilTypeData = Field(..., description="Données pédologiques")
    metadata: Dict = Field(default_factory=dict, description="Métadonnées SoilGrids")
    
    @property
    def dominant_texture(self) -> str:
        """Retourne la texture dominante"""
        return self.soil_data.surface_layer.texture.name
    
    @property
    def is_suitable_for_irrigation(self) -> bool:
        """Indique si le sol est adapté à l'irrigation"""
        clay = self.soil_data.surface_layer.texture.clay_percent
        sand = self.soil_data.surface_layer.texture.sand_percent
        
        # Sol trop argileux (>60%) ou trop sableux (>80%) moins adapté
        if clay > 60 or sand > 80:
            return False
        return True
    
    @property
    def water_retention_capacity(self) -> str:
        """Capacité de rétention d'eau"""
        clay = self.soil_data.surface_layer.texture.clay_percent
        
        if clay > 40:
            return "high"  # Forte rétention
        elif clay > 20:
            return "medium"
        else:
            return "low"  # Faible rétention (sableux)
