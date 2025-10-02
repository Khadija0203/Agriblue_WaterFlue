"""
Configuration du microservice Data Collector
MVP focalisé sur Poitiers
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Configuration de l'application"""
    
    # Environnement
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    
    # Database
    database_url: str = "postgresql+asyncpg://agriblue_user:changeme123@localhost:5432/agriblue_db"
    
    # Configuration Poitiers (hard-codée pour MVP)
    default_city: str = "Poitiers"
    default_latitude: float = 46.5802
    default_longitude: float = 0.3404
    default_department: str = "86"
    default_region: str = "Nouvelle-Aquitaine"
    
    # API Keys
    openweather_api_key: Optional[str] = None
    openweather_base_url: str = "https://api.openweathermap.org/data/2.5"
    
    # SoilGrids (gratuit, pas de clé)
    soilgrids_base_url: str = "https://rest.isric.org/soilgrids/v2.0"
    
    # Copernicus Sentinel Hub (pour humidité sol via Sentinel-1)
    sentinel_hub_client_id: Optional[str] = None
    sentinel_hub_client_secret: Optional[str] = None
    sentinel_hub_instance_id: Optional[str] = None
    sentinel_hub_oauth_url: str = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
    
    # Scraping configuration
    scraping_user_agent: str = "AgriBlue-WaterFlue-Bot/1.0"
    scraping_timeout: int = 30
    cache_duration_hours: int = 24
    
    # Sources réglementations
    propluvia_url: str = "https://propluvia.developpement-durable.gouv.fr"
    prefecture_vienne_url: str = "https://www.vienne.gouv.fr"
    
    # API Configuration
    api_title: str = "AgriBlue WaterFlue - Data Collector"
    api_version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Configuration Poitiers - Zone Pilote (hard-codée)
POITIERS_CONFIG = {
    "city": "Poitiers",
    "latitude": 46.5802,
    "longitude": 0.3404,
    "department": "86",
    "department_name": "Vienne",
    "region": "Nouvelle-Aquitaine",
    "bbox": {
        "min_lat": 46.50,
        "min_lon": 0.28,
        "max_lat": 46.66,
        "max_lon": 0.40
    },
    "agriculture": {
        "main_crops": ["céréales", "tournesol", "maïs"],
        "irrigation_needs": "moderate_to_high",
        "soil_type": "argilo-calcaire"
    }
}


# Instance globale des settings
settings = Settings()


def get_settings() -> Settings:
    """Retourne l'instance des settings"""
    return settings


def get_poitiers_config() -> dict:
    """Retourne la configuration hard-codée pour Poitiers"""
    return POITIERS_CONFIG
