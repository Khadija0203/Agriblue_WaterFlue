# Routes de prédiction pour Predictive AI Service
# AgriBlue WaterFlue - Endpoints ML

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
import pandas as pd
import numpy as np
from datetime import datetime
import os

from models.irrigation_model import IrrigationModel, train_and_evaluate_model

logger = logging.getLogger(__name__)

router = APIRouter()

# Modèle global (chargé au démarrage)
model: Optional[IrrigationModel] = None

# ============================================================================
# MODÈLES PYDANTIC
# ============================================================================

class IrrigationPredictionRequest(BaseModel):
    """Requête de prédiction d'irrigation - Format API Gateway"""
    
    # Culture et stade
    culture: str = Field(..., description="Type de culture (maïs, tomate)")
    stade: str = Field(..., description="Stade phénologique")
    jours_plantation: int = Field(..., description="Jours depuis plantation")
    
    # Météo
    temperature: float = Field(..., description="Température moyenne (°C)")
    humidite_air: float = Field(..., description="Humidité air (%)")
    pluie_7j: float = Field(..., description="Précipitations 7 jours (mm)")
    
    # Sol
    humidite_sol: float = Field(..., description="Humidité sol (%)")
    type_sol: str = Field(..., description="Type de sol (argileux, limoneux, sableux)")
    
    # Optionnel
    jour_annee: Optional[int] = Field(default=180, description="Jour de l'année")
    vent: Optional[float] = Field(default=2.5, description="Vitesse vent (m/s)")
    pression: Optional[float] = Field(default=1013.0, description="Pression (hPa)")

class IrrigationPredictionResponse(BaseModel):
    """Réponse prédiction d'irrigation"""
    
    success: bool
    irrigation_mm: float = Field(..., description="Besoin irrigation (mm/jour)")
    confidence: float = Field(..., description="Confiance prédiction (0-1)")
    
    # Métadonnées
    model_version: str
    prediction_date: str
    
    # Contexte
    input_data: Dict[str, Any]
    interpretation: str = Field(..., description="Interprétation human-readable")

class ModelTrainingRequest(BaseModel):
    """Requête entraînement modèle"""
    
    n_samples: int = Field(default=7000, description="Nombre échantillons")
    retrain: bool = Field(default=False, description="Force re-entraînement")

class ModelStatusResponse(BaseModel):
    """Status du modèle ML"""
    
    is_loaded: bool
    is_trained: bool
    model_version: str
    training_date: Optional[str]
    model_path: str

# ============================================================================
# UTILITAIRES
# ============================================================================

def load_model_if_needed():
    """Charge le modèle si pas encore chargé"""
    global model
    
    if model is None:
        model_path = 'models/saved/irrigation_model_ensemble.joblib'
        
        if os.path.exists(model_path):
            try:
                model = IrrigationModel.load_model(model_path)
                logger.info("✅ Modèle ML chargé avec succès")
            except Exception as e:
                logger.error(f"❌ Erreur chargement modèle : {e}")
                model = None
        else:
            logger.warning("⚠️ Aucun modèle sauvegardé trouvé")
            model = None

def convert_api_format_to_dataframe(request: IrrigationPredictionRequest) -> pd.DataFrame:
    """Convertit format API Gateway vers format DataFrame pour ML"""
    
    # Mapping des noms
    culture_mapping = {
        'maïs': 'maïs',
        'mais': 'maïs', 
        'corn': 'maïs',
        'tomate': 'tomate',
        'tomato': 'tomate'
    }
    
    sol_mapping = {
        'argileux': 'argileux',
        'clay': 'argileux',
        'limoneux': 'limoneux',
        'loam': 'limoneux',
        'sableux': 'sableux',
        'sandy': 'sableux',
        'sand': 'sableux'
    }
    
    # Stades phénologiques - mapping vers format modèle
    stade_mapping = {
        'floraison': 'floraison',
        'flowering': 'floraison',
        'nouaison': 'nouaison',
        'fruit_set': 'nouaison',
        'croissance': 'croissance',
        'growth': 'croissance',
        'maturation': 'maturation',
        'maturity': 'maturation',
        'récolte': 'récolte',
        'harvest': 'récolte'
    }
    
    # Construction DataFrame
    data = {
        'day_of_year': request.jour_annee,
        'crop_type': culture_mapping.get(request.culture.lower(), request.culture),
        'days_since_planting': request.jours_plantation,
        'phenology_stage': stade_mapping.get(request.stade.lower(), request.stade),
        'temperature_avg': request.temperature,
        'temperature_min': request.temperature - 5,  # Approximation
        'temperature_max': request.temperature + 8,  # Approximation
        'humidity_avg': request.humidite_air,
        'rainfall_7d': request.pluie_7j,
        'rainfall_daily': request.pluie_7j / 7,  # Approximation
        'wind_speed': request.vent,
        'pressure': request.pression,
        'cloudiness': min(100, request.humidite_air + 10),  # Approximation
        'et0_daily': max(0, (request.temperature - 5) * 0.15),  # Approximation ET0
        'soil_moisture': request.humidite_sol,
        'soil_type': sol_mapping.get(request.type_sol.lower(), request.type_sol)
    }
    
    return pd.DataFrame([data])

