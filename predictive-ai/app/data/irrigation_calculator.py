# Calculateur de besoins en irrigation selon formules agronomiques
# Adapté du code Google Colab AgriBlue WaterFlue

import pandas as pd
import numpy as np
from typing import Dict, Any


class IrrigationCalculator:
    """Calcul du besoin en irrigation selon formules agronomiques FAO-56"""

    def __init__(self):
        """Initialisation avec coefficients cultures (Kc) selon stades phénologiques"""
        
        # Coefficients culturaux Kc selon FAO-56
        self.kc_values = {
            'maïs': {
                'semis': 0.4,
                'levée': 0.7,
                'croissance': 0.8,
                'floraison': 1.2,     # STADE CRITIQUE
                'remplissage': 1.15,  # STADE CRITIQUE  
                'maturation': 0.6
            },
            'tomate': {
                'plantation': 0.5,
                'croissance': 0.8,
                'floraison': 1.15,    # STADE CRITIQUE
                'nouaison': 1.1,      # STADE CRITIQUE
                'récolte': 0.8
            }
        }
        
        # Réserve utile selon type de sol (mm/m de sol)
        self.soil_water_capacity = {
            'argileux': 180,    # 150-200 mm/m
            'limoneux': 125,    # 100-150 mm/m  
            'sableux': 60       # 40-80 mm/m
        }
        
        # Profondeur racinaire effective par culture (cm)
        self.root_depth = {
            'maïs': 100,      # 80-120 cm
            'tomate': 60      # 50-80 cm
        }

    def calculate_etp_penman_monteith(
        self, 
        temp_avg: float, 
        temp_min: float, 
        temp_max: float,
        humidity_avg: float, 
        wind_speed: float, 
        pressure: float = 1013.0
    ) -> float:
        """
        Calcul ETP selon formule Penman-Monteith simplifiée (FAO-56)
        
        Args:
            temp_avg: Température moyenne (°C)
            temp_min: Température minimale (°C) 
            temp_max: Température maximale (°C)
            humidity_avg: Humidité relative moyenne (%)
            wind_speed: Vitesse vent à 2m (m/s)
            pressure: Pression atmosphérique (hPa)
            
        Returns:
            ETP en mm/jour
        """
        
        # Pression vapeur saturante (kPa)
        es_min = 0.6108 * np.exp(17.27 * temp_min / (temp_min + 237.3))
        es_max = 0.6108 * np.exp(17.27 * temp_max / (temp_max + 237.3))
        es = (es_min + es_max) / 2
        
        # Pression vapeur réelle (kPa)
        ea = es * humidity_avg / 100
        
        # Pente courbe pression vapeur (kPa/°C)
        delta = 4098 * es / ((temp_avg + 237.3) ** 2)
        
        # Constante psychrométrique (kPa/°C)
        gamma = 0.665 * pressure / 1000
        
        # Rayonnement net simplifié (MJ/m²/jour)
        # Approximation basée sur température et latitude moyenne France
        rn = 15 + 0.3 * temp_avg  # Formule simplifiée
        
        # ETP Penman-Monteith (mm/jour)
        numerator = 0.408 * delta * rn + gamma * 900 / (temp_avg + 273) * wind_speed * (es - ea)
        denominator = delta + gamma * (1 + 0.34 * wind_speed)
        
        etp = numerator / denominator
        
        return max(0, etp)  # ETP ne peut être négative

    def calculate_etc(self, etp: float, crop_type: str, phenology_stage: str) -> float:
        """
        Calcul évapotranspiration culture (ETc = ETP × Kc)
        
        Args:
            etp: Évapotranspiration potentielle (mm/jour)
            crop_type: Type de culture ('maïs', 'tomate')
            phenology_stage: Stade phénologique
            
        Returns:
            ETc en mm/jour
        """
        kc = self.kc_values.get(crop_type, {}).get(phenology_stage, 0.8)
        return etp * kc

    def calculate_effective_rainfall(self, rainfall_7d: float) -> float:
        """
        Calcul pluie efficace selon formule USDA
        
        Args:
            rainfall_7d: Précipitations 7 derniers jours (mm)
            
        Returns:
            Pluie efficace (mm)
        """
        
        # Pluie moyenne journalière
        daily_rain = rainfall_7d / 7
        
        # Formule USDA pour pluie efficace
        if daily_rain <= 0:
            return 0
        elif daily_rain <= 5:
            effective = daily_rain * 0.95
        elif daily_rain <= 10:
            effective = daily_rain * 0.9
        elif daily_rain <= 25:
            effective = daily_rain * 0.8
        else:
            effective = daily_rain * 0.6  # Pertes ruissellement importantes
            
        # Sur 7 jours avec décroissance temporelle
        total_effective = 0
        for day in range(7):
            day_weight = 1 - (day * 0.1)  # Poids décroissant (jour récent = plus important)
            total_effective += effective * day_weight
            
        return max(0, total_effective)

    def calculate_soil_water_contribution(self, soil_moisture: float, soil_type: str) -> float:
        """
        Calcul contribution eau du sol selon humidité et type
        
        Args:
            soil_moisture: Humidité sol actuelle (%)
            soil_type: Type de sol ('argileux', 'limoneux', 'sableux')
            
        Returns:
            Eau disponible du sol (mm)
        """
        
        # Réserve utile maximale pour 1m de sol
        max_capacity = self.soil_water_capacity.get(soil_type, 100)
        
        # Seuil de flétrissement permanent (% de RU max)
        wilting_point = {
            'argileux': 0.3,   # 30% de RU
            'limoneux': 0.25,  # 25% de RU
            'sableux': 0.2     # 20% de RU
        }.get(soil_type, 0.25)
        
        # Eau utilisable = humidité actuelle - point flétrissement
        if soil_moisture < wilting_point * 100:
            return 0  # Pas d'eau disponible
        
        # Eau disponible proportionnelle à l'humidité
        available_water = (soil_moisture / 100) * max_capacity
        
        return max(0, available_water)

    def calculate_irrigation_need(self, row: pd.Series) -> float:
        """
        Calcul besoin irrigation selon bilan hydrique
        
        FORMULE : Irrigation = ETc - Pluie_efficace - Eau_sol
        
        Args:
            row: Ligne DataFrame avec toutes les données météo/sol/culture
            
        Returns:
            Besoin irrigation (mm/jour) - 0 si pas besoin
        """
        
        try:
            # 1. Calcul ETP Penman-Monteith
            etp = self.calculate_etp_penman_monteith(
                temp_avg=row['temperature_avg'],
                temp_min=row['temperature_min'], 
                temp_max=row['temperature_max'],
                humidity_avg=row['humidity_avg'],
                wind_speed=row['wind_speed'],
                pressure=row.get('pressure', 1013.0)
            )
            
            # 2. Calcul ETc = ETP × Kc
            etc = self.calculate_etc(
                etp=etp,
                crop_type=row['crop_type'],
                phenology_stage=row['phenology_stage']
            )
            
            # 3. Pluie efficace
            effective_rain = self.calculate_effective_rainfall(row['rainfall_7d'])
            
            # 4. Contribution eau du sol
            soil_water = self.calculate_soil_water_contribution(
                soil_moisture=row['soil_moisture'],
                soil_type=row['soil_type']
            )
            
            # 5. Bilan hydrique : Besoin = ETc - Apports
            irrigation_need = etc - (effective_rain + soil_water * 0.1)  # Sol contribue à 10%/jour
            
            # 6. Seuils et ajustements
            
            # Pas d'irrigation si besoin < 2mm (seuil technique)
            if irrigation_need < 2:
                irrigation_need = 0
                
            # Majoration stades critiques
            critical_stages = ['floraison', 'remplissage', 'nouaison']
            if row['phenology_stage'] in critical_stages:
                irrigation_need *= 1.1  # +10% en période critique
                
            # Ajustement selon type sol
            soil_factor = {
                'sableux': 1.2,      # +20% (drainage rapide)
                'limoneux': 1.0,     # Référence
                'argileux': 0.9      # -10% (meilleure rétention)
            }.get(row['soil_type'], 1.0)
            
            irrigation_need *= soil_factor
            
            # Limitation max 12mm/jour (technique)
            irrigation_need = min(irrigation_need, 12)
            
            return max(0, round(irrigation_need, 1))
            
        except Exception as e:
            print(f"Erreur calcul irrigation : {e}")
            return 0.0


