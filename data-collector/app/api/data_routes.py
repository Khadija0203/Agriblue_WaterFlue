"""
Data collection and storage routes.
Endpoint to collect all data types and save to PostgreSQL.
"""

from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors.regulation_collector import RegulationCollector
from app.collectors.soil_moisture_collector import SoilMoistureCollector
from app.collectors.soil_type_collector import SoilTypeCollector
from app.collectors.weather_collector import WeatherCollector
from app.config import POITIERS_CONFIG, settings
from app.db.database import get_db
from app.models.base import LocationModel
from app.models.db_models import (
    CollectedData,
    Location,
    RegulationData,
    SoilData,
    SoilMoistureData,
    WeatherData,
)

router = APIRouter()


# Pydantic models for responses
class DataCollectionRequest(BaseModel):
    """Request model for data collection"""
    
    city: str = POITIERS_CONFIG["city"]
    latitude: float = POITIERS_CONFIG["latitude"]
    longitude: float = POITIERS_CONFIG["longitude"]
    department: Optional[str] = POITIERS_CONFIG["department"]
    department_name: Optional[str] = POITIERS_CONFIG["department_name"]
    
    # Options to control which data to collect
    collect_weather: bool = True
    collect_soil_type: bool = True
    collect_soil_moisture: bool = True
    collect_regulations: bool = True


class DataCollectionResponse(BaseModel):
    """Response model for data collection"""
    
    collection_id: UUID
    location_id: UUID
    collection_timestamp: datetime
    collection_status: str
    collected_types: List[str]
    errors: List[Dict[str, str]]
    
    # IDs of collected data
    weather_data_id: Optional[UUID] = None
    soil_data_id: Optional[UUID] = None
    soil_moisture_data_id: Optional[UUID] = None
    regulation_data_id: Optional[UUID] = None
    
    message: str


async def get_or_create_location(
    db: AsyncSession,
    city: str,
    latitude: float,
    longitude: float,
    department: Optional[str] = None,
    department_name: Optional[str] = None,
) -> Location:
    """
    Get existing location or create new one.
    
    Args:
        db: Database session
        city: City name
        latitude: Latitude
        longitude: Longitude
        department: Department code
        department_name: Department name
    
    Returns:
        Location: Location object
    """
    # Try to find existing location by coordinates
    result = await db.execute(
        select(Location).where(
            Location.latitude == latitude,
            Location.longitude == longitude
        )
    )
    location = result.scalar_one_or_none()
    
    if location:
        logger.info(f"Using existing location: {location.city} (ID: {location.id})")
        return location
    
    # Create new location
    location = Location(
        city=city,
        latitude=latitude,
        longitude=longitude,
        department=department,
        department_name=department_name,
    )
    db.add(location)
    await db.flush()  # Get the ID without committing
    logger.info(f"Created new location: {location.city} (ID: {location.id})")
    
    return location


