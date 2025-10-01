"""
Modèles de données pour la météo (OpenWeather)
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

from app.models.base import LocationModel


class CurrentWeatherData(BaseModel):
    """Données météo actuelles"""
    temperature: float = Field(..., description="Température en °C")
    feels_like: float = Field(..., description="Température ressentie en °C")
    humidity: int = Field(..., ge=0, le=100, description="Humidité relative en %")
    pressure: int = Field(..., description="Pression atmosphérique en hPa")
    precipitation_mm: float = Field(0.0, ge=0, description="Précipitations en mm (dernière heure)")
    wind_speed_kmh: float = Field(..., ge=0, description="Vitesse du vent en km/h")
    wind_direction: int = Field(..., ge=0, le=360, description="Direction du vent en degrés")
    cloud_cover: int = Field(..., ge=0, le=100, description="Couverture nuageuse en %")
    description: str = Field(..., description="Description météo")
    icon: Optional[str] = Field(None, description="Code icône météo")


class ForecastDayData(BaseModel):
    """Prévision météo pour un jour"""
    date: str = Field(..., description="Date au format YYYY-MM-DD")
    temp_min: float = Field(..., description="Température minimale en °C")
    temp_max: float = Field(..., description="Température maximale en °C")
    temp_avg: float = Field(..., description="Température moyenne en °C")
    precipitation_mm: float = Field(0.0, ge=0, description="Précipitations totales en mm")
    precipitation_probability: int = Field(..., ge=0, le=100, description="Probabilité de précipitations en %")
    humidity_avg: int = Field(..., ge=0, le=100, description="Humidité moyenne en %")
    wind_speed_kmh: float = Field(..., ge=0, description="Vitesse du vent en km/h")
    description: str = Field(..., description="Description météo")


class EvapotranspirationData(BaseModel):
    """Calcul d'évapotranspiration (estimé)"""
    et0_mm: float = Field(..., description="Évapotranspiration de référence (ET0) en mm/jour")
    method: str = Field("simplified_penman", description="Méthode de calcul utilisée")
    note: str = Field(
        "Calcul simplifié basé sur température et humidité",
        description="Note sur la méthode"
    )


class WeatherResponse(BaseModel):
    """Réponse complète pour la météo"""
    source: str = Field("openweather", description="Source des données")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage de la collecte")
    location: LocationModel = Field(..., description="Localisation")
    current: CurrentWeatherData = Field(..., description="Météo actuelle")
    evapotranspiration: Optional[EvapotranspirationData] = Field(None, description="Évapotranspiration estimée")


class WeatherForecastResponse(BaseModel):
    """Réponse pour les prévisions météo"""
    source: str = Field("openweather", description="Source des données")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Horodatage de la collecte")
    location: LocationModel = Field(..., description="Localisation")
    forecast: List[ForecastDayData] = Field(..., description="Prévisions sur 5 jours")
    summary: Optional[dict] = Field(None, description="Résumé des prévisions")
