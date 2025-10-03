# Route de prédiction avec données collectées
# Nouvelle route qui récupère les données de la base PostgreSQL

import asyncpg
import os
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from fastapi import HTTPException
from pydantic import BaseModel

class DatabasePredictionRequest(BaseModel):
    """Requête de prédiction basée sur les données collectées"""
    location: str = "Poitiers"
    culture: str = "maïs" 
    stade: str = "floraison"
    jours_plantation: int = 75

class DatabasePredictionResponse(BaseModel):
    """Réponse de prédiction avec données collectées"""
    success: bool
    irrigation_mm: float
    confidence: float
    model_version: str
    prediction_date: str
    collected_data: Dict[str, Any]
    interpretation: str

# Configuration base de données
DATABASE_CONFIG = {
    'host': os.getenv('POSTGRES_HOST', 'localhost'),
    'port': int(os.getenv('POSTGRES_PORT', 5432)),
    'database': os.getenv('POSTGRES_DB', 'agriblue_waterflue'),
    'user': os.getenv('POSTGRES_USER', 'agriblue_user'),
    'password': os.getenv('POSTGRES_PASSWORD', 'agriblue_pass123')
}

async def get_latest_environmental_data(location: str = "Poitiers") -> Dict[str, Any]:
    """Récupère les dernières données environnementales de la base"""
    
    try:
        # Connexion à PostgreSQL
        conn = await asyncpg.connect(**DATABASE_CONFIG)
        
        # Requête pour récupérer les dernières données météo
        weather_query = """
        SELECT temperature, feels_like, air_humidity, pressure, wind_speed, wind_direction, cloudiness
        FROM weather_data 
        WHERE location_city = $1
        ORDER BY timestamp DESC 
        LIMIT 1
        """
        
        # Requête pour récupérer les dernières données de sol
        soil_query = """
        SELECT soil_moisture, soil_type, ph_level, organic_matter, nitrogen, phosphorus, potassium
        FROM soil_data 
        WHERE location_city = $1
        ORDER BY timestamp DESC 
        LIMIT 1
        """
        
        # Requête pour récupérer les précipitations des 7 derniers jours
        precipitation_query = """
        SELECT COALESCE(SUM(precipitation_7d), 0) as total_precipitation_7d
        FROM weather_data 
        WHERE location_city = $1 
        AND timestamp >= NOW() - INTERVAL '7 days'
        """
        
        # Exécution des requêtes
        weather_data = await conn.fetchrow(weather_query, location)
        soil_data = await conn.fetchrow(soil_query, location)  
        precipitation_data = await conn.fetchrow(precipitation_query, location)
        
        await conn.close()
        
        if not weather_data or not soil_data:
            raise ValueError(f"Aucune donnée trouvée pour {location}")
        
        # Formatage des données collectées
        collected_data = {
            # Données météo
            "temperature": float(weather_data['temperature']) if weather_data['temperature'] else 20.0,
            "feels_like": float(weather_data['feels_like']) if weather_data['feels_like'] else 20.0,
            "humidite_air": float(weather_data['air_humidity']) if weather_data['air_humidity'] else 60.0,
            "pression": float(weather_data['pressure']) if weather_data['pressure'] else 1013.0,
            "vent": float(weather_data['wind_speed']) if weather_data['wind_speed'] else 2.5,
            "wind_direction": int(weather_data['wind_direction']) if weather_data['wind_direction'] else 180,
            "cloudiness": int(weather_data['cloudiness']) if weather_data['cloudiness'] else 50,
            
            # Données de sol
            "humidite_sol": float(soil_data['soil_moisture']) * 100 if soil_data['soil_moisture'] else 30.0,  # Conversion en %
            "type_sol": str(soil_data['soil_type']) if soil_data['soil_type'] else "limoneux",
            "ph_level": float(soil_data['ph_level']) if soil_data['ph_level'] else 7.0,
            "organic_matter": float(soil_data['organic_matter']) if soil_data['organic_matter'] else 3.0,
            
            # Précipitations
            "pluie_7j": float(precipitation_data['total_precipitation_7d']) if precipitation_data['total_precipitation_7d'] else 0.0,
            
            # Autres paramètres calculés
            "jour_annee": datetime.now().timetuple().tm_yday,
            "location": location
        }
        
        return collected_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération des données : {str(e)}")

def format_collected_data_for_prediction(collected_data: Dict[str, Any], culture: str, stade: str, jours_plantation: int) -> 'IrrigationPredictionRequest':
    """Formate les données collectées pour la prédiction ML"""
    from api.prediction_routes import IrrigationPredictionRequest
    
    return IrrigationPredictionRequest(
        culture=culture,
        stade=stade,
        jours_plantation=jours_plantation,
        temperature=collected_data.get('temperature', 20.0),
        humidite_air=collected_data.get('humidite_air', 60.0),
        pluie_7j=collected_data.get('pluie_7j', 0.0),
        humidite_sol=collected_data.get('humidite_sol', 30.0),
        type_sol=collected_data.get('type_sol', 'limoneux'),
        jour_annee=collected_data.get('jour_annee', 276),
        vent=collected_data.get('vent', 2.5),
        pression=collected_data.get('pression', 1013.0)
    )