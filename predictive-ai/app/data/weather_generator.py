# Générateur de données logiques pour l'entraînement et le test
# Adapté du code Google Colab AgriBlue WaterFlue

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random
from typing import Dict, Any


class WeatherDataGenerator:
    """Générateur de données pour l'entrainement et le test"""

    def __init__(self, seed=42):
        """Initialisation du générateur avec seed pour reproductibilité"""
        random.seed(seed)
        np.random.seed(seed)
        
        # Paramètres saisonniers
        self.season_params = {
            'spring': {'temp_base': 15, 'temp_var': 8, 'rain_prob': 0.4, 'rain_intensity': 15},
            'summer': {'temp_base': 25, 'temp_var': 10, 'rain_prob': 0.2, 'rain_intensity': 25},
            'autumn': {'temp_base': 12, 'temp_var': 6, 'rain_prob': 0.5, 'rain_intensity': 12},
            'winter': {'temp_base': 5, 'temp_var': 5, 'rain_prob': 0.6, 'rain_intensity': 8}
        }
        
        # Stades phénologiques par culture (jours après plantation)
        self.phenology_stages = {
            'maïs': {
                'semis': (0, 15),
                'levée': (15, 30),
                'croissance': (30, 60),
                'floraison': (60, 90),  # STADE CRITIQUE
                'remplissage': (90, 120),  # STADE CRITIQUE
                'maturation': (120, 150)
            },
            'tomate': {
                'plantation': (0, 20),
                'croissance': (20, 45),
                'floraison': (45, 70),  # STADE CRITIQUE
                'nouaison': (70, 100),  # STADE CRITIQUE
                'récolte': (100, 140)
            }
        }
        
        # Types de sol avec caractéristiques
        self.soil_types = {
            'argileux': {'infiltration': 0.3, 'retention': 0.9, 'drainage': 0.2},
            'limoneux': {'infiltration': 0.6, 'retention': 0.7, 'drainage': 0.5},
            'sableux': {'infiltration': 0.9, 'retention': 0.3, 'drainage': 0.8}
        }

    def get_phenology_stage(self, crop_type: str, days_since_planting: int) -> str:
        """Détermine le stade phénologique selon la culture et jours plantation"""
        stages = self.phenology_stages[crop_type]
        for stage, (start, end) in stages.items():
            if start <= days_since_planting < end:
                return stage
        return list(stages.keys())[-1]  # Dernier stade si dépassement

    def generate_season_params(self, day_of_year: int) -> Dict[str, Any]:
        """Génère les paramètres saisonniers selon le jour de l'année"""
        if 80 <= day_of_year < 172:  # Mars-Juin (printemps)
            season = 'spring'
        elif 172 <= day_of_year < 266:  # Juin-Septembre (été)
            season = 'summer'
        elif 266 <= day_of_year < 355:  # Septembre-Décembre (automne)
            season = 'autumn'
        else:  # Décembre-Mars (hiver)
            season = 'winter'
        
        base_params = self.season_params[season].copy()
        
        # Variation aléatoire ±20%
        for key in ['temp_base', 'temp_var', 'rain_intensity']:
            variation = np.random.uniform(0.8, 1.2)
            base_params[key] *= variation
            
        return base_params

    def generate_weather_record(self, day_of_year: int, prev_rainfall: float = 0) -> Dict[str, float]:
        """Génère un enregistrement météo réaliste"""
        params = self.generate_season_params(day_of_year)
        
        # Température avec cohérence temporelle
        temp_base = params['temp_base']
        temp_variation = params['temp_var']
        
        # Tendance sur plusieurs jours (autocorrélation)
        temp_trend = np.random.uniform(-2, 2)
        temperature_avg = temp_base + np.random.normal(temp_trend, temp_variation/3)
        temperature_min = temperature_avg - np.random.uniform(3, 8)
        temperature_max = temperature_avg + np.random.uniform(3, 8)
        
        # Humidité corrélée inversement à température
        humidity_base = max(30, min(95, 85 - (temperature_avg - 15) * 2))
        humidity_avg = humidity_base + np.random.normal(0, 10)
        humidity_avg = max(25, min(95, humidity_avg))
        
        # Précipitations avec persistance
        rain_prob = params['rain_prob']
        if prev_rainfall > 0:  # Persistance pluie
            rain_prob *= 1.5
        
        rainfall_daily = 0
        if np.random.random() < rain_prob:
            rainfall_daily = np.random.exponential(params['rain_intensity'])
            rainfall_daily = min(rainfall_daily, 80)  # Max 80mm/jour
        
        # Autres paramètres météo
        wind_speed = max(0, np.random.normal(8, 4))
        pressure = np.random.normal(1013, 15)
        cloudiness = max(0, min(100, humidity_avg + np.random.normal(0, 20)))
        
        # ET0 (évapotranspiration de référence) - corrélée à temp/vent/humidité
        et0_base = max(0, (temperature_avg - 5) * 0.15 + wind_speed * 0.1 - humidity_avg * 0.02)
        et0_daily = max(0, et0_base + np.random.normal(0, 0.5))
        
        return {
            'temperature_avg': round(temperature_avg, 1),
            'temperature_min': round(temperature_min, 1),
            'temperature_max': round(temperature_max, 1),
            'humidity_avg': round(humidity_avg, 1),
            'rainfall_daily': round(rainfall_daily, 1),
            'wind_speed': round(wind_speed, 1),
            'pressure': round(pressure, 1),
            'cloudiness': round(cloudiness, 1),
            'et0_daily': round(et0_daily, 2)
        }

    def generate_soil_record(self, soil_type: str, rainfall_7d: float, prev_moisture: float = None) -> Dict[str, float]:
        """Génère données sol réalistes selon type et météo"""
        soil_props = self.soil_types[soil_type]
        
        # Humidité sol basée sur pluie récente et type sol
        moisture_base = min(95, rainfall_7d * soil_props['retention'] * 0.8)
        
        # Persistance humidité (autocorrélation)
        if prev_moisture is not None:
            moisture_base = 0.7 * prev_moisture + 0.3 * moisture_base
        
        # Variation aléatoire
        soil_moisture = moisture_base + np.random.normal(0, 8)
        soil_moisture = max(10, min(95, soil_moisture))
        
        return {
            'soil_moisture': round(soil_moisture, 1),
            'soil_type': soil_type
        }

    def generate_dataset(self, n_samples: int = 7000) -> pd.DataFrame:
        """Génère un dataset complet avec n_samples échantillons"""
        print(f"🌱 Génération de {n_samples} échantillons d'entraînement...")
        
        records = []
        
        # Variables pour continuité temporelle
        prev_rainfall = 0
        prev_moisture = None
        
        for i in range(n_samples):
            if i % 1000 == 0:
                print(f"   Progression: {i}/{n_samples} échantillons")
            
            # Paramètres aléatoires
            day_of_year = np.random.randint(1, 366)
            crop_type = np.random.choice(['maïs', 'tomate'])
            soil_type = np.random.choice(['argileux', 'limoneux', 'sableux'])
            days_since_planting = np.random.randint(0, 150)
            
            # Génération météo
            weather = self.generate_weather_record(day_of_year, prev_rainfall)
            
            # Calcul pluie 7 jours (simulation)
            rainfall_7d = weather['rainfall_daily']
            for _ in range(6):  # 6 jours précédents
                prev_day_rain = self.generate_weather_record(day_of_year - np.random.randint(1, 7))['rainfall_daily']
                rainfall_7d += prev_day_rain
            rainfall_7d = round(rainfall_7d, 1)
            
            # Génération sol
            soil = self.generate_soil_record(soil_type, rainfall_7d, prev_moisture)
            
            # Stade phénologique
            phenology_stage = self.get_phenology_stage(crop_type, days_since_planting)
            
            # Assemblage record
            record = {
                'day_of_year': day_of_year,
                'crop_type': crop_type,
                'days_since_planting': days_since_planting,
                'phenology_stage': phenology_stage,
                'rainfall_7d': rainfall_7d,
                **weather,
                **soil
            }
            
            records.append(record)
            
            # Mise à jour variables continuité
            prev_rainfall = weather['rainfall_daily']
            prev_moisture = soil['soil_moisture']
        
        df = pd.DataFrame(records)
        print(f"✅ Dataset généré : {len(df)} échantillons")
        return df


if __name__ == "__main__":
    # Test du générateur
    generator = WeatherDataGenerator(seed=42)
    dataset = generator.generate_dataset(n_samples=100)  # Test avec 100 échantillons
    
    print("\n📊 Aperçu du dataset :")
    print(dataset.head())
    
    print("\n📈 Statistiques :")
    print(f"Cultures : {dataset['crop_type'].value_counts().to_dict()}")
    print(f"Types sol : {dataset['soil_type'].value_counts().to_dict()}")
    print(f"Température moyenne : {dataset['temperature_avg'].mean():.1f}°C")
    print(f"Pluie 7j moyenne : {dataset['rainfall_7d'].mean():.1f}mm")