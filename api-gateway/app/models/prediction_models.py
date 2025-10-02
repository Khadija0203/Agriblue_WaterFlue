# Pydantic Models for Prediction API
# AgriBlue WaterFlue API Gateway

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict
from datetime import datetime
from uuid import UUID

# ============================================================================
# REQUEST MODELS
# ============================================================================

class LocationRequest(BaseModel):
    """Request model for location-based predictions"""
    latitude: float = Field(..., ge=-90, le=90, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude in decimal degrees")
    city: Optional[str] = Field(None, description="City name (optional)")
    
    @validator('latitude')
    def validate_latitude(cls, v):
        if not -90 <= v <= 90:
            raise ValueError('Latitude must be between -90 and 90')
        return round(v, 6)
    
    @validator('longitude')
    def validate_longitude(cls, v):
        if not -180 <= v <= 180:
            raise ValueError('Longitude must be between -180 and 180')
        return round(v, 6)


class CropInfo(BaseModel):
    """Crop information for personalized predictions"""
    crop_type: str = Field(..., description="Crop type code (e.g., CORN, WHEAT, TOMATO)")
    planting_date: str = Field(..., description="Planting date (YYYY-MM-DD)")
    current_stage: Optional[str] = Field(None, description="Current growth stage")
    days_since_planting: Optional[int] = Field(None, description="Days since planting")
    variety: Optional[str] = Field(None, description="Crop variety")
    irrigation_system: Optional[str] = Field(None, description="Irrigation system type")


class PredictionRequest(BaseModel):
    """Request model for irrigation prediction"""
    # Location (can be coordinates or parcel_id)
    parcel_id: Optional[UUID] = Field(None, description="Parcel ID (if user is authenticated)")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    city: Optional[str] = None
    
    # Crop information (REQUIRED for personalized predictions)
    crop_info: Optional[CropInfo] = Field(None, description="Crop information for personalized irrigation")
    
    # Prediction parameters
    forecast_days: int = Field(default=7, ge=1, le=14, description="Number of days to predict (1-14)")
    use_fresh_data: bool = Field(default=False, description="Force fresh data collection (bypass cache)")
    
    @validator('latitude')
    def validate_location(cls, v, values):
        """Ensure either parcel_id or (latitude, longitude) is provided"""
        parcel_id = values.get('parcel_id')
        if not parcel_id and not v:
            raise ValueError('Either parcel_id or (latitude, longitude) must be provided')
        return v


# ============================================================================
# RESPONSE MODELS - Data Aggregation
# ============================================================================

class WeatherFeatures(BaseModel):
    """Weather data features for ML model"""
    temperature: float
    humidity: int
    pressure: int
    wind_speed: float
    cloudiness: int
    et0_daily: float  # Evapotranspiration
    forecast_5day: Optional[Dict] = None


class SoilFeatures(BaseModel):
    """Soil characteristics for ML model"""
    texture_class: str
    clay_percentage: float
    sand_percentage: float
    silt_percentage: float
    ph_water: float
    organic_carbon: float
    water_retention_capacity: str
    drainage_class: str


class SoilMoistureFeatures(BaseModel):
    """Current soil moisture status"""
    surface_moisture: float
    moisture_10cm: Optional[float]
    moisture_status: str  # dry, optimal, saturated
    moisture_layers: Optional[Dict] = None


class CropFeatures(BaseModel):
    """Crop-specific features for ML model"""
    crop_type: str
    crop_name: str
    crop_category: str
    
    # Growth stage information
    planting_date: str
    days_since_planting: int
    current_stage: str  # initial, development, mid, late, harvest
    
    # Crop coefficients (Kc) - FAO-56 methodology
    kc_initial: float
    kc_mid: float
    kc_end: float
    current_kc: float  # Current Kc based on growth stage
    
    # Water requirements
    optimal_soil_moisture_min: float
    optimal_soil_moisture_max: float
    root_depth_cm: int
    
    # Infrastructure
    irrigation_system: Optional[str] = None
    variety: Optional[str] = None


class RegulationFeatures(BaseModel):
    """Water usage regulations"""
    department: str
    restriction_level: str
    irrigation_allowed: bool
    summary: str


class AggregatedData(BaseModel):
    """Aggregated data from all sources"""
    location_id: UUID
    parcel_id: Optional[UUID] = Field(None, description="Parcel ID if prediction is for a specific parcel")
    weather: WeatherFeatures
    soil: SoilFeatures
    soil_moisture: SoilMoistureFeatures
    regulations: RegulationFeatures
    crop: Optional[CropFeatures] = Field(None, description="Crop-specific data for personalized predictions")
    data_timestamp: datetime
    is_fresh: bool = Field(description="True if data was freshly collected, False if from cache")


# ============================================================================
# RESPONSE MODELS - ML Predictions
# ============================================================================

class DailyIrrigationPrediction(BaseModel):
    """Irrigation prediction for a single day"""
    date: str
    day_index: int  # 0 = today, 1 = tomorrow, etc.
    
    # Predictions
    irrigation_needed_mm: float = Field(description="Predicted irrigation needed in mm")
    water_deficit_mm: float = Field(description="Predicted water deficit")
    confidence: float = Field(ge=0, le=1, description="Prediction confidence (0-1)")
    
    # Context
    predicted_temperature: float
    predicted_humidity: int
    predicted_rainfall_mm: float
    predicted_et0: float
    
    # Recommendation
    should_irrigate: bool
    irrigation_timing: str  # "morning", "evening", "not_needed"
    reason: str


class IrrigationPredictionResponse(BaseModel):
    """Complete irrigation prediction response"""
    prediction_id: UUID
    location_id: UUID
    latitude: float
    longitude: float
    city: Optional[str]
    
    # Aggregated input data
    current_data: AggregatedData
    
    # Predictions
    daily_predictions: List[DailyIrrigationPrediction]
    
    # Summary
    total_irrigation_needed_mm: float
    total_irrigation_days: int
    average_daily_need_mm: float
    
    # Alerts & Recommendations
    alerts: List[str] = Field(default_factory=list, description="Important alerts (restrictions, extreme weather, etc.)")
    recommendations: List[str] = Field(default_factory=list, description="Actionable recommendations")
    
    # Metadata
    prediction_timestamp: datetime
    model_version: str
    data_sources_used: List[str]


# ============================================================================
# ERROR MODELS
# ============================================================================

class ErrorDetail(BaseModel):
    """Detailed error information"""
    error_code: str
    message: str
    details: Optional[Dict] = None


class ErrorResponse(BaseModel):
    """Standard error response"""
    success: bool = False
    error: ErrorDetail
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# IA PREDICTION INPUT MODELS
# ============================================================================

class AIPredictionInput(BaseModel):
    """
    Format exact des données à envoyer à l'IA
    Basé sur les spécifications définies
    """
    # Informations culture
    culture: str = Field(..., description="Type de culture (maïs, tomate)")
    stade: str = Field(..., description="Stade de croissance (floraison, fructification, etc.)")
    jours_plantation: int = Field(..., description="Nombre de jours depuis plantation")
    
    # Données météorologiques
    temperature: float = Field(..., description="Température actuelle en °C")
    humidite_air: float = Field(..., description="Humidité de l'air en %")
    pluie_7j: float = Field(..., description="Cumul de pluie sur 7 jours en mm")
    
    # Données sol
    humidite_sol: float = Field(..., description="Humidité du sol en %")
    type_sol: str = Field(..., description="Type de sol (limoneux, argileux, sableux)")


class AITestRequest(BaseModel):
    """Requête de test pour l'IA avec des données prédéfinies"""
    use_sample_data: bool = Field(default=True, description="Utiliser les données d'exemple")
    culture: Optional[str] = Field("maïs", description="Culture à tester")
    custom_data: Optional[AIPredictionInput] = Field(None, description="Données personnalisées")
