-- Sample Data for AgriBlue WaterFlue
-- Test data for users, parcels, and crops
-- Created: 2025-10-02

-- ============================================================================
-- Sample Users (Farmers)
-- ============================================================================
INSERT INTO users (id, email, password_hash, first_name, last_name, phone, is_active, is_verified)
VALUES 
    ('550e8400-e29b-41d4-a716-446655440001', 'jean.martin@agriculteur.fr', '$2b$12$dummy.hash.for.testing', 'Jean', 'Martin', '+33123456789', true, true),
    ('550e8400-e29b-41d4-a716-446655440002', 'marie.dubois@ferme-bio.fr', '$2b$12$dummy.hash.for.testing', 'Marie', 'Dubois', '+33987654321', true, true),
    ('550e8400-e29b-41d4-a716-446655440003', 'pierre.bernard@exploitation.com', '$2b$12$dummy.hash.for.testing', 'Pierre', 'Bernard', '+33456789123', true, true)
ON CONFLICT (id) DO NOTHING;

-- ============================================================================
-- Sample Parcels (around Poitiers region)
-- ============================================================================
INSERT INTO parcels (id, user_id, name, description, latitude, longitude, surface_area, 
                    soil_type, soil_texture_class, soil_ph, water_retention_capacity, drainage_class,
                    irrigation_system, water_source, is_active)
VALUES 
    -- Jean Martin's parcels
    ('650e8400-e29b-41d4-a716-446655440001', '550e8400-e29b-41d4-a716-446655440001', 
     'Champ du Nord', 'Parcelle principale avec maïs', 
     46.5802, 0.3404, 12.50, 'limoneux', 'loam', 6.8, 'moyenne', 'modéré',
     'aspersion', 'forage', true),
     
    ('650e8400-e29b-41d4-a716-446655440002', '550e8400-e29b-41d4-a716-446655440001', 
     'Parcelle Sud', 'Parcelle avec tomates sous serre', 
     46.5750, 0.3350, 5.20, 'argileux', 'clay_loam', 7.1, 'élevée', 'lent',
     'goutte_a_goutte', 'rivière', true),
     
    -- Marie Dubois's parcels  
    ('650e8400-e29b-41d4-a716-446655440003', '550e8400-e29b-41d4-a716-446655440002',
     'Bio Champ Est', 'Agriculture biologique - blé', 
     46.5900, 0.3500, 18.75, 'limoneux', 'silt_loam', 7.2, 'moyenne', 'modéré',
     'pivot', 'forage', true),
     
    ('650e8400-e29b-41d4-a716-446655440004', '550e8400-e29b-41d4-a716-446655440002',
     'Potager Bio', 'Cultures maraîchères diverses', 
     46.5850, 0.3450, 3.80, 'sableux', 'sandy_loam', 6.9, 'faible', 'rapide',
     'goutte_a_goutte', 'municipal', true),
     
    -- Pierre Bernard's parcels
    ('650e8400-e29b-41d4-a716-446655440005', '550e8400-e29b-41d4-a716-446655440003',
     'Grande Parcelle', 'Exploitation intensive - tournesol', 
     46.5650, 0.3250, 25.40, 'limoneux', 'loam', 7.0, 'moyenne', 'modéré',
     'aspersion', 'forage', true)
ON CONFLICT (id) DO NOTHING;

-- ============================================================================
-- Sample Active Crops (Current Season)
-- ============================================================================
INSERT INTO parcel_crops (id, parcel_id, crop_type_id, planting_date, expected_harvest_date,
                         current_stage, variety, notes, is_active)
VALUES 
    -- Jean Martin's crops
    ('750e8400-e29b-41d4-a716-446655440001', '650e8400-e29b-41d4-a716-446655440001', 
     (SELECT id FROM crop_types WHERE code = 'CORN'), '2025-04-15', '2025-09-30',
     'floraison', 'Maïs grain Pioneer P9234', 'Semis précoce, bon développement', true),
     
    ('750e8400-e29b-41d4-a716-446655440002', '650e8400-e29b-41d4-a716-446655440002', 
     (SELECT id FROM crop_types WHERE code = 'TOMATO'), '2025-05-01', '2025-10-15',
     'mid', 'Tomate Cœur de Bœuf', 'Sous serre chauffée, production intensive', true),
     
    -- Marie Dubois's crops
    ('750e8400-e29b-41d4-a716-446655440003', '650e8400-e29b-41d4-a716-446655440003', 
     (SELECT id FROM crop_types WHERE code = 'WHEAT'), '2024-10-20', '2025-07-25',
     'late', 'Blé tendre Renan (Bio)', 'Certification AB, pas de traitement chimique', true),
     
    ('750e8400-e29b-41d4-a716-446655440004', '650e8400-e29b-41d4-a716-446655440004', 
     (SELECT id FROM crop_types WHERE code = 'LETTUCE'), '2025-06-01', '2025-08-15',
     'mid', 'Laitue Batavia blonde', 'Rotation avec radis, culture intercalaire', true),
     
    -- Pierre Bernard's crops
    ('750e8400-e29b-41d4-a716-446655440005', '650e8400-e29b-41d4-a716-446655440005', 
     (SELECT id FROM crop_types WHERE code = 'SUNFLOWER'), '2025-04-25', '2025-09-15',
     'mid', 'Tournesol oléique Extrasol', 'Objectif 35 qx/ha, contrat avec coopérative', true)