def get_interpretation(irrigation_mm: float, request: IrrigationPredictionRequest) -> str:
    """Génère interprétation human-readable"""
    
    if irrigation_mm == 0:
        return f"Aucune irrigation nécessaire. Le {request.culture} en stade {request.stade} dispose de suffisamment d'eau (sol à {request.humidite_sol}%, pluie récente {request.pluie_7j}mm)."
    
    elif irrigation_mm <= 3:
        return f"Irrigation légère recommandée : {irrigation_mm}mm. Le {request.culture} en {request.stade} présente un léger déficit hydrique."
    
    elif irrigation_mm <= 6:
        return f"Irrigation modérée nécessaire : {irrigation_mm}mm. Conditions de température ({request.temperature}°C) et humidité sol ({request.humidite_sol}%) nécessitent un apport d'eau."
    
    else:
        return f"Irrigation importante requise : {irrigation_mm}mm. Stress hydrique probable pour {request.culture} en {request.stade}. Conditions difficiles (T°{request.temperature}°C, sol {request.humidite_sol}%)."

# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/model/status", response_model=ModelStatusResponse)
async def get_model_status():
    """Status du modèle ML"""
    
    load_model_if_needed()
    
    return ModelStatusResponse(
        is_loaded=model is not None,
        is_trained=model.is_trained if model else False,
        model_version=model.model_version if model else "N/A",
        training_date=model.training_date.isoformat() if (model and model.training_date) else None,
        model_path="models/saved/irrigation_model_ensemble.joblib"
    )

@router.post("/train", response_model=Dict[str, Any])
async def train_model(request: ModelTrainingRequest):
    """Entraînement du modèle ML"""
    
    try:
        logger.info(f"🤖 Début entraînement avec {request.n_samples} échantillons")
        
        # Entraînement
        global model
        model = train_and_evaluate_model(n_samples=request.n_samples)
        
        return {
            "success": True,
            "message": f"Modèle entraîné avec {request.n_samples} échantillons",
            "model_version": model.model_version,
            "training_date": model.training_date.isoformat(),
            "model_saved": True
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur entraînement : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur entraînement modèle : {str(e)}"
        )

@router.post("/predict/irrigation", response_model=IrrigationPredictionResponse)
async def predict_irrigation(request: IrrigationPredictionRequest):
    """
    Prédiction besoin irrigation - ENDPOINT PRINCIPAL
    Compatible avec format API Gateway
    """
    
    try:
        # Charger modèle si besoin
        load_model_if_needed()
        
        if model is None or not model.is_trained:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Modèle ML non disponible. Entraîner d'abord avec /train"
            )
        
        # Conversion format
        df = convert_api_format_to_dataframe(request)
        
        # Préparation features
        X = model.prepare_features(df, fit_encoders=False)
        
        # Prédiction
        prediction = model.predict(X)
        irrigation_mm = float(prediction[0])
        
        # Confiance (basée sur features quality)
        confidence = min(1.0, max(0.5, 1.0 - abs(request.humidite_sol - 50) / 100))
        
        # Interprétation
        interpretation = get_interpretation(irrigation_mm, request)
        
        logger.info(f"🌾 Prédiction : {irrigation_mm}mm pour {request.culture} {request.stade}")
        
        return IrrigationPredictionResponse(
            success=True,
            irrigation_mm=irrigation_mm,
            confidence=confidence,
            model_version=model.model_version,
            prediction_date=datetime.now().isoformat(),
            input_data=request.dict(),
            interpretation=interpretation
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur prédiction : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur prédiction : {str(e)}"
        )

@router.post("/predict/batch", response_model=List[IrrigationPredictionResponse])
async def predict_batch_irrigation(requests: List[IrrigationPredictionRequest]):
    """Prédictions par lot"""
    
    if len(requests) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 100 prédictions par lot"
        )
    
    results = []
    for req in requests:
        try:
            result = await predict_irrigation(req)
            results.append(result)
        except Exception as e:
            # Ajouter erreur mais continuer
            error_result = IrrigationPredictionResponse(
                success=False,
                irrigation_mm=0.0,
                confidence=0.0,
                model_version="N/A",
                prediction_date=datetime.now().isoformat(),
                input_data=req.dict(),
                interpretation=f"Erreur : {str(e)}"
            )
            results.append(error_result)
    
    return results

# ============================================================================
# ENDPOINTS DE TEST/DEBUG
# ============================================================================

@router.get("/test/sample-prediction")
async def test_sample_prediction():
    """Test avec données échantillon"""
    
    sample_request = IrrigationPredictionRequest(
        culture="maïs",
        stade="floraison",
        jours_plantation=75,
        temperature=28.5,
        humidite_air=55.0,
        pluie_7j=8.0,
        humidite_sol=32.0,
        type_sol="limoneux"
    )
    
    return await predict_irrigation(sample_request)

# Initialisation au démarrage du module
load_model_if_needed()