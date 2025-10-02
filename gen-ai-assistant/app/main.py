# Main FastAPI app for Gen AI Assistant Service
# AgriBlue WaterFlue - Service RAG + Mistral Chatbot

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
import logging
import os
from datetime import datetime

from api.chatbot_routes import router as chatbot_router

# Configuration logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Création app FastAPI
app = FastAPI(
    title="AgriBlue Gen AI Assistant",
    version="1.0.0",
    description="Service RAG + Mistral pour assistance IA conversationnelle en irrigation",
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
app.include_router(chatbot_router, prefix="/api/v1")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy", 
        "service": "AgriBlue Gen AI Assistant",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.on_event("startup")
async def startup_event():
    """Démarrage du service"""
    logger.info("🚀 Démarrage AgriBlue Gen AI Assistant Service")
    logger.info("🤖 RAG System : sentence-transformers + FAISS")
    logger.info("💬 Chatbot : Mistral API avec contexte irrigation")
    logger.info("📚 Base de connaissances : 16 documents experts")

@app.on_event("shutdown")
async def shutdown_event():
    """Arrêt du service"""
    logger.info("👋 Arrêt AgriBlue Gen AI Assistant Service")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )