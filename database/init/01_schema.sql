-- AgriBlue WaterFlue Database Schema
-- PostgreSQL schema for storing collected agricultural data
-- Created: 2025-10-01

-- Enable UUID extension for primary keys
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- Table: locations
-- Stores geographic locations (cities, parcels)
-- ============================================================================
CREATE TABLE IF NOT EXISTS locations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    city VARCHAR(100) NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    department VARCHAR(10),
    department_name VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Ensure no duplicate locations
    UNIQUE(latitude, longitude)
);

-- Index for faster location queries
CREATE INDEX idx_locations_coords ON locations(latitude, longitude);
CREATE INDEX idx_locations_department ON locations(department);

-- ============================================================================
-- Table: weather_data
-- Stores weather information from OpenWeather API
-- ============================================================================
CREATE TABLE IF NOT EXISTS weather_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_id UUID NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    
    -- Current weather data
    temperature DECIMAL(5, 2),  -- Celsius
    feels_like DECIMAL(5, 2),   -- Celsius
    humidity INTEGER,            -- Percentage
    pressure INTEGER,            -- hPa
    wind_speed DECIMAL(5, 2),   -- m/s
    wind_direction INTEGER,      -- Degrees
    cloudiness INTEGER,          -- Percentage
    weather_main VARCHAR(50),    -- Main weather category
    weather_description TEXT,    -- Detailed description
    
    -- Calculated ET0 (evapotranspiration)
    et0_daily DECIMAL(6, 3),    -- mm/day
    
    -- Forecast data (stored as JSONB for flexibility)
    forecast_5day JSONB,
    
    -- Metadata
    data_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Index for time-series queries
    CONSTRAINT weather_data_check CHECK (humidity >= 0 AND humidity <= 100)
);

CREATE INDEX idx_weather_location ON weather_data(location_id);
CREATE INDEX idx_weather_timestamp ON weather_data(data_timestamp DESC);

-- ============================================================================
-- Table: soil_data
-- Stores soil type information from SoilGrids ISRIC
-- ============================================================================
CREATE TABLE IF NOT EXISTS soil_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_id UUID NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    
    -- Soil texture (USDA classification)
    texture_class VARCHAR(50),   -- e.g., "Loam", "Clay Loam", "Sandy"
    sand_percentage DECIMAL(5, 2),
    silt_percentage DECIMAL(5, 2),
    clay_percentage DECIMAL(5, 2),
    
    -- Soil chemistry
    ph_water DECIMAL(4, 2),      -- pH value
    organic_carbon DECIMAL(6, 2), -- g/kg
    cec DECIMAL(6, 2),           -- Cation Exchange Capacity (mmol(c)/kg)
    nitrogen DECIMAL(6, 2),      -- g/kg
    
    -- Soil depth layers (stored as JSONB)
    depth_layers JSONB,
    
    -- Agronomic interpretation
    water_retention_capacity VARCHAR(20),  -- Low, Medium, High
    drainage_class VARCHAR(20),            -- Poor, Moderate, Good, Excellent
    fertility_level VARCHAR(20),           -- Low, Medium, High
    
    -- Metadata
    data_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_soil_location ON soil_data(location_id);
CREATE INDEX idx_soil_texture ON soil_data(texture_class);

-- ============================================================================
-- Table: soil_moisture_data
-- Stores soil moisture from Copernicus Sentinel-1 SAR
-- ============================================================================
CREATE TABLE IF NOT EXISTS soil_moisture_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_id UUID NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    
    -- Moisture measurements
    surface_moisture DECIMAL(5, 2),      -- Percentage (0-100)
    moisture_10cm DECIMAL(5, 2),         -- Percentage (0-100)
    moisture_status VARCHAR(20),         -- dry, optimal, saturated
    
    -- SAR backscatter data (raw)
    vv_backscatter DECIMAL(8, 4),        -- dB
    vh_backscatter DECIMAL(8, 4),        -- dB
    
    -- Satellite acquisition info
    satellite_pass_time TIMESTAMP WITH TIME ZONE,
    cloud_coverage DECIMAL(5, 2),        -- Percentage
    
    -- Multi-depth layers (stored as JSONB)
    moisture_layers JSONB,
    
    -- Metadata
    data_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT moisture_check CHECK (
        surface_moisture >= 0 AND surface_moisture <= 100
    )
);

CREATE INDEX idx_moisture_location ON soil_moisture_data(location_id);
CREATE INDEX idx_moisture_timestamp ON soil_moisture_data(data_timestamp DESC);
CREATE INDEX idx_moisture_status ON soil_moisture_data(moisture_status);

-- ============================================================================
-- Table: regulation_data
-- Stores water usage regulations from VigiEau
-- ============================================================================
CREATE TABLE IF NOT EXISTS regulation_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_id UUID NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    
    -- Department-level regulations
    department VARCHAR(10) NOT NULL,
    department_name VARCHAR(100),
    
    -- Restriction level
    restriction_level VARCHAR(30) NOT NULL,  -- none, vigilance, alerte, alerte_renforcee, crise
    
    -- Restrictions details (stored as JSONB for flexibility)
    restrictions JSONB,  -- Array of restriction objects
    
    -- Regulation sources
    sources JSONB,  -- Array of source objects (name, url, last_updated, reliability)
    
    -- Summary and recommendations
    summary TEXT,
    irrigation_allowed BOOLEAN NOT NULL DEFAULT true,
    recommended_actions JSONB,  -- Array of action strings
    
    -- Cache and validity
    last_check TIMESTAMP WITH TIME ZONE NOT NULL,
    cache_expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- Metadata
    data_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_regulation_location ON regulation_data(location_id);
CREATE INDEX idx_regulation_department ON regulation_data(department);
CREATE INDEX idx_regulation_level ON regulation_data(restriction_level);
CREATE INDEX idx_regulation_timestamp ON regulation_data(data_timestamp DESC);

-- ============================================================================
-- Table: collected_data (MAIN TABLE)
-- Main table that links all collected data for a location at a specific time
-- ============================================================================
CREATE TABLE IF NOT EXISTS collected_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Location reference
    location_id UUID NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    
    -- References to specific data tables
    weather_data_id UUID REFERENCES weather_data(id) ON DELETE SET NULL,
    soil_data_id UUID REFERENCES soil_data(id) ON DELETE SET NULL,
    soil_moisture_data_id UUID REFERENCES soil_moisture_data(id) ON DELETE SET NULL,
    regulation_data_id UUID REFERENCES regulation_data(id) ON DELETE SET NULL,
    
    -- Collection metadata
    collection_timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    collection_status VARCHAR(20) DEFAULT 'complete',  -- complete, partial, failed
    
    -- Collection details
    collected_types JSONB,  -- Array indicating which data types were collected
    errors JSONB,           -- Array of any errors encountered during collection
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_collected_location ON collected_data(location_id);
CREATE INDEX idx_collected_timestamp ON collected_data(collection_timestamp DESC);
CREATE INDEX idx_collected_status ON collected_data(collection_status);

-- ============================================================================
-- Triggers for updated_at columns
-- ============================================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_locations_updated_at BEFORE UPDATE ON locations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_collected_data_updated_at BEFORE UPDATE ON collected_data
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- Views for easier querying
-- ============================================================================

-- View: Latest complete data for each location
CREATE OR REPLACE VIEW latest_complete_data AS
SELECT 
    cd.id as collection_id,
    cd.collection_timestamp,
    l.*,
    w.temperature,
    w.humidity as air_humidity,
    w.et0_daily,
    s.texture_class,
    s.ph_water,
    s.water_retention_capacity,
    sm.surface_moisture as soil_moisture,
    sm.moisture_status,
    r.restriction_level,
    r.irrigation_allowed
FROM collected_data cd
JOIN locations l ON cd.location_id = l.id
LEFT JOIN weather_data w ON cd.weather_data_id = w.id
LEFT JOIN soil_data s ON cd.soil_data_id = s.id
LEFT JOIN soil_moisture_data sm ON cd.soil_moisture_data_id = sm.id
LEFT JOIN regulation_data r ON cd.regulation_data_id = r.id
WHERE cd.collection_status = 'complete'
ORDER BY cd.collection_timestamp DESC;

-- ============================================================================
-- Initial data / Comments
-- ============================================================================
COMMENT ON TABLE locations IS 'Geographic locations for data collection';
COMMENT ON TABLE weather_data IS 'Weather data from OpenWeather API';
COMMENT ON TABLE soil_data IS 'Soil type and chemistry from SoilGrids ISRIC';
COMMENT ON TABLE soil_moisture_data IS 'Soil moisture from Copernicus Sentinel-1 SAR';
COMMENT ON TABLE regulation_data IS 'Water usage regulations from VigiEau';
COMMENT ON TABLE collected_data IS 'Main table linking all collected data for a location';

COMMENT ON COLUMN weather_data.et0_daily IS 'Reference evapotranspiration calculated using Penman-Monteith equation';
COMMENT ON COLUMN soil_moisture_data.vv_backscatter IS 'Sentinel-1 VV polarization backscatter coefficient in dB';
COMMENT ON COLUMN soil_moisture_data.vh_backscatter IS 'Sentinel-1 VH polarization backscatter coefficient in dB';

-- Grant permissions (adjust as needed for your user)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO agriblue_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO agriblue_user;