@router.post("/save", response_model=DataCollectionResponse)
async def collect_and_save_data(
    request: DataCollectionRequest = DataCollectionRequest(),
    db: AsyncSession = Depends(get_db),
) -> DataCollectionResponse:
    """
    Collect all agricultural data for a location and save to database.
    
    This endpoint:
    1. Collects weather data from OpenWeather API
    2. Collects soil type data from SoilGrids ISRIC
    3. Collects soil moisture data from Copernicus Sentinel-1
    4. Collects water usage regulations from VigiEau
    5. Saves all data to PostgreSQL in a single transaction
    
    Args:
        request: Data collection request with location info
        db: Database session (injected)
    
    Returns:
        DataCollectionResponse: Collection result with IDs and status
    """
    logger.info(f"🚀 Starting data collection for {request.city}")
    
    collected_types: List[str] = []
    errors: List[Dict[str, str]] = []
    
    try:
        # Get or create location
        location = await get_or_create_location(
            db=db,
            city=request.city,
            latitude=request.latitude,
            longitude=request.longitude,
            department=request.department,
            department_name=request.department_name,
        )
        
        location_model = LocationModel(
            city=request.city,
            latitude=request.latitude,
            longitude=request.longitude,
        )
        
        # Initialize collectors
        weather_collector = WeatherCollector()
        soil_type_collector = SoilTypeCollector()
        soil_moisture_collector = SoilMoistureCollector()
        regulation_collector = RegulationCollector()
        
        # IDs for collected data
        weather_data_id = None
        soil_data_id = None
        soil_moisture_data_id = None
        regulation_data_id = None
        
        # Collect weather data
        if request.collect_weather:
            try:
                logger.info("☁️ Collecting weather data...")
                weather_response = await weather_collector.get_current_weather(request.latitude, request.longitude)
                
                # Create WeatherData record
                weather_data = WeatherData(
                    location_id=location.id,
                    temperature=weather_response.current.temperature,
                    feels_like=weather_response.current.feels_like,
                    humidity=weather_response.current.humidity,
                    pressure=weather_response.current.pressure,
                    wind_speed=weather_response.current.wind_speed_kmh,
                    wind_direction=weather_response.current.wind_direction,
                    cloudiness=weather_response.current.cloud_cover,
                    weather_main=weather_response.current.description.split()[0] if weather_response.current.description else "Clear",
                    weather_description=weather_response.current.description,
                    et0_daily=weather_response.evapotranspiration.et0_mm if weather_response.evapotranspiration else None,
                    forecast_5day=None,  # Can be populated separately if needed
                    data_timestamp=weather_response.timestamp,
                )
                db.add(weather_data)
                await db.flush()
                weather_data_id = weather_data.id
                collected_types.append("weather")
                logger.info(f"✅ Weather data collected (ID: {weather_data_id})")
                
            except Exception as e:
                logger.error(f"❌ Failed to collect weather data: {e}")
                errors.append({"type": "weather", "error": str(e)})
        
        # Collect soil type data
        if request.collect_soil_type:
            try:
                logger.info("🌱 Collecting soil type data...")
                soil_response = await soil_type_collector.get_soil_type(request.latitude, request.longitude)
                
                # Create SoilData record
                soil_data = SoilData(
                    location_id=location.id,
                    texture_class=soil_response.soil_data.surface_layer.texture.name,
                    sand_percentage=soil_response.soil_data.surface_layer.texture.sand_percent,
                    silt_percentage=soil_response.soil_data.surface_layer.texture.silt_percent,
                    clay_percentage=soil_response.soil_data.surface_layer.texture.clay_percent,
                    ph_water=soil_response.soil_data.surface_layer.chemistry.ph,
                    organic_carbon=soil_response.soil_data.surface_layer.chemistry.organic_carbon_percent,
                    cec=soil_response.soil_data.surface_layer.chemistry.cec_cmol_kg,
                    nitrogen=None,  # Not provided by SoilGrids model
                    depth_layers=[soil_response.soil_data.surface_layer.dict(), soil_response.soil_data.root_zone_layer.dict()],
                    water_retention_capacity=soil_response.water_retention_capacity,
                    drainage_class="medium",  # Can be calculated based on texture
                    fertility_level="medium",  # Can be calculated based on organic carbon
                    data_timestamp=soil_response.timestamp,
                )
                db.add(soil_data)
                await db.flush()
                soil_data_id = soil_data.id
                collected_types.append("soil_type")
                logger.info(f"✅ Soil type data collected (ID: {soil_data_id})")
                
            except Exception as e:
                logger.error(f"❌ Failed to collect soil type data: {e}")
                errors.append({"type": "soil_type", "error": str(e)})
        
        # Collect soil moisture data
        if request.collect_soil_moisture:
            try:
                logger.info("💧 Collecting soil moisture data...")
                moisture_response = await soil_moisture_collector.get_soil_moisture(request.latitude, request.longitude)
                
                # Create SoilMoistureData record
                soil_moisture_data = SoilMoistureData(
                    location_id=location.id,
                    surface_moisture=moisture_response.moisture_data.surface_0_5cm.moisture_m3_m3,
                    moisture_10cm=None,  # Not provided by current collector
                    moisture_status=moisture_response.stress_level,
                    vv_backscatter=None,  # Would need to extract from raw Sentinel data
                    vh_backscatter=None,  # Would need to extract from raw Sentinel data
                    satellite_pass_time=moisture_response.moisture_data.measurement_date,
                    cloud_coverage=None,  # SAR doesn't have cloud coverage
                    moisture_layers=[moisture_response.moisture_data.surface_0_5cm.dict(), moisture_response.moisture_data.root_zone_0_100cm.dict()],
                    data_timestamp=moisture_response.timestamp,
                )
                db.add(soil_moisture_data)
                await db.flush()
                soil_moisture_data_id = soil_moisture_data.id
                collected_types.append("soil_moisture")
                logger.info(f"✅ Soil moisture data collected (ID: {soil_moisture_data_id})")
                
            except Exception as e:
                logger.error(f"❌ Failed to collect soil moisture data: {e}")
                errors.append({"type": "soil_moisture", "error": str(e)})
        
        # Collect regulation data
        if request.collect_regulations:
            try:
                logger.info("📋 Collecting regulation data...")
                regulation_response = await regulation_collector.get_regulations_by_department(
                    department=request.department or "86"
                )
                
                # Create RegulationData record
                # Convert all datetime objects to ISO strings for JSONB compatibility
                from datetime import datetime, date
                def convert_to_serializable(obj):
                    if isinstance(obj, (datetime, date)):
                        return obj.isoformat()
                    elif isinstance(obj, dict):
                        return {k: convert_to_serializable(v) for k, v in obj.items()}
                    elif isinstance(obj, list):
                        return [convert_to_serializable(item) for item in obj]
                    return obj
                
                # Convert all JSONB fields to ensure no datetime objects remain
                recommended_actions_json = convert_to_serializable(regulation_response.recommended_actions)
                restrictions_json = convert_to_serializable(
                    [r.dict() for r in regulation_response.regulation.restrictions] if regulation_response.regulation.restrictions else []
                )
                sources_json = convert_to_serializable(
                    [s.dict() for s in regulation_response.regulation.sources] if regulation_response.regulation.sources else []
                )
                
                regulation_data = RegulationData(
                    location_id=location.id,
                    department=regulation_response.regulation.department,
                    department_name=regulation_response.regulation.department_name,
                    restriction_level=regulation_response.regulation.current_level.value,
                    restrictions=restrictions_json,
                    sources=sources_json,
                    summary=regulation_response.summary,
                    irrigation_allowed=regulation_response.irrigation_allowed,
                    recommended_actions=recommended_actions_json,
                    last_check=regulation_response.regulation.last_check,
                    cache_expires_at=regulation_response.regulation.cache_expires_at,
                    data_timestamp=regulation_response.timestamp,
                )
                db.add(regulation_data)
                await db.flush()
                regulation_data_id = regulation_data.id
                collected_types.append("regulations")
                logger.info(f"✅ Regulation data collected (ID: {regulation_data_id})")
                
            except Exception as e:
                logger.error(f"❌ Failed to collect regulation data: {e}")
                errors.append({"type": "regulations", "error": str(e)})
        
        # Determine collection status
        collection_status = "complete"
        if len(errors) > 0:
            if len(collected_types) == 0:
                collection_status = "failed"
            else:
                collection_status = "partial"
        
        # Create CollectedData record (main table)
        collected_data = CollectedData(
            location_id=location.id,
            weather_data_id=weather_data_id,
            soil_data_id=soil_data_id,
            soil_moisture_data_id=soil_moisture_data_id,
            regulation_data_id=regulation_data_id,
            collection_timestamp=datetime.utcnow(),
            collection_status=collection_status,
            collected_types=collected_types,
            errors=errors if errors else None,
        )
        db.add(collected_data)
        await db.flush()
        
        # Commit transaction
        await db.commit()
        
        logger.info(f"✅ Data collection complete (ID: {collected_data.id}, Status: {collection_status})")
        
        return DataCollectionResponse(
            collection_id=collected_data.id,
            location_id=location.id,
            collection_timestamp=collected_data.collection_timestamp,
            collection_status=collection_status,
            collected_types=collected_types,
            errors=errors,
            weather_data_id=weather_data_id,
            soil_data_id=soil_data_id,
            soil_moisture_data_id=soil_moisture_data_id,
            regulation_data_id=regulation_data_id,
            message=f"Successfully collected {len(collected_types)}/{sum([request.collect_weather, request.collect_soil_type, request.collect_soil_moisture, request.collect_regulations])} data types",
        )
        
    except Exception as e:
        logger.error(f"❌ Critical error during data collection: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to collect and save data: {str(e)}"
        )


@router.get("/poitiers/save")
async def collect_poitiers_data(db: AsyncSession = Depends(get_db)) -> DataCollectionResponse:
    """
    Shortcut endpoint to collect all data for Poitiers with default configuration.
    
    Args:
        db: Database session (injected)
    
    Returns:
        DataCollectionResponse: Collection result
    """
    return await collect_and_save_data(
        request=DataCollectionRequest(),
        db=db,
    )
