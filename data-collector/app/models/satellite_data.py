"""
Modèles de données pour les indices satellite (AppliSat)
Uniquement indices calculés - PAS de traitement d'images
"""

from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import Optional

from app.models.base import LocationModel, BBoxModel


class SatelliteIndices(BaseModel):
    """Indices calculés à partir des images satellite"""
    ndvi: float = Field(..., ge=-1, le=1, description="NDVI - Normalized Difference Vegetation Index")
    evi: Optional[float] = Field(None, ge=-1, le=1, description="EVI - Enhanced Vegetation Index")
    ndwi: Optional[float] = Field(None, ge=-1, le=1, description="NDWI - Normalized Difference Water Index")
    lai: Optional[float] = Field(None, ge=0, description="LAI - Leaf Area Index")
    
    class Config:
        json_schema_extra = {
            "example": {
                "ndvi": 0.68,
                "evi": 0.55,
                "ndwi": 0.32,
                "lai": 3.2
            }
        }


class SatelliteMetadata(BaseModel):
    """Métadonnées de l'image satellite"""
    capture_date: date = Field(..., description="Date de capture de l'image")
    satellite: Optional[str] = Field(None, description="Satellite source (Sentinel-2, Landsat, etc.)")
    cloud_cover_percent: int = Field(..., ge=0, le=100, description="Couverture nuageuse en %")
    quality: str = Field(..., description="Qualité de l'image (good, fair, poor)")
    resolution_m: Optional[int] = Field(None, description="Résolution spatiale en mètres")


class SatelliteStatistics(BaseModel):
    """Statistiques sur les indices pour la zone"""
    mean: float = Field(..., description="Valeur moyenne")
    min: float = Field(..., description="Valeur minimale")
    max: float = Field(..., description="Valeur maximale")
    std: Optional[float] = Field(None, description="Écart-type")


class SatelliteDataResponse(BaseModel):
    """Réponse complète pour les données satellite"""
    source: str = Field("applisat", description="Source des données")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage de la collecte")
    location: LocationModel = Field(..., description="Localisation centrale")
    bbox: Optional[BBoxModel] = Field(None, description="Bounding box de la zone analysée")
    indices: SatelliteIndices = Field(..., description="Indices calculés")
    metadata: SatelliteMetadata = Field(..., description="Métadonnées de l'image")
    statistics: Optional[dict] = Field(None, description="Statistiques détaillées par indice")


class NDVIResponse(BaseModel):
    """Réponse spécifique pour NDVI"""
    source: str = Field("applisat", description="Source des données")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage de la collecte")
    location: LocationModel = Field(..., description="Localisation")
    bbox: BBoxModel = Field(..., description="Zone analysée")
    ndvi_mean: float = Field(..., ge=-1, le=1, description="NDVI moyen de la zone")
    ndvi_min: float = Field(..., ge=-1, le=1, description="NDVI minimal")
    ndvi_max: float = Field(..., ge=-1, le=1, description="NDVI maximal")
    capture_date: date = Field(..., description="Date de capture")
    cloud_cover_percent: int = Field(..., ge=0, le=100, description="Couverture nuageuse")
    interpretation: str = Field(..., description="Interprétation du NDVI")
    
    @property
    def vegetation_health(self) -> str:
        """Retourne l'état de santé de la végétation basé sur NDVI"""
        if self.ndvi_mean < 0.2:
            return "Très faible (sol nu, eau)"
        elif self.ndvi_mean < 0.4:
            return "Faible (végétation clairsemée)"
        elif self.ndvi_mean < 0.6:
            return "Modérée (végétation normale)"
        elif self.ndvi_mean < 0.8:
            return "Bonne (végétation dense)"
        else:
            return "Excellente (végétation très dense)"
