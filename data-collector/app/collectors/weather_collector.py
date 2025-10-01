"""
Collecteur de données météorologiques via OpenWeather API
Supporte n'importe quelle localisation (latitude, longitude)
"""

import httpx
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from loguru import logger

from app.config import settings
from app.models.weather_data import (
    WeatherResponse,
    WeatherForecastResponse,
    CurrentWeatherData,
    ForecastDayData,
    EvapotranspirationData,
    LocationModel
)
from app.utils.logger import log_api_call, log_execution_time


class WeatherCollector:
    """Collecteur de données météo OpenWeather"""
    
    def __init__(self):
        self.api_key = settings.openweather_api_key
        self.base_url = settings.openweather_base_url
        self.timeout = 30.0
        
    def _check_api_key(self):
        """Vérifie que la clé API est configurée"""
        if not self.api_key:
            raise ValueError(
                "OPENWEATHER_API_KEY non configurée. "
                "Veuillez définir la variable d'environnement."
            )
    
    @log_execution_time
    @log_api_call("OpenWeather", "Current Weather")
    async def get_current_weather(
        self,
        latitude: float,
        longitude: float,
        city_name: str = "Unknown",
        department: Optional[str] = None,
        region: Optional[str] = None
    ) -> WeatherResponse:
        """
        Récupère la météo actuelle pour une localisation
        
        Args:
            latitude: Latitude de la localisation
            longitude: Longitude de la localisation
            city_name: Nom de la ville (pour affichage)
            department: Département (optionnel)
            region: Région (optionnel)
            
        Returns:
            WeatherResponse avec les données actuelles
        """
        self._check_api_key()
        
        url = f"{self.base_url}/weather"
        params = {
            "lat": latitude,
            "lon": longitude,
            "appid": self.api_key,
            "units": "metric",  # Celsius
            "lang": "fr"
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
                # Extraction des données
                current = CurrentWeatherData(
                    temperature=data["main"]["temp"],
                    feels_like=data["main"]["feels_like"],
                    humidity=data["main"]["humidity"],
                    pressure=data["main"]["pressure"],
                    precipitation_mm=data.get("rain", {}).get("1h", 0.0),
                    wind_speed_kmh=data["wind"]["speed"] * 3.6,  # m/s -> km/h
                    wind_direction=data["wind"].get("deg", 0),
                    cloud_cover=data["clouds"]["all"],
                    description=data["weather"][0]["description"],
                    icon=data["weather"][0].get("icon")
                )
                
                # Calcul de l'évapotranspiration (méthode simplifiée)
                et0 = self._calculate_et0_simplified(
                    temperature=current.temperature,
                    humidity=current.humidity,
                    wind_speed_ms=data["wind"]["speed"]
                )
                
                evapotranspiration = EvapotranspirationData(et0_mm=et0)
                
                location = LocationModel(
                    city=city_name,
                    latitude=latitude,
                    longitude=longitude,
                    department=department,
                    region=region
                )
                
                logger.success(
                    f"✅ Météo collectée : {city_name} - "
                    f"{current.temperature}°C, {current.humidity}% humidité"
                )
                
                return WeatherResponse(
                    location=location,
                    current=current,
                    evapotranspiration=evapotranspiration
                )
                
            except httpx.HTTPStatusError as e:
                logger.error(f"❌ Erreur HTTP OpenWeather: {e.response.status_code}")
                raise
            except Exception as e:
                logger.error(f"❌ Erreur collecte météo: {str(e)}")
                raise
    
    @log_execution_time
    @log_api_call("OpenWeather", "5-day Forecast")
    async def get_forecast(
        self,
        latitude: float,
        longitude: float,
        city_name: str = "Unknown",
        department: Optional[str] = None,
        region: Optional[str] = None,
        days: int = 5
    ) -> WeatherForecastResponse:
        """
        Récupère les prévisions météo sur 5 jours
        
        Args:
            latitude: Latitude de la localisation
            longitude: Longitude de la localisation
            city_name: Nom de la ville
            department: Département (optionnel)
            region: Région (optionnel)
            days: Nombre de jours de prévisions (max 5)
            
        Returns:
            WeatherForecastResponse avec les prévisions
        """
        self._check_api_key()
        
        url = f"{self.base_url}/forecast"
        params = {
            "lat": latitude,
            "lon": longitude,
            "appid": self.api_key,
            "units": "metric",
            "lang": "fr"
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
                # Agrégation des prévisions par jour
                daily_forecasts = self._aggregate_daily_forecasts(data["list"], days)
                
                location = LocationModel(
                    city=city_name,
                    latitude=latitude,
                    longitude=longitude,
                    department=department,
                    region=region
                )
                
                # Calcul du résumé
                summary = self._generate_forecast_summary(daily_forecasts)
                
                logger.success(
                    f"✅ Prévisions collectées : {city_name} - {len(daily_forecasts)} jours"
                )
                
                return WeatherForecastResponse(
                    location=location,
                    forecast=daily_forecasts,
                    summary=summary
                )
                
            except httpx.HTTPStatusError as e:
                logger.error(f"❌ Erreur HTTP OpenWeather Forecast: {e.response.status_code}")
                raise
            except Exception as e:
                logger.error(f"❌ Erreur collecte prévisions: {str(e)}")
                raise
    
    def _aggregate_daily_forecasts(
        self,
        forecast_list: List[Dict[str, Any]],
        days: int
    ) -> List[ForecastDayData]:
        """Agrège les prévisions 3h en prévisions journalières"""
        daily_data = {}
        
        for item in forecast_list[:days * 8]:  # ~8 prévisions par jour
            dt = datetime.fromtimestamp(item["dt"])
            date_str = dt.strftime("%Y-%m-%d")
            
            if date_str not in daily_data:
                daily_data[date_str] = {
                    "temps": [],
                    "precip": [],
                    "humidity": [],
                    "wind": [],
                    "descriptions": []
                }
            
            daily_data[date_str]["temps"].append(item["main"]["temp"])
            daily_data[date_str]["precip"].append(item.get("rain", {}).get("3h", 0))
            daily_data[date_str]["humidity"].append(item["main"]["humidity"])
            daily_data[date_str]["wind"].append(item["wind"]["speed"] * 3.6)
            daily_data[date_str]["descriptions"].append(item["weather"][0]["description"])
        
        # Création des objets ForecastDayData
        forecasts = []
        for date_str, values in list(daily_data.items())[:days]:
            temps = values["temps"]
            precip_total = sum(values["precip"])
            
            # Probabilité de précipitations (estimée)
            precip_prob = min(100, int((precip_total / 10) * 100)) if precip_total > 0 else 0
            
            forecast = ForecastDayData(
                date=date_str,
                temp_min=min(temps),
                temp_max=max(temps),
                temp_avg=sum(temps) / len(temps),
                precipitation_mm=precip_total,
                precipitation_probability=precip_prob,
                humidity_avg=int(sum(values["humidity"]) / len(values["humidity"])),
                wind_speed_kmh=sum(values["wind"]) / len(values["wind"]),
                description=max(set(values["descriptions"]), key=values["descriptions"].count)
            )
            forecasts.append(forecast)
        
        return forecasts
    
    def _generate_forecast_summary(self, forecasts: List[ForecastDayData]) -> Dict[str, Any]:
        """Génère un résumé des prévisions"""
        total_precip = sum(f.precipitation_mm for f in forecasts)
        avg_temp = sum(f.temp_avg for f in forecasts) / len(forecasts)
        rainy_days = sum(1 for f in forecasts if f.precipitation_mm > 1)
        
        return {
            "total_precipitation_mm": round(total_precip, 1),
            "average_temperature": round(avg_temp, 1),
            "rainy_days": rainy_days,
            "irrigation_recommendation": "low" if rainy_days >= 3 else "moderate" if rainy_days >= 1 else "high"
        }
    
    def _calculate_et0_simplified(
        self,
        temperature: float,
        humidity: int,
        wind_speed_ms: float
    ) -> float:
        """
        Calcul simplifié de l'évapotranspiration de référence (ET0)
        Basé sur une formule empirique simplifiée
        
        Note: Pour production, utiliser Penman-Monteith complet
        """
        # Formule simplifiée empirique
        # ET0 ≈ 0.0023 * (T_moy + 17.8) * √(T_max - T_min) * Ra
        # Encore plus simplifié pour MVP:
        temp_factor = max(0, temperature - 5) * 0.15
        humidity_factor = (100 - humidity) / 100 * 2
        wind_factor = wind_speed_ms * 0.5
        
        et0 = temp_factor + humidity_factor + wind_factor
        
        return round(max(0, et0), 2)


# Instance globale
weather_collector = WeatherCollector()
