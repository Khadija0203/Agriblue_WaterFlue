"""
SQLAlchemy ORM models for AgriBlue WaterFlue database.
These models correspond to the PostgreSQL schema in database/init/01_schema.sql
"""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


class Location(Base):
    """Geographic locations (cities, parcels)"""
    
    __tablename__ = "locations"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    city = Column(String(100), nullable=False)
    latitude = Column(Numeric(10, 8), nullable=False)
    longitude = Column(Numeric(11, 8), nullable=False)
    department = Column(String(10))
    department_name = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    weather_data = relationship("WeatherData", back_populates="location", cascade="all, delete-orphan")
    soil_data = relationship("SoilData", back_populates="location", cascade="all, delete-orphan")
    soil_moisture_data = relationship("SoilMoistureData", back_populates="location", cascade="all, delete-orphan")
    regulation_data = relationship("RegulationData", back_populates="location", cascade="all, delete-orphan")
    collected_data = relationship("CollectedData", back_populates="location", cascade="all, delete-orphan")
    
    # Unique constraint on coordinates
    __table_args__ = (
        UniqueConstraint('latitude', 'longitude', name='uq_location_coords'),
    )


class WeatherData(Base):
    """Weather information from OpenWeather API"""
    
    __tablename__ = "weather_data"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    location_id = Column(PGUUID(as_uuid=True), ForeignKey("locations.id", ondelete="CASCADE"), nullable=False)
    
    # Current weather data
    temperature = Column(Numeric(5, 2))
    feels_like = Column(Numeric(5, 2))
    humidity = Column(Integer)
    pressure = Column(Integer)
    wind_speed = Column(Numeric(5, 2))
    wind_direction = Column(Integer)
    cloudiness = Column(Integer)
    weather_main = Column(String(50))
    weather_description = Column(Text)
    
    # Calculated ET0
    et0_daily = Column(Numeric(6, 3))
    
    # Forecast data (JSONB)
    forecast_5day = Column(JSONB)
    
    # Metadata
    data_timestamp = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    location = relationship("Location", back_populates="weather_data")
    collected_data = relationship("CollectedData", back_populates="weather_data")


class SoilData(Base):
    """Soil type information from SoilGrids ISRIC"""
    
    __tablename__ = "soil_data"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    location_id = Column(PGUUID(as_uuid=True), ForeignKey("locations.id", ondelete="CASCADE"), nullable=False)
    
    # Soil texture
    texture_class = Column(String(50))
    sand_percentage = Column(Numeric(5, 2))
    silt_percentage = Column(Numeric(5, 2))
    clay_percentage = Column(Numeric(5, 2))
    
    # Soil chemistry
    ph_water = Column(Numeric(4, 2))
    organic_carbon = Column(Numeric(6, 2))
    cec = Column(Numeric(6, 2))
    nitrogen = Column(Numeric(6, 2))
    
    # Soil depth layers (JSONB)
    depth_layers = Column(JSONB)
    
    # Agronomic interpretation
    water_retention_capacity = Column(String(20))
    drainage_class = Column(String(20))
    fertility_level = Column(String(20))
    
    # Metadata
    data_timestamp = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    location = relationship("Location", back_populates="soil_data")
    collected_data = relationship("CollectedData", back_populates="soil_data")


class SoilMoistureData(Base):
    """Soil moisture from Copernicus Sentinel-1 SAR"""
    
    __tablename__ = "soil_moisture_data"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    location_id = Column(PGUUID(as_uuid=True), ForeignKey("locations.id", ondelete="CASCADE"), nullable=False)
    
    # Moisture measurements
    surface_moisture = Column(Numeric(5, 2))
    moisture_10cm = Column(Numeric(5, 2))
    moisture_status = Column(String(20))
    
    # SAR backscatter data
    vv_backscatter = Column(Numeric(8, 4))
    vh_backscatter = Column(Numeric(8, 4))
    
    # Satellite acquisition info
    satellite_pass_time = Column(DateTime(timezone=True))
    cloud_coverage = Column(Numeric(5, 2))
    
    # Multi-depth layers (JSONB)
    moisture_layers = Column(JSONB)
    
    # Metadata
    data_timestamp = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    location = relationship("Location", back_populates="soil_moisture_data")
    collected_data = relationship("CollectedData", back_populates="soil_moisture_data")


class RegulationData(Base):
    """Water usage regulations from VigiEau"""
    
    __tablename__ = "regulation_data"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    location_id = Column(PGUUID(as_uuid=True), ForeignKey("locations.id", ondelete="CASCADE"), nullable=False)
    
    # Department-level regulations
    department = Column(String(10), nullable=False)
    department_name = Column(String(100))
    
    # Restriction level
    restriction_level = Column(String(30), nullable=False)
    
    # Restrictions details (JSONB)
    restrictions = Column(JSONB)
    
    # Regulation sources (JSONB)
    sources = Column(JSONB)
    
    # Summary and recommendations
    summary = Column(Text)
    irrigation_allowed = Column(Boolean, nullable=False, default=True)
    recommended_actions = Column(JSONB)
    
    # Cache and validity
    last_check = Column(DateTime(timezone=True), nullable=False)
    cache_expires_at = Column(DateTime(timezone=True), nullable=False)
    
    # Metadata
    data_timestamp = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    location = relationship("Location", back_populates="regulation_data")
    collected_data = relationship("CollectedData", back_populates="regulation_data")


class CollectedData(Base):
    """Main table linking all collected data for a location at a specific time"""
    
    __tablename__ = "collected_data"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Location reference
    location_id = Column(PGUUID(as_uuid=True), ForeignKey("locations.id", ondelete="CASCADE"), nullable=False)
    
    # References to specific data tables
    weather_data_id = Column(PGUUID(as_uuid=True), ForeignKey("weather_data.id", ondelete="SET NULL"))
    soil_data_id = Column(PGUUID(as_uuid=True), ForeignKey("soil_data.id", ondelete="SET NULL"))
    soil_moisture_data_id = Column(PGUUID(as_uuid=True), ForeignKey("soil_moisture_data.id", ondelete="SET NULL"))
    regulation_data_id = Column(PGUUID(as_uuid=True), ForeignKey("regulation_data.id", ondelete="SET NULL"))
    
    # Collection metadata
    collection_timestamp = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    collection_status = Column(String(20), default="complete")
    
    # Collection details (JSONB)
    collected_types = Column(JSONB)
    errors = Column(JSONB)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    location = relationship("Location", back_populates="collected_data")
    weather_data = relationship("WeatherData", back_populates="collected_data")
    soil_data = relationship("SoilData", back_populates="collected_data")
    soil_moisture_data = relationship("SoilMoistureData", back_populates="collected_data")
    regulation_data = relationship("RegulationData", back_populates="collected_data")
