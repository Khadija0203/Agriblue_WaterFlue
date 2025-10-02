# Main FastAPI app for Predictive AI Service
# AgriBlue WaterFlue - Service de prédiction ML

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import os

from api.prediction_routes import router as prediction_router

# Configuration logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Création app FastAPI
app = FastAPI(
    title="AgriBlue Predictive AI",
    version="1.0.0",
    description="Service de prédiction ML pour irrigation intelligente",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # À restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(prediction_router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    """Démarrage du service"""
    logger.info("🚀 Démarrage AgriBlue Predictive AI Service")
    logger.info("🤖 Modèle ML Ensemble : RandomForest + GradientBoosting")
    logger.info("📊 Features : Météo + Sol + Culture + Phénologie")

@app.on_event("shutdown")
async def shutdown_event():
    """Arrêt du service"""
    logger.info("👋 Arrêt AgriBlue Predictive AI Service")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "AgriBlue Predictive AI",
        "version": "1.0.0",
        "model_type": "Ensemble (RandomForest + GradientBoosting)"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )