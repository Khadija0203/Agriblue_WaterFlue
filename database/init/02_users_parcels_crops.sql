-- AgriBlue WaterFlue - User Management & Parcel/Crop Tracking
-- Extension du schéma pour gestion des utilisateurs, parcelles et cultures
-- Created: 2025-10-02

-- ============================================================================
-- Table: users
-- Stores farmer/user accounts
-- ============================================================================
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    
    -- Profile information
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    phone VARCHAR(20),
    
    -- Account status
    is_active BOOLEAN DEFAULT true,
    is_verified BOOLEAN DEFAULT false,
    verification_token VARCHAR(255),
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP WITH TIME ZONE,
    
    -- Index for faster email lookups
    CONSTRAINT valid_email CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_active ON users(is_active);

-- ============================================================================
-- Table: parcels (parcelles)
-- Stores agricultural parcels/fields owned by users
-- ============================================================================
CREATE TABLE IF NOT EXISTS parcels (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    location_id UUID REFERENCES locations(id) ON DELETE SET NULL,
    
    -- Parcel identification
    name VARCHAR(100) NOT NULL,  -- e.g., "Champ Nord", "Parcelle A"
    description TEXT,
    
    -- Geographic data
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    surface_area DECIMAL(10, 2),  -- hectares
    
    -- Polygon coordinates (for map display)
    boundaries JSONB,  -- GeoJSON format
    
    -- Soil characteristics (from SoilGrids, cached)
    soil_type VARCHAR(50),
    soil_texture_class VARCHAR(50),
    soil_ph DECIMAL(4, 2),
    water_retention_capacity VARCHAR(20),
    drainage_class VARCHAR(20),
    
    -- Irrigation infrastructure
    irrigation_system VARCHAR(50),  -- drip, sprinkler, flood, pivot, manual
    water_source VARCHAR(50),  -- well, river, reservoir, municipal
    
    -- Status
    is_active BOOLEAN DEFAULT true,
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT positive_surface CHECK (surface_area > 0)
);

CREATE INDEX idx_parcels_user ON parcels(user_id);
CREATE INDEX idx_parcels_location ON parcels(location_id);
CREATE INDEX idx_parcels_coords ON parcels(latitude, longitude);
CREATE INDEX idx_parcels_active ON parcels(is_active);

-- ============================================================================
-- Table: crop_types
-- Reference table for crop types with their characteristics
-- ============================================================================
CREATE TABLE IF NOT EXISTS crop_types (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,  -- e.g., "CORN", "WHEAT", "TOMATO"
    name_fr VARCHAR(100) NOT NULL,     -- e.g., "Maïs", "Blé", "Tomate"
    name_en VARCHAR(100) NOT NULL,     -- e.g., "Corn", "Wheat", "Tomato"
    category VARCHAR(50),               -- cereals, vegetables, fruits, vines
    
    -- Crop coefficients (Kc) by growth stage
    -- Kc is used to calculate crop water needs: ETc = Kc × ET0
    kc_initial DECIMAL(4, 2),          -- Initial stage (0-0.4)
    kc_mid DECIMAL(4, 2),              -- Mid-season (0.7-1.3)
    kc_end DECIMAL(4, 2),              -- Late season (0.4-1.0)
    
    -- Growth stages duration (days)
    stage_initial_days INTEGER,        -- e.g., 20-30 days
    stage_development_days INTEGER,    -- e.g., 30-40 days
    stage_mid_days INTEGER,            -- e.g., 40-50 days
    stage_late_days INTEGER,           -- e.g., 30-40 days
    
    -- Water requirements
    total_season_water_mm INTEGER,     -- Total water need for full season
    critical_periods TEXT,              -- e.g., "flowering, grain filling"
    
    -- Agronomic parameters
    optimal_soil_moisture_min DECIMAL(4, 2),  -- e.g., 0.25 (25%)
    optimal_soil_moisture_max DECIMAL(4, 2),  -- e.g., 0.35 (35%)
    root_depth_cm INTEGER,              -- e.g., 100-150 cm
    
    -- Metadata
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Populate with common crops
INSERT INTO crop_types (code, name_fr, name_en, category, kc_initial, kc_mid, kc_end, 
                        stage_initial_days, stage_development_days, stage_mid_days, stage_late_days,
                        total_season_water_mm, optimal_soil_moisture_min, optimal_soil_moisture_max, root_depth_cm)
VALUES 
    ('CORN', 'Maïs', 'Corn', 'cereals', 0.30, 1.20, 0.60, 25, 40, 45, 30, 600, 0.30, 0.40, 120),
    ('WHEAT', 'Blé', 'Wheat', 'cereals', 0.40, 1.15, 0.40, 30, 50, 60, 40, 450, 0.28, 0.38, 100),
    ('TOMATO', 'Tomate', 'Tomato', 'vegetables', 0.60, 1.15, 0.80, 30, 40, 50, 30, 600, 0.32, 0.42, 80),
    ('POTATO', 'Pomme de terre', 'Potato', 'vegetables', 0.50, 1.15, 0.75, 25, 30, 45, 25, 500, 0.30, 0.40, 60),
    ('SUNFLOWER', 'Tournesol', 'Sunflower', 'oilseeds', 0.35, 1.10, 0.45, 25, 35, 45, 25, 550, 0.28, 0.38, 100),
    ('SOYBEAN', 'Soja', 'Soybean', 'legumes', 0.40, 1.15, 0.50, 20, 30, 60, 25, 500, 0.30, 0.40, 90),
    ('GRAPE', 'Vigne', 'Grape', 'fruits', 0.30, 0.85, 0.45, 30, 50, 60, 40, 450, 0.25, 0.35, 100),
    ('APPLE', 'Pommier', 'Apple', 'fruits', 0.45, 0.95, 0.70, 30, 50, 60, 30, 550, 0.28, 0.38, 120),
    ('LETTUCE', 'Laitue', 'Lettuce', 'vegetables', 0.70, 1.00, 0.95, 20, 30, 15, 10, 250, 0.35, 0.45, 30),
    ('RAPESEED', 'Colza', 'Rapeseed', 'oilseeds', 0.35, 1.10, 0.45, 40, 50, 60, 30, 500, 0.28, 0.38, 100)
ON CONFLICT (code) DO NOTHING;

-- ============================================================================
-- Table: parcel_crops
-- Tracks current and historical crops on each parcel
-- ============================================================================
CREATE TABLE IF NOT EXISTS parcel_crops (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    parcel_id UUID NOT NULL REFERENCES parcels(id) ON DELETE CASCADE,
    crop_type_id INTEGER NOT NULL REFERENCES crop_types(id),
    
    -- Planting information
    planting_date DATE NOT NULL,
    expected_harvest_date DATE,
    actual_harvest_date DATE,
    
    -- Growth tracking
    current_stage VARCHAR(50),  -- initial, development, mid, late, harvest
    days_since_planting INTEGER GENERATED ALWAYS AS (CURRENT_DATE - planting_date) STORED,
    
    -- Calculated Kc based on current stage
    current_kc DECIMAL(4, 2),
    
    -- Variety details (optional)
    variety VARCHAR(100),
    notes TEXT,
    
    -- Performance tracking
    yield_per_hectare DECIMAL(10, 2),  -- kg/ha or tons/ha
    water_used_mm DECIMAL(10, 2),      -- Total water applied during season
    
    -- Status
    is_active BOOLEAN DEFAULT true,  -- Only one active crop per parcel
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT one_active_crop_per_parcel UNIQUE (parcel_id, is_active) 
        WHERE is_active = true
);

CREATE INDEX idx_parcel_crops_parcel ON parcel_crops(parcel_id);
CREATE INDEX idx_parcel_crops_type ON parcel_crops(crop_type_id);
CREATE INDEX idx_parcel_crops_active ON parcel_crops(is_active);
CREATE INDEX idx_parcel_crops_stage ON parcel_crops(current_stage);

-- ============================================================================
-- Table: irrigation_events
-- Logs all irrigation events for tracking and analysis
-- ============================================================================
CREATE TABLE IF NOT EXISTS irrigation_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    parcel_crop_id UUID NOT NULL REFERENCES parcel_crops(id) ON DELETE CASCADE,
    
    -- Event details
    event_date DATE NOT NULL,
    event_time TIME,
    duration_minutes INTEGER,
    water_applied_mm DECIMAL(6, 2) NOT NULL,
    
    -- Source of decision
    source VARCHAR(50),  -- manual, ai_recommendation, scheduled
    prediction_id UUID,  -- Link to the prediction that recommended this
    
    -- Environmental context at time of irrigation
    temperature DECIMAL(5, 2),
    soil_moisture_before DECIMAL(5, 2),
    soil_moisture_after DECIMAL(5, 2),
    
    -- User notes
    notes TEXT,
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_irrigation_events_crop ON irrigation_events(parcel_crop_id);
CREATE INDEX idx_irrigation_events_date ON irrigation_events(event_date DESC);
CREATE INDEX idx_irrigation_events_source ON irrigation_events(source);

-- ============================================================================
-- Table: user_preferences
-- Stores user notification and display preferences
-- ============================================================================
CREATE TABLE IF NOT EXISTS user_preferences (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    
    -- Notification settings
    email_notifications BOOLEAN DEFAULT true,
    sms_notifications BOOLEAN DEFAULT false,
    push_notifications BOOLEAN DEFAULT true,
    
    -- Alert thresholds
    soil_moisture_alert_threshold DECIMAL(4, 2) DEFAULT 0.25,
    temperature_alert_threshold DECIMAL(5, 2) DEFAULT 35.0,
    frost_alert_enabled BOOLEAN DEFAULT true,
    
    -- Display preferences
    language VARCHAR(10) DEFAULT 'fr',
    timezone VARCHAR(50) DEFAULT 'Europe/Paris',
    units_system VARCHAR(10) DEFAULT 'metric',  -- metric or imperial
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- Views for easy querying
-- ============================================================================

-- Active parcels with current crops
CREATE OR REPLACE VIEW active_parcel_crops AS
SELECT 
    u.id as user_id,
    u.email,
    u.first_name,
    u.last_name,
    p.id as parcel_id,
    p.name as parcel_name,
    p.latitude,
    p.longitude,
    p.surface_area,
    p.irrigation_system,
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
    ct.root_depth_cm
FROM users u
JOIN parcels p ON u.id = p.user_id
JOIN parcel_crops pc ON p.id = pc.parcel_id
JOIN crop_types ct ON pc.crop_type_id = ct.id
WHERE p.is_active = true 
AND pc.is_active = true
AND u.is_active = true;

-- Irrigation history summary
CREATE OR REPLACE VIEW irrigation_summary AS
SELECT 
    pc.id as parcel_crop_id,
    p.name as parcel_name,
    ct.name_fr as crop_name,
    COUNT(ie.id) as total_irrigations,
    SUM(ie.water_applied_mm) as total_water_mm,
    AVG(ie.water_applied_mm) as avg_water_per_event_mm,
    MIN(ie.event_date) as first_irrigation,
    MAX(ie.event_date) as last_irrigation
FROM parcel_crops pc
JOIN parcels p ON pc.parcel_id = p.id
JOIN crop_types ct ON pc.crop_type_id = ct.id
LEFT JOIN irrigation_events ie ON pc.id = ie.parcel_crop_id
GROUP BY pc.id, p.name, ct.name_fr;

-- ============================================================================
-- Functions for automatic updates
-- ============================================================================

-- Function to update current Kc based on days since planting
CREATE OR REPLACE FUNCTION update_crop_kc()
RETURNS TRIGGER AS $$
DECLARE
    crop_data RECORD;
    days_since_planting INTEGER;
    kc_value DECIMAL(4, 2);
BEGIN
    -- Get crop type data
    SELECT * INTO crop_data
    FROM crop_types
    WHERE id = NEW.crop_type_id;
    
    days_since_planting := CURRENT_DATE - NEW.planting_date;
    
    -- Determine growth stage and Kc
    IF days_since_planting <= crop_data.stage_initial_days THEN
        NEW.current_stage := 'initial';
        kc_value := crop_data.kc_initial;
    ELSIF days_since_planting <= (crop_data.stage_initial_days + crop_data.stage_development_days) THEN
        NEW.current_stage := 'development';
        -- Linear interpolation between initial and mid Kc
        kc_value := crop_data.kc_initial + 
                   (crop_data.kc_mid - crop_data.kc_initial) * 
                   (days_since_planting - crop_data.stage_initial_days)::DECIMAL / 
                   crop_data.stage_development_days;
    ELSIF days_since_planting <= (crop_data.stage_initial_days + crop_data.stage_development_days + crop_data.stage_mid_days) THEN
        NEW.current_stage := 'mid';
        kc_value := crop_data.kc_mid;
    ELSIF days_since_planting <= (crop_data.stage_initial_days + crop_data.stage_development_days + crop_data.stage_mid_days + crop_data.stage_late_days) THEN
        NEW.current_stage := 'late';
        -- Linear interpolation between mid and end Kc
        kc_value := crop_data.kc_mid + 
                   (crop_data.kc_end - crop_data.kc_mid) * 
                   (days_since_planting - crop_data.stage_initial_days - crop_data.stage_development_days - crop_data.stage_mid_days)::DECIMAL / 
                   crop_data.stage_late_days;
    ELSE
        NEW.current_stage := 'harvest';
        kc_value := crop_data.kc_end;
    END IF;
    
    NEW.current_kc := kc_value;
    NEW.updated_at := CURRENT_TIMESTAMP;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update Kc on insert/update
CREATE TRIGGER trigger_update_crop_kc
BEFORE INSERT OR UPDATE ON parcel_crops
FOR EACH ROW
EXECUTE FUNCTION update_crop_kc();

-- Function to update timestamps
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply timestamp trigger to relevant tables
CREATE TRIGGER update_users_timestamp
BEFORE UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER update_parcels_timestamp
BEFORE UPDATE ON parcels
FOR EACH ROW
EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER update_parcel_crops_timestamp
BEFORE UPDATE ON parcel_crops
FOR EACH ROW
EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER update_user_preferences_timestamp
BEFORE UPDATE ON user_preferences
FOR EACH ROW
EXECUTE FUNCTION update_updated_at();

-- ============================================================================
-- Comments for documentation
-- ============================================================================

COMMENT ON TABLE users IS 'Stores farmer/user accounts with authentication and profile data';
COMMENT ON TABLE parcels IS 'Agricultural parcels/fields owned by users with geographic and soil data';
COMMENT ON TABLE crop_types IS 'Reference table for crop types with agronomic coefficients';
COMMENT ON TABLE parcel_crops IS 'Tracks current and historical crops on each parcel with growth stages';
COMMENT ON TABLE irrigation_events IS 'Logs all irrigation events for tracking and analysis';
COMMENT ON TABLE user_preferences IS 'User notification and display preferences';

COMMENT ON COLUMN crop_types.kc_initial IS 'Crop coefficient for initial growth stage (FAO-56)';
COMMENT ON COLUMN crop_types.kc_mid IS 'Crop coefficient for mid-season stage (FAO-56)';
COMMENT ON COLUMN crop_types.kc_end IS 'Crop coefficient for late season stage (FAO-56)';
COMMENT ON COLUMN parcel_crops.current_kc IS 'Current Kc calculated based on days since planting and growth stage';
