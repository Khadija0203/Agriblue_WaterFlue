"""
Modèles de base et communs pour le Data Collector
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any


class LocationModel(BaseModel):
    """Modèle de localisation géographique"""
    city: str = Field(..., description="Nom de la ville")
    latitude: float = Field(..., ge=-90, le=90, description="Latitude en degrés décimaux")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude en degrés décimaux")
    department: Optional[str] = Field(None, description="Numéro de département")
    department_name: Optional[str] = Field(None, description="Nom du département")
    region: Optional[str] = Field(None, description="Nom de la région")


class BBoxModel(BaseModel):
    """Modèle de bounding box pour zone géographique"""
    min_lat: float = Field(..., ge=-90, le=90, description="Latitude minimale")
    min_lon: float = Field(..., ge=-180, le=180, description="Longitude minimale")
    max_lat: float = Field(..., ge=-90, le=90, description="Latitude maximale")
    max_lon: float = Field(..., ge=-180, le=180, description="Longitude maximale")


class DataSourceResponse(BaseModel):
    """Modèle de réponse générique pour une source de données"""
    source: str = Field(..., description="Nom de la source de données")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage de la collecte")
    location: LocationModel = Field(..., description="Localisation des données")
    success: bool = Field(True, description="Statut de la collecte")
    error: Optional[str] = Field(None, description="Message d'erreur si échec")
    data: Optional[Dict[str, Any]] = Field(None, description="Données collectées")


class APIErrorResponse(BaseModel):
    """Modèle de réponse d'erreur standardisé"""
    error: str = Field(..., description="Type d'erreur")
    message: str = Field(..., description="Message d'erreur détaillé")
    source: Optional[str] = Field(None, description="Source de l'erreur")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage de l'erreur")


class HealthCheckResponse(BaseModel):
    """Modèle de réponse pour le health check"""
    status: str = Field(..., description="Statut du service (healthy/unhealthy)")
    service: str = Field(..., description="Nom du service")
    version: str = Field(..., description="Version du service")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage")
    apis_configured: Optional[Dict[str, bool]] = Field(None, description="Statut des APIs externes")
