# Prediction Routes
# AgriBlue WaterFlue API Gateway
# Main endpoint for irrigation predictions

from fastapi import APIRouter, HTTPException, status, Depends
from typing import List
import logging
import httpx
from datetime import datetime, timedelta
from uuid import uuid4

from app.config import settings
from app.models.prediction_models import (
    PredictionRequest,
    IrrigationPredictionResponse,
    DailyIrrigationPrediction,
    ErrorResponse
)
from app.services.data_service import data_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/predictions/irrigation",
    response_model=IrrigationPredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get irrigation predictions",
    description="Get AI-powered irrigation predictions for a specific location based on weather, soil, and moisture data"
)
async def predict_irrigation(request: PredictionRequest) -> IrrigationPredictionResponse:
    """
    Main endpoint for irrigation predictions.
    
    Flow:
    1. Get aggregated agricultural data (cached or fresh)
    2. Call Predictive AI microservice with features
    3. Process predictions and add recommendations
    4. Return complete prediction response
    
    Args:
        request: Location and prediction parameters
    
    Returns:
        IrrigationPredictionResponse: Complete prediction with daily breakdown
    """
    try:
        logger.info(f"🌱 Prediction request for ({request.latitude}, {request.longitude})")
        
        # Step 1: Get aggregated data (hybrid: cache or fresh)
        aggregated_data, is_fresh = await data_service.get_aggregated_data(
            latitude=request.latitude,
            longitude=request.longitude,
            city=request.city,
            force_fresh=request.use_fresh_data
        )
        
        logger.info(f"📊 Data retrieved: {'fresh' if is_fresh else 'cached'}")
        
        # Step 2: Prepare features for ML model
        # TODO: When Predictive AI is ready, send features to it
        # For now, we'll create mock predictions based on current data
        
        # Step 3: Call Predictive AI (TODO: implement when service is ready)
        daily_predictions = await _call_predictive_ai(
            aggregated_data=aggregated_data,
            forecast_days=request.forecast_days
        )
        
        # Step 4: Generate alerts and recommendations
        alerts = _generate_alerts(aggregated_data, daily_predictions)
        recommendations = _generate_recommendations(aggregated_data, daily_predictions)
        
        # Step 5: Calculate summary statistics
        total_irrigation_mm = sum(p.irrigation_needed_mm for p in daily_predictions)
        irrigation_days = sum(1 for p in daily_predictions if p.should_irrigate)
        avg_daily_need = total_irrigation_mm / len(daily_predictions) if daily_predictions else 0
        
        # Build response
        response = IrrigationPredictionResponse(
            prediction_id=uuid4(),
            location_id=aggregated_data.location_id,
            latitude=request.latitude,
            longitude=request.longitude,
            city=request.city,
            current_data=aggregated_data,
            daily_predictions=daily_predictions,
            total_irrigation_needed_mm=round(total_irrigation_mm, 2),
            total_irrigation_days=irrigation_days,
            average_daily_need_mm=round(avg_daily_need, 2),
            alerts=alerts,
            recommendations=recommendations,
            prediction_timestamp=datetime.utcnow(),
            model_version="1.0.0-mock",  # TODO: get from Predictive AI
            data_sources_used=["OpenWeather", "SoilGrids", "Sentinel-1", "VigiEau"]
        )
        
        logger.info(f"✅ Prediction complete: {irrigation_days} irrigation days, {total_irrigation_mm:.1f}mm total")
        return response
        
    except Exception as e:
        logger.error(f"❌ Prediction error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}"
        )


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def _call_predictive_ai(aggregated_data, forecast_days: int) -> List[DailyIrrigationPrediction]:
    """
    Call Predictive AI microservice for ML predictions.
    
    TODO: Replace with actual API call when Predictive AI service is ready.
    For now, returns mock predictions based on current data.
    """
    # Mock predictions based on current conditions
    predictions = []
    
    # Base calculations
    base_et0 = aggregated_data.weather.et0_daily
    current_moisture = aggregated_data.soil_moisture.surface_moisture
    
    for day_idx in range(forecast_days):
        date = datetime.utcnow() + timedelta(days=day_idx)
        
        # Simple heuristic (will be replaced by ML model)
        # ET0 varies slightly, moisture depletes over time
        predicted_et0 = base_et0 * (0.9 + day_idx * 0.02)  # Slight variation
        moisture_depletion = day_idx * 0.05  # 5% per day
        expected_moisture = max(0.1, current_moisture - moisture_depletion)
        
        # Water deficit calculation
        optimal_moisture = 0.35  # 35% is optimal for most crops
        water_deficit = max(0, (optimal_moisture - expected_moisture) * 100)  # mm
        
        # Irrigation needed
        irrigation_needed = max(0, water_deficit + predicted_et0 * 0.8)
        
        # Decision
        should_irrigate = irrigation_needed > 5.0  # Threshold: 5mm
        
        # Timing recommendation
        if should_irrigate:
            if aggregated_data.weather.temperature > 25:
                timing = "evening"
                reason = "High temperature - irrigate in evening to reduce evaporation"
            else:
                timing = "morning"
                reason = "Moderate temperature - morning irrigation recommended"
        else:
            timing = "not_needed"
            reason = "Soil moisture is adequate, no irrigation required"
        
        prediction = DailyIrrigationPrediction(
            date=date.strftime("%Y-%m-%d"),
            day_index=day_idx,
            irrigation_needed_mm=round(irrigation_needed, 2),
            water_deficit_mm=round(water_deficit, 2),
            confidence=0.75,  # Mock confidence
            predicted_temperature=aggregated_data.weather.temperature + day_idx * 0.5,
            predicted_humidity=aggregated_data.weather.humidity - day_idx * 2,
            predicted_rainfall_mm=0.0,  # TODO: extract from forecast
            predicted_et0=round(predicted_et0, 2),
            should_irrigate=should_irrigate,
            irrigation_timing=timing,
            reason=reason
        )
        
        predictions.append(prediction)
    
    return predictions