ON CONFLICT (id) DO NOTHING;

-- ============================================================================
-- Sample Irrigation Events (Recent history)
-- ============================================================================
INSERT INTO irrigation_events (id, parcel_crop_id, event_date, duration_minutes, water_applied_mm, source, notes)
VALUES 
    -- Jean Martin's irrigation history
    ('850e8400-e29b-41d4-a716-446655440001', '750e8400-e29b-41d4-a716-446655440001', 
     '2025-09-28', 45, 12.0, 'manual', 'Irrigation avant floraison'),
    ('850e8400-e29b-41d4-a716-446655440002', '750e8400-e29b-41d4-a716-446655440001', 
     '2025-09-25', 60, 15.0, 'manual', 'Complément après période sèche'),
     
    ('850e8400-e29b-41d4-a716-446655440003', '750e8400-e29b-41d4-a716-446655440002', 
     '2025-10-01', 30, 8.0, 'manual', 'Arrosage quotidien tomates'),
     
    -- Marie Dubois's irrigation  
    ('850e8400-e29b-41d4-a716-446655440004', '750e8400-e29b-41d4-a716-446655440004', 
     '2025-09-30', 25, 6.0, 'manual', 'Maintien humidité laitues'),
     
    -- Pierre Bernard's irrigation
    ('850e8400-e29b-41d4-a716-446655440005', '750e8400-e29b-41d4-a716-446655440005', 
     '2025-09-26', 90, 20.0, 'manual', 'Irrigation avant récolte tournesol')
ON CONFLICT (id) DO NOTHING;

-- ============================================================================
-- User Preferences (Default settings)
-- ============================================================================
INSERT INTO user_preferences (user_id, language, timezone, units_system, 
                              email_notifications, sms_notifications, 
                              soil_moisture_alert_threshold, temperature_alert_threshold)
VALUES 
    ('550e8400-e29b-41d4-a716-446655440001', 
     'fr', 'Europe/Paris', 'metric', true, false, 0.25, 35.0),
     
    ('550e8400-e29b-41d4-a716-446655440002', 
     'fr', 'Europe/Paris', 'metric', true, true, 0.30, 40.0),
     
    ('550e8400-e29b-41d4-a716-446655440003', 
     'fr', 'Europe/Paris', 'metric', true, false, 0.28, 38.0)
ON CONFLICT (user_id) DO NOTHING;

-- ============================================================================
-- Update statistics and trigger recalculation
-- ============================================================================

-- Force update of current Kc for all active crops (triggers will recalculate)
UPDATE parcel_crops SET updated_at = CURRENT_TIMESTAMP WHERE is_active = true;

-- Add some comments for documentation
COMMENT ON TABLE users IS 'Sample test users: Jean Martin (corn+tomato), Marie Dubois (wheat+lettuce bio), Pierre Bernard (sunflower)';
COMMENT ON TABLE parcels IS 'Test parcels around Poitiers region with various soil types and irrigation systems';
COMMENT ON TABLE parcel_crops IS 'Active crops for 2025 season with different growth stages';

-- Verification queries (for debugging)
-- SELECT COUNT(*) as total_users FROM users WHERE is_active = true;
-- SELECT COUNT(*) as total_parcels FROM parcels WHERE is_active = true;  
-- SELECT COUNT(*) as active_crops FROM parcel_crops WHERE is_active = true;
-- SELECT u.first_name, u.last_name, p.name, ct.name_fr, pc.current_stage, pc.days_since_planting
-- FROM users u 
-- JOIN parcels p ON u.id = p.user_id
-- JOIN parcel_crops pc ON p.id = pc.parcel_id  
-- JOIN crop_types ct ON pc.crop_type_id = ct.id
-- WHERE u.is_active = true AND p.is_active = true AND pc.is_active = true
-- ORDER BY u.last_name, p.name;
