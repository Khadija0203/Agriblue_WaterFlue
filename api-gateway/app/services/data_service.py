# Data Service - Hybrid Data Retrieval
# AgriBlue WaterFlue API Gateway
# Strategy: Use cached data if recent (<1h), otherwise fetch fresh data

import logging
from typing import Optional, Tuple
from datetime import datetime, timedelta
from uuid import UUID
import httpx
from sqlalchemy import select, and_, func, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config import settings
from app.models.prediction_models import (
    AggregatedData,
    WeatherFeatures,
    SoilFeatures,
    SoilMoistureFeatures,
    RegulationFeatures
)

logger = logging.getLogger(__name__)

# Database engine
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_size=10,
    max_overflow=20
)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class DataService:
    """Service for retrieving agricultural data (hybrid: cache + fresh collection)"""
    
    def __init__(self):
        self.data_collector_url = settings.data_collector_url
        self.cache_ttl = timedelta(seconds=settings.cache_ttl_seconds)
        self.http_client = httpx.AsyncClient(timeout=settings.request_timeout)
    
    async def close(self):
        """Close HTTP client"""
        await self.http_client.aclose()
    
    # ========================================================================
    # PUBLIC API
    # ========================================================================
    
    async def get_aggregated_data(
        self, 
        latitude: float, 
        longitude: float,
        city: Optional[str] = None,
        force_fresh: bool = False
    ) -> Tuple[AggregatedData, bool]:
        """
        Get aggregated agricultural data for a location.
        
        Strategy:
        1. Check if recent data exists in database (< cache_ttl)
        2. If YES and not force_fresh → use cached data (fast)
        3. If NO or force_fresh → collect fresh data via Data Collector
        
        Returns:
            Tuple[AggregatedData, is_fresh]
            - AggregatedData: The complete agricultural data
            - is_fresh: True if freshly collected, False if from cache
        """
        logger.info(f"📊 Getting data for ({latitude}, {longitude}), force_fresh={force_fresh}")
        
        # Step 1: Try to get recent cached data
        if not force_fresh:
            cached_data = await self._get_cached_data(latitude, longitude)
            if cached_data:
                logger.info("✅ Using cached data (< 1h old)")
                return cached_data, False
        
        # Step 2: No recent data or force_fresh → collect fresh data
        logger.info("🔄 No recent cache, collecting fresh data...")
        fresh_data = await self._collect_fresh_data(latitude, longitude, city)
        
        return fresh_data, True
    
    # ========================================================================
    # PRIVATE METHODS - Database Queries
    # ========================================================================
    
    async def _get_cached_data(
        self, 
        latitude: float, 
        longitude: float
    ) -> Optional[AggregatedData]:
        """
        Query database for recent complete data collection.
        Uses the latest_complete_data view or direct JOIN.
        """
        try:
            async with AsyncSessionLocal() as session:
                # Calculate freshness threshold
                threshold = datetime.utcnow() - self.cache_ttl
                
                # Query for latest complete data collection
                query = text("""
                    SELECT 
                        cd.id as collection_id,
                        cd.location_id,
                        cd.collection_timestamp,
                        
                        -- Weather data
                        wd.temperature, wd.humidity, wd.pressure, wd.wind_speed, 
                        wd.cloudiness, wd.et0_daily, wd.forecast_5day,
                        
                        -- Soil data
                        sd.texture_class, sd.clay_percentage, sd.sand_percentage, 
                        sd.silt_percentage, sd.ph_water, sd.organic_carbon,
                        sd.water_retention_capacity, sd.drainage_class,
                        
                        -- Soil moisture data
                        smd.surface_moisture, smd.moisture_10cm, smd.moisture_status,
                        smd.moisture_layers,
                        
                        -- Regulation data
                        rd.department, rd.restriction_level, rd.irrigation_allowed,
                        rd.summary
                        
                    FROM collected_data cd
                    JOIN locations l ON cd.location_id = l.id
                    LEFT JOIN weather_data wd ON cd.weather_data_id = wd.id
                    LEFT JOIN soil_data sd ON cd.soil_data_id = sd.id
                    LEFT JOIN soil_moisture_data smd ON cd.soil_moisture_data_id = smd.id
                    LEFT JOIN regulation_data rd ON cd.regulation_data_id = rd.id
                    
                    WHERE cd.collection_status = 'complete'
                    AND l.latitude = :lat
                    AND l.longitude = :lon
                    AND cd.collection_timestamp >= :threshold
                    
                    ORDER BY cd.collection_timestamp DESC
                    LIMIT 1
                """)
                
                result = await session.execute(
                    query, 
                    {"lat": latitude, "lon": longitude, "threshold": threshold}
                )
                row = result.fetchone()
                
                if not row:
                    logger.info(f"❌ No cached data found within {self.cache_ttl}")
                    return None
                
                # Convert database row to AggregatedData model
                aggregated_data = AggregatedData(
                    location_id=row.location_id,
                    weather=WeatherFeatures(
                        temperature=row.temperature,
                        humidity=row.humidity,
                        pressure=row.pressure,
                        wind_speed=row.wind_speed,
                        cloudiness=row.cloudiness,
                        et0_daily=row.et0_daily,
                        forecast_5day=row.forecast_5day
                    ),
                    soil=SoilFeatures(
                        texture_class=row.texture_class,
                        clay_percentage=row.clay_percentage,
                        sand_percentage=row.sand_percentage,
                        silt_percentage=row.silt_percentage,
                        ph_water=row.ph_water,
                        organic_carbon=row.organic_carbon,
                        water_retention_capacity=row.water_retention_capacity,
                        drainage_class=row.drainage_class
                    ),
                    soil_moisture=SoilMoistureFeatures(
                        surface_moisture=row.surface_moisture,
                        moisture_10cm=row.moisture_10cm,
                        moisture_status=row.moisture_status,
                        moisture_layers=row.moisture_layers
                    ),
                    regulations=RegulationFeatures(
                        department=row.department,
                        restriction_level=row.restriction_level,
                        irrigation_allowed=row.irrigation_allowed,
                        summary=row.summary
                    ),
                    data_timestamp=row.collection_timestamp,
                    is_fresh=False
                )
                
                logger.info(f"✅ Found cached data from {row.collection_timestamp}")
                return aggregated_data
                
        except Exception as e:
            logger.error(f"❌ Error querying cached data: {e}")
            return None
    
    # ========================================================================
    # PRIVATE METHODS - Fresh Data Collection
    # ========================================================================
    
    async def _collect_fresh_data(
        self, 
        latitude: float, 
        longitude: float,
        city: Optional[str] = None
    ) -> AggregatedData:
        """
        Collect fresh data by calling the Data Collector microservice.
        This will trigger:
        1. External API calls (OpenWeather, SoilGrids, Sentinel, VigiEau)
        2. Data persistence in PostgreSQL
        3. Return complete aggregated data
        """
        try:
            # Determine endpoint based on city
            if city and city.lower() == "poitiers":
                endpoint = f"{self.data_collector_url}/api/v1/data/poitiers/save"
                response = await self.http_client.post(endpoint)
            else:
                # Generic location endpoint
                endpoint = f"{self.data_collector_url}/api/v1/data/collect"
                payload = {
                    "latitude": latitude,
                    "longitude": longitude,
                    "city": city
                }
                response = await self.http_client.post(endpoint, json=payload)
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Fresh data collected: {data.get('collection_status')}")
            
            # Extract data from response
            location_id = UUID(data["location_id"])
            
            # Parse weather data
            weather_data = data.get("weather", {})
            current_weather = weather_data.get("current", {})
            
            # Parse soil data
            soil_data = data.get("soil", {})
            surface_layer = soil_data.get("surface_layer", {})
            texture = surface_layer.get("texture", {})
            chemistry = surface_layer.get("chemistry", {})
            
            # Parse soil moisture data
            moisture_data = data.get("moisture", {})
            surface_moisture_data = moisture_data.get("surface_0_5cm", {})
            root_zone_data = moisture_data.get("root_zone_0_100cm", {})
            
            # Parse regulation data
            regulation_data = data.get("regulations", {})
            
            # Build AggregatedData
            aggregated = AggregatedData(
                location_id=location_id,
                weather=WeatherFeatures(
                    temperature=current_weather.get("temperature"),
                    humidity=current_weather.get("humidity"),
                    pressure=current_weather.get("pressure"),
                    wind_speed=current_weather.get("wind_speed_kmh"),
                    cloudiness=current_weather.get("cloud_cover"),
                    et0_daily=weather_data.get("evapotranspiration", {}).get("et0_mm"),
                    forecast_5day=weather_data.get("forecast_5day")
                ),
                soil=SoilFeatures(
                    texture_class=texture.get("name"),
                    clay_percentage=texture.get("clay_percentage"),
                    sand_percentage=texture.get("sand_percentage"),
                    silt_percentage=texture.get("silt_percentage"),
                    ph_water=chemistry.get("ph"),
                    organic_carbon=chemistry.get("organic_carbon_percent"),
                    water_retention_capacity=soil_data.get("interpretation", {}).get("water_retention"),
                    drainage_class=soil_data.get("interpretation", {}).get("drainage")
                ),
                soil_moisture=SoilMoistureFeatures(
                    surface_moisture=surface_moisture_data.get("moisture_m3_m3"),
                    moisture_10cm=root_zone_data.get("moisture_m3_m3"),
                    moisture_status=moisture_data.get("status"),
                    moisture_layers=moisture_data
                ),
                regulations=RegulationFeatures(
                    department=regulation_data.get("department"),
                    restriction_level=regulation_data.get("restriction_level"),
                    irrigation_allowed=regulation_data.get("irrigation_allowed"),
                    summary=regulation_data.get("summary")
                ),
                data_timestamp=datetime.utcnow(),
                is_fresh=True
            )
            
            return aggregated
            
        except httpx.HTTPError as e:
            logger.error(f"❌ HTTP error calling Data Collector: {e}")
            raise Exception(f"Failed to collect fresh data: {str(e)}")
        except Exception as e:
            logger.error(f"❌ Error collecting fresh data: {e}")
            raise Exception(f"Data collection error: {str(e)}")


# Global service instance
data_service = DataService()