def _generate_alerts(aggregated_data, predictions: List[DailyIrrigationPrediction]) -> List[str]:
    """Generate important alerts based on data and predictions"""
    alerts = []
    
    # Water restrictions
    if not aggregated_data.regulations.irrigation_allowed:
        alerts.append(
            f"⚠️ RESTRICTION: {aggregated_data.regulations.summary}"
        )
    
    # Low soil moisture
    if aggregated_data.soil_moisture.moisture_status == "dry":
        alerts.append(
            "🌵 Low soil moisture detected - irrigation strongly recommended"
        )
    
    # High irrigation need
    total_need = sum(p.irrigation_needed_mm for p in predictions)
    if total_need > 50:
        alerts.append(
            f"💧 High water requirement: {total_need:.1f}mm over next {len(predictions)} days"
        )
    
    # Weather-based alerts
    if aggregated_data.weather.temperature > 30:
        alerts.append(
            "🌡️ High temperature alert - increased evapotranspiration expected"
        )
    
    return alerts


def _generate_recommendations(aggregated_data, predictions: List[DailyIrrigationPrediction]) -> List[str]:
    """Generate actionable recommendations"""
    recommendations = []
    
    # Soil-based recommendations
    if aggregated_data.soil.drainage_class == "poor":
        recommendations.append(
            "Consider improving drainage to prevent waterlogging"
        )
    
    if aggregated_data.soil.water_retention_capacity == "low":
        recommendations.append(
            "Add organic matter to improve water retention"
        )
    
    # Irrigation timing
    irrigation_days = [p for p in predictions if p.should_irrigate]
    if irrigation_days:
        evening_count = sum(1 for p in irrigation_days if p.irrigation_timing == "evening")
        if evening_count > len(irrigation_days) / 2:
            recommendations.append(
                "Irrigate primarily in the evening to minimize evaporation losses"
            )
    
    # Water conservation
    if aggregated_data.regulations.restriction_level != "none":
        recommendations.append(
            "Use water-efficient irrigation methods (drip, mulching) due to restrictions"
        )
    
    # Soil moisture monitoring
    recommendations.append(
        "Monitor soil moisture regularly to optimize irrigation timing"
    )
    
    return recommendations


@router.get(
    "/predictions/history",
    status_code=status.HTTP_200_OK,
    summary="Get prediction history",
    description="Get historical predictions for a location"
)
async def get_prediction_history(
    latitude: float,
    longitude: float,
    limit: int = 10
):
    """
    Retrieve historical predictions for a location.
    TODO: Implement when prediction storage is added to database.
    """
    return {
        "message": "Prediction history endpoint - to be implemented",
        "latitude": latitude,
        "longitude": longitude,
        "limit": limit
    }
