"""
AgriBlue WaterFlue - Data Collector Microservice
MVP focalisé sur Poitiers
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import sys

from app.config import settings, POITIERS_CONFIG

# Configuration du logging
logger.remove()
logger.add(
    sys.stdout,
    colorize=True,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    level=settings.log_level
)

# Création de l'application FastAPI
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description=f"""
    🌱 **AgriBlue WaterFlue - Data Collector**
    
    Microservice de collecte de données agricoles pour l'irrigation intelligente.
    
    **MVP focalisé sur Poitiers** (Vienne - 86)
    
    ## Sources de données
    - 🌤️ **OpenWeather** : Météo actuelle et prévisions
    - 🌱 **SoilGrids ISRIC** : Type de sol et propriétés pédologiques
    - 💧 **Copernicus Sentinel-1** : Humidité du sol
    - 📜 **Web Scraping** : Réglementations eau (Propluvia)
    
    ## Zone pilote
    - **Ville** : {POITIERS_CONFIG['city']}
    - **Coordonnées** : {POITIERS_CONFIG['latitude']}, {POITIERS_CONFIG['longitude']}
    - **Département** : {POITIERS_CONFIG['department']} ({POITIERS_CONFIG['department_name']})
    - **Région** : {POITIERS_CONFIG['region']}
    """,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # À restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Actions au démarrage de l'application"""
    logger.info("🚀 Démarrage du Data Collector Microservice")
    logger.info(f"📍 Zone pilote : {POITIERS_CONFIG['city']}")
    logger.info(f"🌍 Coordonnées : {POITIERS_CONFIG['latitude']}, {POITIERS_CONFIG['longitude']}")
    logger.info(f"🏛️ Département : {POITIERS_CONFIG['department_name']} ({POITIERS_CONFIG['department']})")
    
    # Initialize database
    try:
        from app.db.database import init_db, check_db_connection
        
        logger.info("🗄️ Initializing database connection...")
        if await check_db_connection():
            logger.info("✅ Database connection successful")
            await init_db()
        else:
            logger.warning("⚠️ Database connection failed - Running without persistence")
    except Exception as e:
        logger.warning(f"⚠️ Database initialization failed: {e}")
        logger.warning("   Service will run without database persistence")
    
    # Vérification des API keys
    if not settings.openweather_api_key:
        logger.warning("⚠️ OPENWEATHER_API_KEY non configurée - Obtenez-en une sur https://openweathermap.org/api")
    else:
        logger.info("✅ OpenWeather API configurée")
        
    logger.info("🌱 SoilGrids ISRIC : Données de type de sol (gratuit, pas de clé API)")
    
    if not all([settings.sentinel_hub_client_id, settings.sentinel_hub_client_secret, settings.sentinel_hub_instance_id]):
        logger.warning("⚠️ Sentinel Hub non configuré - Créer un compte sur https://dataspace.copernicus.eu/")
        logger.warning("   SENTINEL_HUB_CLIENT_ID, SENTINEL_HUB_CLIENT_SECRET, SENTINEL_HUB_INSTANCE_ID requis")
    else:
        logger.info("✅ Copernicus Sentinel Hub configuré pour humidité du sol")


@app.on_event("shutdown")
async def shutdown_event():
    """Actions à l'arrêt de l'application"""
    logger.info("🛑 Arrêt du Data Collector Microservice")
    
    # Close database connections
    try:
        from app.db.database import close_db
        await close_db()
    except Exception as e:
        logger.error(f"❌ Error closing database: {e}")


@app.get("/")
async def root():
    """Endpoint racine - Informations sur le service"""
    return {
        "service": "AgriBlue WaterFlue - Data Collector",
        "version": settings.api_version,
        "status": "running",
        "mvp_zone": {
            "city": POITIERS_CONFIG['city'],
            "department": POITIERS_CONFIG['department_name'],
            "region": POITIERS_CONFIG['region']
        },
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "save_data": f"{settings.api_prefix}/data/save",
            "save_poitiers": f"{settings.api_prefix}/data/poitiers/save"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "data-collector",
        "version": settings.api_version,
        "apis_configured": {
            "openweather": settings.openweather_api_key is not None,
            "sentinel_hub": all([
                settings.sentinel_hub_client_id is not None,
                settings.sentinel_hub_client_secret is not None,
                settings.sentinel_hub_instance_id is not None
            ])
        }
    }


@app.get(f"{settings.api_prefix}/config/poitiers")
async def get_poitiers_config():
    """Retourne la configuration de la zone pilote Poitiers"""
    return {
        "zone": "pilot",
        "config": POITIERS_CONFIG
    }


# Import des routes
from app.api import weather_routes, soil_routes, soil_moisture_routes, regulation_routes, data_routes

# Enregistrement des routes
# Note: Chaque router a déjà son propre préfixe (/weather, /soil, /regulations)
app.include_router(weather_routes.router)
app.include_router(soil_routes.router)
app.include_router(soil_moisture_routes.router)
app.include_router(regulation_routes.router)
app.include_router(data_routes.router, prefix=f"{settings.api_prefix}/data", tags=["Data Collection"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
