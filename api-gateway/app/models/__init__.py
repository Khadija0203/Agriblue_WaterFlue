# Models package
from app.models.prediction_models import (
    LocationRequest,
    CropInfo,
    PredictionRequest,
    WeatherFeatures,
    SoilFeatures,
    SoilMoistureFeatures,
    CropFeatures,
    RegulationFeatures,
    AggregatedData,
    DailyIrrigationPrediction,
    IrrigationPredictionResponse,
    ErrorDetail,
    ErrorResponse
)

__all__ = [
    "LocationRequest",
    "CropInfo",
    "PredictionRequest",
    "WeatherFeatures",
    "SoilFeatures",
    "SoilMoistureFeatures",
    "CropFeatures",
    "RegulationFeatures",
    "AggregatedData",
    "DailyIrrigationPrediction",
    "IrrigationPredictionResponse",
    "ErrorDetail",
    "ErrorResponse"
]