def add_labels_to_dataset(input_file: str, output_file: str) -> pd.DataFrame:
    """
    Ajoute la colonne 'irrigation_mm' au dataset
    
    Args:
        input_file: Fichier CSV d'entrée
        output_file: Fichier CSV de sortie avec labels
        
    Returns:
        DataFrame avec labels d'irrigation
    """
    
    print(f"📊 Ajout des labels d'irrigation...")
    
    # Chargement dataset
    df = pd.read_csv(input_file)
    
    # Calcul labels
    calculator = IrrigationCalculator()
    df['irrigation_mm'] = df.apply(calculator.calculate_irrigation_need, axis=1)
    
    # Statistiques
    print(f"\n📈 Statistiques des labels :")
    print(f"   • Total échantillons : {len(df)}")
    print(f"   • Labels = 0 : {(df['irrigation_mm'] == 0).sum()} ({(df['irrigation_mm'] == 0).sum()/len(df)*100:.1f}%)")
    print(f"   • Labels > 0 : {(df['irrigation_mm'] > 0).sum()} ({(df['irrigation_mm'] > 0).sum()/len(df)*100:.1f}%)")
    print(f"   • Irrigation moyenne : {df[df['irrigation_mm'] > 0]['irrigation_mm'].mean():.2f} mm/jour")
    print(f"   • Irrigation max : {df['irrigation_mm'].max():.1f} mm/jour")
    
    # Sauvegarde
    df.to_csv(output_file, index=False)
    print(f"✅ Dataset avec labels sauvegardé : {output_file}")
    
    return df


if __name__ == "__main__":
    # Test du calculateur
    calculator = IrrigationCalculator()
    
    # Données test
    test_data = pd.Series({
        'temperature_avg': 25.0,
        'temperature_min': 18.0,
        'temperature_max': 32.0,
        'humidity_avg': 65.0,
        'wind_speed': 2.5,
        'pressure': 1013.0,
        'rainfall_7d': 15.0,
        'soil_moisture': 45.0,
        'soil_type': 'limoneux',
        'crop_type': 'maïs',
        'phenology_stage': 'floraison'
    })
    
    irrigation_need = calculator.calculate_irrigation_need(test_data)
    print(f"🌾 Test calcul irrigation : {irrigation_need} mm/jour")
    print(f"   Conditions : {test_data['crop_type']} en {test_data['phenology_stage']}")
    print(f"   Sol {test_data['soil_type']} à {test_data['soil_moisture']}% humidité")