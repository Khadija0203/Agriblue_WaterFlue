# API Gateway - Main Application
# AgriBlue WaterFlue - Point d'entrée unifié pour tous les microservices

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.config import settings
from app.routes import prediction_routes, health_routes, realtime_data_routes
from app.middleware.logging_middleware import LoggingMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API Gateway for AgriBlue WaterFlue - Intelligent Irrigation Platform",
    docs_url=f"{settings.api_prefix}/docs",
    redoc_url=f"{settings.api_prefix}/redoc",
    openapi_url=f"{settings.api_prefix}/openapi.json"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)

# Add custom logging middleware
app.add_middleware(LoggingMiddleware)

# Include routers
app.include_router(
    health_routes.router,
    prefix=settings.api_prefix,
    tags=["Health"]
)

app.include_router(
    prediction_routes.router,
    prefix=f"{settings.api_prefix}/predict",
    tags=["Predictions"]
)

app.include_router(
    realtime_data_routes.router,
    prefix=settings.api_prefix,
    tags=["Real-time Data"]
)

@app.on_event("startup")
async def startup_event():
    """Execute on application startup"""
    logger.info(f"🚀 Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"📡 Data Collector: {settings.data_collector_url}")
    logger.info(f"🤖 Predictive AI: {settings.predictive_ai_url}")
    logger.info(f"💬 Gen AI Assistant: {settings.gen_ai_url}")
    logger.info(f"🗄️  Database: {settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}")

@app.on_event("shutdown")
async def shutdown_event():
    """Execute on application shutdown"""
    logger.info(f"👋 Shutting down {settings.app_name}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
