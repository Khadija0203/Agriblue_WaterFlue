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
            # Use the correct data collection endpoint
            endpoint = f"{self.data_collector_url}/api/v1/data/save"
            
            # Prepare payload - use Poitiers defaults if city is "poitiers", otherwise use provided coordinates
            if city and city.lower() == "poitiers":
                # Use Poitiers defaults (data-collector will use POITIERS_CONFIG)
                payload = {}
            else:
                # Custom location
                payload = {
                    "latitude": latitude,
                    "longitude": longitude,
                    "city": city or "custom_location"
                }
            
            response = await self.http_client.post(endpoint, json=payload)
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Fresh data collected: {data.get('collection_status')}")
            
            # Extract IDs from response
            location_id = UUID(data["location_id"])
            weather_data_id = data.get("weather_data_id")
            soil_data_id = data.get("soil_data_id") 
            soil_moisture_data_id = data.get("soil_moisture_data_id")
            regulation_data_id = data.get("regulation_data_id")
            
            # Query database to get actual data using the IDs
            async with AsyncSessionLocal() as session:
                # Get weather data
                weather_query = text("SELECT * FROM weather_data WHERE id = :id")
                weather_result = await session.execute(weather_query, {"id": weather_data_id})
                weather_row = weather_result.fetchone()
                
                # Get soil data  
                soil_query = text("SELECT * FROM soil_data WHERE id = :id")
                soil_result = await session.execute(soil_query, {"id": soil_data_id})
                soil_row = soil_result.fetchone()
                
                # Get soil moisture data
                moisture_query = text("SELECT * FROM soil_moisture_data WHERE id = :id") 
                moisture_result = await session.execute(moisture_query, {"id": soil_moisture_data_id})
                moisture_row = moisture_result.fetchone()
                
                # Get regulation data
                regulation_query = text("SELECT * FROM regulation_data WHERE id = :id")
                regulation_result = await session.execute(regulation_query, {"id": regulation_data_id})
                regulation_row = regulation_result.fetchone()
                
                # Parse data from database rows
                current_weather = {
                    "temperature": float(weather_row.temperature) if weather_row.temperature else None,
                    "humidity": int(weather_row.humidity) if weather_row.humidity else None,
                    "pressure": int(weather_row.pressure) if weather_row.pressure else None,
                    "wind_speed_kmh": float(weather_row.wind_speed) if weather_row.wind_speed else None,
                    "cloud_cover": int(weather_row.cloudiness) if weather_row.cloudiness else None
                }
                
                surface_moisture_data = {
                    "moisture_m3_m3": float(moisture_row.surface_moisture) if moisture_row.surface_moisture else None
                }
                
                soil_data = {
                    "texture_class": soil_row.texture_class if soil_row else None,
                    "ph_water": float(soil_row.ph_water) if soil_row and soil_row.ph_water else None,
                    "clay_percentage": float(soil_row.clay_percentage) if soil_row and soil_row.clay_percentage else None
                }
                
                regulation_data = {
                    "department": regulation_row.department if regulation_row else None,
                    "restriction_level": regulation_row.restriction_level if regulation_row else None,
                    "irrigation_allowed": regulation_row.irrigation_allowed if regulation_row else True,
                    "summary": regulation_row.summary if regulation_row else None
                }
            
                # Build AggregatedData with database values
                aggregated = AggregatedData(
                    location_id=location_id,
                    weather=WeatherFeatures(
                        temperature=current_weather.get("temperature") or 20.0,
                        humidity=current_weather.get("humidity") or 60,
                        pressure=current_weather.get("pressure") or 1013,
                        wind_speed=current_weather.get("wind_speed_kmh") or 10.0,
                        cloudiness=current_weather.get("cloud_cover") or 50,
                        et0_daily=float(weather_row.et0_daily) if weather_row and weather_row.et0_daily else 4.0,
                        forecast_5day=None  # Can be parsed from weather_row.forecast_data if needed
                    ),
                    soil=SoilFeatures(
                        texture_class=soil_data.get("texture_class") or "loam",
                        clay_percentage=soil_data.get("clay_percentage") or 25.0,  
                        sand_percentage=float(soil_row.sand_percentage) if soil_row and soil_row.sand_percentage else 35.0,
                        silt_percentage=float(soil_row.silt_percentage) if soil_row and soil_row.silt_percentage else 40.0,
                        ph_water=soil_data.get("ph_water") or 7.0,
                        organic_carbon=float(soil_row.organic_carbon) if soil_row and soil_row.organic_carbon else 2.5,
                        water_retention_capacity=soil_row.water_retention_capacity if soil_row else "medium",
                        drainage_class=soil_row.drainage_class if soil_row else "moderate"
                    ),
                    soil_moisture=SoilMoistureFeatures(
                        surface_moisture=float(surface_moisture_data.get("moisture_m3_m3")) * 100 if surface_moisture_data.get("moisture_m3_m3") else 30.0,
                        moisture_10cm=float(moisture_row.moisture_10cm) if moisture_row and moisture_row.moisture_10cm else 28.0,
                        moisture_status=moisture_row.moisture_status if moisture_row else "optimal",
                        moisture_layers=None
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

    # ========================================================================
    # DATABASE QUERIES FOR PARCELS AND CROPS
    # ========================================================================
    
    async def get_parcel_crop_info(self, parcel_id: str) -> Optional[dict]:
        """
        Query database for active crop information on a specific parcel
        
        Args:
            parcel_id: UUID string of the parcel
            
        Returns:
            Dict with parcel and crop information, or None if not found
        """
        try:
            async with AsyncSessionLocal() as session:
                # Query using the active_crops view we created in the schema
                query = text("""
                    SELECT 
                        p.id as parcel_id,
                        p.name as parcel_name,
                        p.latitude,
                        p.longitude,
                        p.surface_area,
                        p.irrigation_system,
                        u.first_name,
                        u.last_name,
                        u.email,
                        pc.id as parcel_crop_id,
                        ct.code as crop_code,
                        ct.name_fr as crop_name,
                        ct.category as crop_category,
                        pc.planting_date,
                        pc.days_since_planting,
                        pc.current_stage,
                        pc.current_kc,
                        ct.kc_initial,
                        ct.kc_mid,
                        ct.kc_end,
                        ct.optimal_soil_moisture_min,
                        ct.optimal_soil_moisture_max,
                        ct.root_depth_cm,
                        pc.variety,
                        pc.notes
                    FROM parcels p
                    JOIN users u ON p.user_id = u.id
                    JOIN parcel_crops pc ON p.id = pc.parcel_id
                    JOIN crop_types ct ON pc.crop_type_id = ct.id
                    WHERE p.id = :parcel_id 
                    AND p.is_active = true 
                    AND pc.is_active = true 
                    AND u.is_active = true
                    LIMIT 1
                """)
                
                result = await session.execute(query, {"parcel_id": parcel_id})
                row = result.fetchone()
                
                if not row:
                    logger.warning(f"❌ No active crop found for parcel {parcel_id}")
                    return None
                
                # Convert to dict
                parcel_crop_data = {
                    "parcel": {
                        "id": str(row.parcel_id),
                        "name": row.parcel_name,
                        "latitude": float(row.latitude),
                        "longitude": float(row.longitude),
                        "surface_area": float(row.surface_area) if row.surface_area else None,
                        "irrigation_system": row.irrigation_system
                    },
                    "owner": {
                        "first_name": row.first_name,
                        "last_name": row.last_name,
                        "email": row.email
                    },
                    "crop": {
                        "id": str(row.parcel_crop_id),
                        "code": row.crop_code,
                        "name_fr": row.crop_name,
                        "category": row.crop_category,
                        "planting_date": row.planting_date.isoformat() if row.planting_date else None,
                        "days_since_planting": row.days_since_planting,
                        "current_stage": row.current_stage,
                        "current_kc": float(row.current_kc) if row.current_kc else None,
                        "kc_initial": float(row.kc_initial) if row.kc_initial else None,
                        "kc_mid": float(row.kc_mid) if row.kc_mid else None,
                        "kc_end": float(row.kc_end) if row.kc_end else None,
                        "optimal_soil_moisture_min": float(row.optimal_soil_moisture_min) if row.optimal_soil_moisture_min else None,
                        "optimal_soil_moisture_max": float(row.optimal_soil_moisture_max) if row.optimal_soil_moisture_max else None,
                        "root_depth_cm": row.root_depth_cm,
                        "variety": row.variety,
                        "notes": row.notes
                    }
                }
                
                logger.info(f"✅ Found crop data for parcel {parcel_id}: {row.crop_name} ({row.current_stage})")
                return parcel_crop_data
                
        except Exception as e:
            logger.error(f"❌ Error querying parcel crop info: {e}")
            return None
    
    async def list_active_parcels(self, user_id: Optional[str] = None) -> list:
        """
        List all active parcels with their current crops
        
        Args:
            user_id: Optional UUID string to filter by user
            
        Returns:
            List of parcel dictionaries with crop information
        """
        try:
            async with AsyncSessionLocal() as session:
                base_query = """
                    SELECT 
                        p.id as parcel_id,
                        p.name as parcel_name,
                        p.latitude,
                        p.longitude,
                        p.surface_area,
                        u.first_name,
                        u.last_name,
                        ct.name_fr as crop_name,
                        pc.current_stage,
                        pc.days_since_planting
                    FROM parcels p
                    JOIN users u ON p.user_id = u.id
                    LEFT JOIN parcel_crops pc ON p.id = pc.parcel_id AND pc.is_active = true
                    LEFT JOIN crop_types ct ON pc.crop_type_id = ct.id
                    WHERE p.is_active = true AND u.is_active = true
                """
                
                if user_id:
                    query = text(base_query + " AND u.id = :user_id ORDER BY p.name")
                    result = await session.execute(query, {"user_id": user_id})
                else:
                    query = text(base_query + " ORDER BY p.name")
                    result = await session.execute(query)
                
                rows = result.fetchall()
                
                parcels = []
                for row in rows:
                    parcels.append({
                        "parcel_id": str(row.parcel_id),
                        "name": row.parcel_name,
                        "latitude": float(row.latitude),
                        "longitude": float(row.longitude),
                        "surface_area": float(row.surface_area) if row.surface_area else None,
                        "owner": f"{row.first_name} {row.last_name}",
                        "current_crop": row.crop_name,
                        "crop_stage": row.current_stage,
                        "days_since_planting": row.days_since_planting
                    })
                
                logger.info(f"✅ Found {len(parcels)} active parcels")
                return parcels
                
        except Exception as e:
            logger.error(f"❌ Error listing parcels: {e}")
            return []


# Global service instance
data_service = DataService()

# Dependency function for FastAPI
def get_data_service() -> DataService:
    """FastAPI dependency to get the data service instance"""
    return data_service
