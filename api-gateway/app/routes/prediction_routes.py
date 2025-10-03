# Prediction Routes
# AgriBlue WaterFlue API Gateway
# Main endpoint for irrigation predictions

from fastapi import APIRouter, HTTPException, status, Depends
from typing import List
import logging
import httpx
from datetime import datetime, timedelta
from uuid import uuid4

from app.config import settings
from app.models.prediction_models import (
    PredictionRequest,
    IrrigationPredictionResponse,
    DailyIrrigationPrediction,
    ErrorResponse,
    AIPredictionInput,
    AITestRequest
)
from app.services.data_service import DataService, get_data_service
from pydantic import BaseModel, Field
from app.services.data_service import data_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/predictions/test-ai",
    summary="Test AI prediction with sample data",
    description="Route de test pour envoyer les données formatées vers l'IA"
)
async def test_ai_prediction(request: AITestRequest):
    """
    Route de test pour l'IA avec les données exactes spécifiées :
    
    DONNÉES D'ENTRÉE :
    • Culture        : maïs
    • Stade          : floraison  
    • Jours plantation: 85
    • Température    : 30.0°C
    • Humidité air   : 45.0%
    • Pluie 7j       : 0.0 mm
    • Humidité sol   : 30.0%
    • Type sol       : limoneux
    """
    try:
        logger.info("🧪 Test de transmission des données vers l'IA")
        
        # Données d'exemple exactes comme spécifiées
        if request.use_sample_data:
            ai_data = AIPredictionInput(
                culture="maïs",
                stade="floraison",
                jours_plantation=85,
                temperature=30.0,
                humidite_air=45.0,
                pluie_7j=0.0,
                humidite_sol=30.0,
                type_sol="limoneux"
            )
        else:
            ai_data = request.custom_data
            
        if not ai_data:
            raise HTTPException(status_code=400, detail="Données IA manquantes")
        
        # Appel vers le service Predictive AI
        predictive_ai_url = settings.predictive_ai_url
        
        logger.info(f"📤 Envoi des données vers l'IA : {predictive_ai_url}")
        logger.info(f"📊 Données envoyées : {ai_data.dict()}")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Test de connexion au service IA
                health_response = await client.get(f"{predictive_ai_url}/health")
                logger.info(f"🔍 IA Health Status: {health_response.status_code}")
                
                # Envoi des données réelles
                prediction_response = await client.post(
                    f"{predictive_ai_url}/api/v1/predict/irrigation",
                    json=ai_data.dict(),
                    headers={"Content-Type": "application/json"}
                )
                
                logger.info(f"📨 Réponse IA Status: {prediction_response.status_code}")
                
                if prediction_response.status_code == 200:
                    ai_result = prediction_response.json()
                    return {
                        "success": True,
                        "ai_service_status": "accessible",
                        "data_sent": ai_data.dict(),
                        "ai_response": ai_result,
                        "message": "✅ Données envoyées avec succès à l'IA"
                    }
                else:
                    return {
                        "success": False,
                        "ai_service_status": "error",
                        "data_sent": ai_data.dict(),
                        "error": f"IA returned {prediction_response.status_code}",
                        "details": prediction_response.text[:500],
                        "message": "❌ Erreur lors de l'envoi à l'IA"
                    }
                    
            except httpx.RequestError as e:
                logger.error(f"❌ Erreur de connexion à l'IA: {e}")
                return {
                    "success": False,
                    "ai_service_status": "unreachable",
                    "data_sent": ai_data.dict(),
                    "error": str(e),
                    "message": "🔌 Service IA non accessible"
                }
        
    except Exception as e:
        logger.error(f"❌ Erreur test IA: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur test IA: {str(e)}")


@router.post(
    "/predictions/irrigation",
    response_model=IrrigationPredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get irrigation predictions",
    description="Get AI-powered irrigation predictions for a specific location based on weather, soil, and moisture data"
)
async def predict_irrigation(request: PredictionRequest) -> IrrigationPredictionResponse:
    """
    Main endpoint for irrigation predictions.
    
    Flow:
    1. Get aggregated agricultural data (cached or fresh)
    2. Call Predictive AI microservice with features
    3. Process predictions and add recommendations
    4. Return complete prediction response
    
    Args:
        request: Location and prediction parameters
    
    Returns:
        IrrigationPredictionResponse: Complete prediction with daily breakdown
    """
    try:
        logger.info(f"🌱 Prediction request for ({request.latitude}, {request.longitude})")
        
        # Step 1: Get aggregated data (hybrid: cache or fresh)
        aggregated_data, is_fresh = await data_service.get_aggregated_data(
            latitude=request.latitude,
            longitude=request.longitude,
            city=request.city,
            force_fresh=request.use_fresh_data
        )
        
        logger.info(f"📊 Data retrieved: {'fresh' if is_fresh else 'cached'}")
        
        # Step 2: Prepare features for ML model
        # TODO: When Predictive AI is ready, send features to it
        # For now, we'll create mock predictions based on current data
        
        # Step 3: Call Predictive AI (TODO: implement when service is ready)
        daily_predictions = await _call_predictive_ai(
            aggregated_data=aggregated_data,
            forecast_days=request.forecast_days
        )
        
        # Step 4: Generate alerts and recommendations
        alerts = _generate_alerts(aggregated_data, daily_predictions)
        recommendations = _generate_recommendations(aggregated_data, daily_predictions)
        
        # Step 5: Calculate summary statistics
        total_irrigation_mm = sum(p.irrigation_needed_mm for p in daily_predictions)
        irrigation_days = sum(1 for p in daily_predictions if p.should_irrigate)
        avg_daily_need = total_irrigation_mm / len(daily_predictions) if daily_predictions else 0
        
        # Build response
        response = IrrigationPredictionResponse(
            prediction_id=uuid4(),
            location_id=aggregated_data.location_id,
            latitude=request.latitude,
            longitude=request.longitude,
            city=request.city,
            current_data=aggregated_data,
            daily_predictions=daily_predictions,
            total_irrigation_needed_mm=round(total_irrigation_mm, 2),
            total_irrigation_days=irrigation_days,
            average_daily_need_mm=round(avg_daily_need, 2),
            alerts=alerts,
            recommendations=recommendations,
            prediction_timestamp=datetime.utcnow(),
            model_version="1.0.0-mock",  # TODO: get from Predictive AI
            data_sources_used=["OpenWeather", "SoilGrids", "Sentinel-1", "VigiEau"]
        )
        
        logger.info(f"✅ Prediction complete: {irrigation_days} irrigation days, {total_irrigation_mm:.1f}mm total")
        return response
        
    except Exception as e:
        logger.error(f"❌ Prediction error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}"
        )


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def _call_predictive_ai(aggregated_data, forecast_days: int) -> List[DailyIrrigationPrediction]:
    """
    Call Predictive AI microservice for ML predictions.
    
    TODO: Replace with actual API call when Predictive AI service is ready.
    For now, returns mock predictions based on current data.
    """
    # Mock predictions based on current conditions
    predictions = []
    
    # Base calculations
    base_et0 = aggregated_data.weather.et0_daily
    current_moisture = aggregated_data.soil_moisture.surface_moisture
    
    for day_idx in range(forecast_days):
        date = datetime.utcnow() + timedelta(days=day_idx)
        
        # Simple heuristic (will be replaced by ML model)
        # ET0 varies slightly, moisture depletes over time
        predicted_et0 = base_et0 * (0.9 + day_idx * 0.02)  # Slight variation
        moisture_depletion = day_idx * 0.05  # 5% per day
        expected_moisture = max(0.1, current_moisture - moisture_depletion)
        
        # Water deficit calculation
        optimal_moisture = 0.35  # 35% is optimal for most crops
        water_deficit = max(0, (optimal_moisture - expected_moisture) * 100)  # mm
        
        # Irrigation needed
        irrigation_needed = max(0, water_deficit + predicted_et0 * 0.8)
        
        # Decision
        should_irrigate = irrigation_needed > 5.0  # Threshold: 5mm
        
        # Timing recommendation
        if should_irrigate:
            if aggregated_data.weather.temperature > 25:
                timing = "evening"
                reason = "High temperature - irrigate in evening to reduce evaporation"
            else:
                timing = "morning"
                reason = "Moderate temperature - morning irrigation recommended"
        else:
            timing = "not_needed"
            reason = "Soil moisture is adequate, no irrigation required"
        
        prediction = DailyIrrigationPrediction(
            date=date.strftime("%Y-%m-%d"),
            day_index=day_idx,
            irrigation_needed_mm=round(irrigation_needed, 2),
            water_deficit_mm=round(water_deficit, 2),
            confidence=0.75,  # Mock confidence
            predicted_temperature=aggregated_data.weather.temperature + day_idx * 0.5,
            predicted_humidity=aggregated_data.weather.humidity - day_idx * 2,
            predicted_rainfall_mm=0.0,  # TODO: extract from forecast
            predicted_et0=round(predicted_et0, 2),
            should_irrigate=should_irrigate,
            irrigation_timing=timing,
            reason=reason
        )
        
        predictions.append(prediction)
    
    return predictions


def _generate_alerts(aggregated_data, predictions: List[DailyIrrigationPrediction]) -> List[str]:
    """Generate important alerts based on data and predictions"""
    alerts = []
    
    # Water restrictions
    if not aggregated_data.regulations.irrigation_allowed:
        alerts.append(
            f"⚠️ RESTRICTION: {aggregated_data.regulations.summary}"
        )
    
    # Low soil moisture
    if aggregated_data.soil_moisture.moisture_status == "dry":
        alerts.append(
            "🌵 Low soil moisture detected - irrigation strongly recommended"
        )
    
    # High irrigation need
    total_need = sum(p.irrigation_needed_mm for p in predictions)
    if total_need > 50:
        alerts.append(
            f"💧 High water requirement: {total_need:.1f}mm over next {len(predictions)} days"
        )
    
    # Weather-based alerts
    if aggregated_data.weather.temperature > 30:
        alerts.append(
            "🌡️ High temperature alert - increased evapotranspiration expected"
        )
    
    return alerts


def _generate_recommendations(aggregated_data, predictions: List[DailyIrrigationPrediction]) -> List[str]:
    """Generate actionable recommendations"""
    recommendations = []
    
    # Soil-based recommendations
    if aggregated_data.soil.drainage_class == "poor":
        recommendations.append(
            "Consider improving drainage to prevent waterlogging"
        )
    
    if aggregated_data.soil.water_retention_capacity == "low":
        recommendations.append(
            "Add organic matter to improve water retention"
        )
    
    # Irrigation timing
    irrigation_days = [p for p in predictions if p.should_irrigate]
    if irrigation_days:
        evening_count = sum(1 for p in irrigation_days if p.irrigation_timing == "evening")
        if evening_count > len(irrigation_days) / 2:
            recommendations.append(
                "Irrigate primarily in the evening to minimize evaporation losses"
            )
    
    # Water conservation
    if aggregated_data.regulations.restriction_level != "none":
        recommendations.append(
            "Use water-efficient irrigation methods (drip, mulching) due to restrictions"
        )
    
    # Soil moisture monitoring
    recommendations.append(
        "Monitor soil moisture regularly to optimize irrigation timing"
    )
    
    return recommendations


@router.get(
    "/predictions/history",
    status_code=status.HTTP_200_OK,
    summary="Get prediction history",
    description="Get historical predictions for a location"
)
async def get_prediction_history(
    latitude: float,
    longitude: float,
    limit: int = 10
):
    """
    Retrieve historical predictions for a location.
    TODO: Implement when prediction storage is added to database.
    """
    return {
        "message": "Prediction history endpoint - to be implemented",
        "latitude": latitude,
        "longitude": longitude,
        "limit": limit
    }

# ========================================================================
# ROUTE DE TEST - Pipeline BDD → IA
# ========================================================================

class TestIARequest(BaseModel):
    """Requête pour tester le pipeline vers l'IA avec parcelle depuis BDD"""
    parcel_id: str = Field(..., description="ID de la parcelle (UUID)")
    city: str = Field(None, description="Ville pour optimiser la collecte (optionnel si parcelle trouvée)")

class TestIARequestLegacy(BaseModel):
    """Ancienne requête pour tests manuels (legacy)"""
    latitude: float = Field(46.5802, description="Latitude (défaut: Poitiers)")
    longitude: float = Field(0.3404, description="Longitude (défaut: Poitiers)")
    culture: str = Field("maïs", description="Type de culture: maïs ou tomate")
    jours_plantation: int = Field(85, description="Jours depuis plantation")
    city: str = Field(None, description="Ville pour optimiser la collecte")

@router.post(
    "/test-ia-pipeline",
    summary="Test Pipeline BDD → IA avec Parcelle",
    description="Récupère la parcelle depuis BDD, collecte les données, formate pour l'IA, et teste l'envoi"
)
async def test_ia_pipeline(
    request: TestIARequest,
    data_service: DataService = Depends(get_data_service)
):
    """
    Route de test pour vérifier le pipeline complet avec parcelle de la BDD:
    1. Récupération des infos parcelle/culture depuis BDD
    2. Collecte des données météo/sol depuis APIs
    3. Formatage selon le format IA
    4. Tentative d'envoi vers l'IA Predictive
    """
    logger.info(f"🧪 TEST Pipeline IA - Parcelle: {request.parcel_id}")
    
    try:
        # ÉTAPE 1: Récupération des informations parcelle/culture depuis BDD
        logger.info("🏡 Récupération des infos parcelle depuis BDD...")
        parcel_crop_info = await data_service.get_parcel_crop_info(request.parcel_id)
        
        if not parcel_crop_info:
            return {
                "status": "error",
                "message": f"Parcelle {request.parcel_id} non trouvée ou aucune culture active",
                "error": "parcel_not_found"
            }
        
        parcel = parcel_crop_info["parcel"]
        crop = parcel_crop_info["crop"]
        
        logger.info(f"✅ Parcelle trouvée: {parcel['name']} - Culture: {crop['name_fr']} ({crop['current_stage']})")
        
        # ÉTAPE 2: Collecte des données depuis BDD/APIs
        logger.info("📊 Collecte des données météo/sol depuis APIs...")
        aggregated_data, is_fresh = await data_service.get_aggregated_data(
            latitude=parcel["latitude"],
            longitude=parcel["longitude"],
            city=request.city or "poitiers",  # Utiliser city fournie ou défaut
            force_fresh=False
        )
        
        logger.info(f"✅ Données collectées: {'fresh' if is_fresh else 'cached'}")
        
        # ÉTAPE 3: Formatage selon le format IA spécifié
        logger.info("🔧 Formatage des données pour l'IA...")
        
        # Utiliser les données réelles de la parcelle
        culture_name = crop["name_fr"].lower()
        current_stage = crop["current_stage"] or "floraison"
        days_since_planting = crop["days_since_planting"] or 85
        
        # Format des données selon spécification IA
        ia_data = AIPredictionInput(
            culture=culture_name,
            stade=current_stage,
            jours_plantation=days_since_planting,
            temperature=aggregated_data.weather.temperature,
            humidite_air=aggregated_data.weather.humidity,
            pluie_7j=0.0,  # TODO: calculer depuis historique 7 jours
            humidite_sol=aggregated_data.soil_moisture.surface_moisture,
            type_sol=aggregated_data.soil.texture_class.lower()
        )
        
        logger.info(f"📋 Données formatées pour IA: {ia_data.dict()}")
        
        # ÉTAPE 3: Tentative d'envoi vers l'IA
        logger.info("🤖 Tentative d'envoi vers l'IA Predictive...")
        
        try:
            # Import des config pour l'URL IA
            from ..config import settings
            ia_url = f"{settings.predictive_ai_url}/api/v1/predict/irrigation"
            
            # Test d'envoi (même si l'IA n'est pas prête)
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    ia_url,
                    json=ia_data.dict(),
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code == 200:
                    ia_response = response.json()
                    logger.info("✅ IA répond avec succès!")
                    return {
                        "status": "success",
                        "message": "Pipeline complet réussi - IA répond",
                        "data_collected": {
                            "source": "fresh" if is_fresh else "cached",
                            "location": f"{request.latitude}, {request.longitude}",
                            "city": request.city
                        },
                        "data_formatted_for_ia": ia_data.dict(),
                        "ia_response": ia_response
                    }
                else:
                    logger.warning(f"⚠️ IA répond avec erreur: {response.status_code}")
                    
        except httpx.TimeoutException:
            logger.info("⏱️ Timeout IA (normal si pas encore implémentée)")
        except httpx.ConnectError:
            logger.info("🔌 IA non accessible (normal si pas encore démarrée)")
        except Exception as e:
            logger.info(f"❓ Erreur IA: {str(e)}")
        
        # ÉTAPE 4: Réponse de test avec les données formatées
        return {
            "status": "success",
            "message": "Pipeline parcelle→collecte→formatage réussi - IA pas encore prête",
            "parcel_info": {
                "id": parcel["id"],
                "name": parcel["name"],
                "location": f"{parcel['latitude']}, {parcel['longitude']}",
                "surface_area": parcel["surface_area"],
                "irrigation_system": parcel["irrigation_system"],
                "owner": f"{parcel_crop_info['owner']['first_name']} {parcel_crop_info['owner']['last_name']}"
            },
            "crop_info": {
                "name": crop["name_fr"],
                "code": crop["code"],
                "stage": crop["current_stage"],
                "days_since_planting": crop["days_since_planting"],
                "planting_date": crop["planting_date"],
                "current_kc": crop["current_kc"],
                "variety": crop["variety"]
            },
            "data_collected": {
                "source": "fresh" if is_fresh else "cached",
                "location": f"{parcel['latitude']}, {parcel['longitude']}",
                "city": request.city,
                "weather": {
                    "temperature": aggregated_data.weather.temperature,
                    "humidity": aggregated_data.weather.humidity,
                    "pressure": aggregated_data.weather.pressure
                },
                "soil": {
                    "texture": aggregated_data.soil.texture_class,
                    "ph": aggregated_data.soil.ph_water,
                    "clay_percent": aggregated_data.soil.clay_percentage
                },
                "soil_moisture": {
                    "surface": aggregated_data.soil_moisture.surface_moisture,
                    "status": aggregated_data.soil_moisture.moisture_status
                }
            },
            "data_formatted_for_ia": ia_data.dict(),
            "ia_status": "not_available",
            "next_steps": "Données prêtes pour l'IA - attendre implémentation collègue"
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur pipeline test: {e}")
        return {
            "status": "error",
            "message": f"Erreur pipeline: {str(e)}",
            "error": str(e)
        }


@router.get(
    "/parcels",
    summary="Liste des Parcelles Actives",
    description="Récupère la liste des parcelles actives avec leurs cultures actuelles"
)
async def list_parcels(
    data_service: DataService = Depends(get_data_service)
):
    """
    Route pour lister toutes les parcelles actives avec leurs cultures.
    Utile pour connaître les parcel_id disponibles pour les tests.
    """
    logger.info("📋 Liste des parcelles actives...")
    
    try:
        parcels = await data_service.list_active_parcels()
        
        return {
            "status": "success",
            "count": len(parcels),
            "parcels": parcels,
            "message": f"Found {len(parcels)} active parcels",
            "usage": "Use parcel_id from these results in /test-ia-pipeline endpoint"
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur liste parcelles: {e}")
        return {
            "status": "error",
            "message": f"Erreur récupération parcelles: {str(e)}",
            "error": str(e)
        }


# Legacy route for manual testing (kept for compatibility)
@router.post(
    "/test-ia-pipeline-legacy",
    summary="Test Pipeline IA (Mode Manuel - Legacy)",
    description="Version ancienne avec paramètres manuels (pour rétrocompatibilité)"
)
async def test_ia_pipeline_legacy(
    request: TestIARequestLegacy,
    data_service: DataService = Depends(get_data_service)
):
    """
    Version legacy du test pipeline avec paramètres manuels.
    Gardée pour compatibilité avec les anciens tests.
    """
    logger.info(f"🧪 TEST Pipeline IA Legacy - Culture: {request.culture}, Jours: {request.jours_plantation}")
    
    try:
        # Utiliser l'ancienne logique
        aggregated_data, is_fresh = await data_service.get_aggregated_data(
            latitude=request.latitude,
            longitude=request.longitude,
            city=request.city or "poitiers",
            force_fresh=False
        )
        
        # Déterminer le stade de croissance selon les jours (ancienne logique)
        def get_crop_stage(culture: str, jours: int) -> str:
            if culture.lower() == "maïs":
                if jours <= 25: return "émergence"
                elif jours <= 65: return "croissance végétative"
                elif jours <= 115: return "floraison"
                else: return "maturation"
            elif culture.lower() in ["tomate", "tomates"]:
                if jours <= 30: return "transplantation"
                elif jours <= 65: return "croissance végétative"
                elif jours <= 105: return "floraison"
                else: return "maturation"
            return "floraison"  # défaut
        
        stade = get_crop_stage(request.culture, request.jours_plantation)
        
        ia_data = AIPredictionInput(
            culture=request.culture,
            stade=stade,
            jours_plantation=request.jours_plantation,
            temperature=aggregated_data.weather.temperature,
            humidite_air=aggregated_data.weather.humidity,
            pluie_7j=0.0,
            humidite_sol=aggregated_data.soil_moisture.surface_moisture,
            type_sol=aggregated_data.soil.texture_class.lower()
        )
        
        return {
            "status": "success",
            "message": "Pipeline legacy - données formatées manuellement",
            "data_formatted_for_ia": ia_data.dict(),
            "note": "Utiliser /test-ia-pipeline avec parcel_id pour le mode BDD"
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur pipeline legacy: {e}")
        return {
            "status": "error",
            "message": f"Erreur pipeline legacy: {str(e)}",
            "error": str(e)
        }


@router.post(
    "/predictions/real-data",
    summary="Prédiction avec données réelles collectées",
    description="Récupère les dernières données collectées et fait une prédiction IA"
)
async def predict_with_real_data():
    """
    Workflow complet :
    1. Récupère les dernières données collectées
    2. Les transforme pour l'IA 
    3. Fait la prédiction
    4. Retourne le résultat
    """
    try:
        logger.info("🚀 Démarrage du workflow prédiction avec données réelles")
        
        # 1. Récupération des données réelles via HTTP
        logger.info("📡 Récupération des dernières données collectées...")
        
        async with httpx.AsyncClient() as client:
            # Appel interne à notre propre endpoint de données
            data_response = await client.get(f"http://localhost:8000{settings.api_prefix}/data/latest?location=Poitiers")
            
            if data_response.status_code != 200:
                logger.error("❌ Erreur HTTP lors de la récupération des données")
                return {
                    "status": "error", 
                    "message": "Erreur HTTP lors de la récupération des données",
                    "error": f"Status code: {data_response.status_code}"
                }
            
            real_data = data_response.json()
            
            if not real_data or real_data.get("status") != "success":
                logger.error("❌ Impossible de récupérer les données réelles")
                return {
                    "status": "error",
                    "message": "Impossible de récupérer les données réelles", 
                    "error": "Données non disponibles"
                }
            
            data = real_data["data"]
        logger.info(f"✅ Données récupérées : Temp={data['weather']['temperature']}°C, Sol={data['soil']['moisture_surface']*100:.0f}%")
        
        # 2. Transformation des données pour l'IA
        ia_data = AIPredictionInput(
            culture="maïs",  # Par défaut, peut être paramétré
            stade="floraison",  # Par défaut
            jours_plantation=75,  # Par défaut 
            temperature=data["weather"]["temperature"],
            humidite_air=data["weather"]["air_humidity"],
            pluie_7j=0.0,  # À améliorer avec historique 7 jours
            humidite_sol=data["soil"]["moisture_surface"] * 100,  # Conversion en %
            type_sol="limoneux",  # Par défaut
            jour_annee=276,  # Octobre
            vent=data["weather"]["wind_speed"],
            pression=data["weather"]["pressure"]
        )
        
        logger.info("🔄 Transformation des données pour l'IA terminée")
        
        # 3. Appel vers l'IA prédictive
        predictive_ai_url = settings.predictive_ai_url
        logger.info(f"🤖 Envoi vers l'IA prédictive : {predictive_ai_url}")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Test de santé
            health_response = await client.get(f"{predictive_ai_url}/health")
            if health_response.status_code != 200:
                raise Exception(f"Service IA indisponible (status: {health_response.status_code})")
            
            # Prédiction
            prediction_response = await client.post(
                f"{predictive_ai_url}/api/v1/predict/irrigation",
                json=ia_data.dict(),
                headers={"Content-Type": "application/json"}
            )
            
            prediction_response.raise_for_status()
            ai_result = prediction_response.json()
            
            logger.info(f"✅ Prédiction IA reçue : {ai_result.get('irrigation_mm', 'N/A')}mm")
            
            # 4. Formatage de la réponse finale
            return {
                "status": "success",
                "workflow": "données_réelles_vers_prédiction",
                "message": "Prédiction réalisée avec les données collectées en temps réel",
                "real_data_used": {
                    "temperature": data["weather"]["temperature"],
                    "humidite_air": data["weather"]["air_humidity"], 
                    "humidite_sol": data["soil"]["moisture_surface"] * 100,
                    "vent": data["weather"]["wind_speed"],
                    "pression": data["weather"]["pressure"],
                    "timestamp": data["weather"]["timestamp"]
                },
                "ai_prediction": ai_result,
                "recommendation": _generate_recommendation(ai_result)
            }
            
    except Exception as e:
        logger.error(f"❌ Erreur workflow prédiction réelle: {e}")
        return {
            "status": "error", 
            "message": f"Erreur dans le workflow de prédiction: {str(e)}",
            "error": str(e)
        }


@router.post(
    "/predictions/real-data-tomato",
    summary="Prédictions IA avec données réelles - Tomate",
    description="Prédictions d'irrigation pour la tomate basées sur les données environnementales réelles collectées"
)
async def predict_with_real_data_tomato():
    """
    Endpoint pour prédictions d'irrigation TOMATE avec données réelles.
    
    Flow:
    1. Récupère les données environnementales réelles via HTTP
    2. Adapte les paramètres pour la culture de tomate
    3. Envoie les données au service IA prédictif
    4. Retourne les prédictions et recommandations pour tomate
    
    Returns:
        dict: Prédictions d'irrigation spécifiques à la tomate
    """
    try:
        logger.info("🍅 Démarrage workflow prédiction réelle - TOMATE")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            # 1. Récupération des données réelles via API Gateway
            logger.info("📡 Récupération données environnementales...")
            data_response = await client.get(f"http://localhost:8000{settings.api_prefix}/data/latest?location=Poitiers")
            
            if data_response.status_code != 200:
                return {
                    "status": "error",
                    "message": "❌ Impossible de récupérer les données environnementales",
                    "error": f"Data collector returned {data_response.status_code}"
                }
            
            real_data = data_response.json()
            logger.info(f"✅ Données réelles reçues: {real_data}")
            
            # 2. Vérification structure données
            if not real_data or real_data.get("status") != "success":
                return {
                    "status": "error",
                    "message": "❌ Données environnementales non disponibles",
                    "error": "Données réelles non accessibles"
                }
            
            data = real_data["data"]
            logger.info(f"🍅 Données tomate: Temp={data['weather']['temperature']}°C, Sol={data['soil']['moisture_surface']*100:.0f}%")
            
            # 3. Transformation des données pour la TOMATE (paramètres adaptés)
            ai_data = AIPredictionInput(
                culture="tomate",  # 🍅 Culture spécifiée pour tomate
                stade="floraison",  # Stade critique pour tomate
                jours_plantation=60,  # Cycle plus court que maïs
                temperature=data["weather"]["temperature"],
                humidite_air=data["weather"]["air_humidity"], 
                pluie_7j=0.0,  # À améliorer avec historique
                humidite_sol=data["soil"]["moisture_surface"] * 100,  # Conversion en %
                type_sol="limoneux",  # Par défaut
                jour_annee=276,  # Octobre
                vent=data["weather"]["wind_speed"],
                pression=data["weather"]["pressure"]
            )
            
            logger.info(f"🍅 Données formatées pour tomate: {ai_data.dict()}")
            
            # 3. Vérification santé service IA
            predictive_ai_url = settings.predictive_ai_url
            health_response = await client.get(f"{predictive_ai_url}/health")
            if health_response.status_code != 200:
                return {
                    "status": "error",
                    "message": "🔌 Service IA non accessible",
                    "ai_service_status": "unreachable"
                }
            
            # 4. Envoi des données à l'IA
            logger.info("🤖 Envoi données au service IA prédictif...")
            prediction_response = await client.post(
                f"{predictive_ai_url}/api/v1/predict/irrigation",
                json=ai_data.dict(),
                headers={"Content-Type": "application/json"}
            )
            
            if prediction_response.status_code != 200:
                return {
                    "status": "error",
                    "message": "❌ Erreur lors de la prédiction IA",
                    "ai_response_code": prediction_response.status_code,
                    "details": prediction_response.text[:500]
                }
            
            ai_result = prediction_response.json()
            logger.info(f"🎯 Résultat IA tomate: {ai_result}")
            
            # 5. Construction de la réponse complète pour tomate
            return {
                "status": "success",
                "message": "✅ Prédiction tomate générée avec succès",
                "culture": "🍅 Tomate",
                "data_source": "real_environmental_data",
                "real_data_collected": real_data,
                "ai_prediction": ai_result,
                "recommendation": _generate_tomato_recommendation(ai_result),
                "workflow_info": {
                    "data_collection": "✅ Données Poitiers collectées",
                    "ai_processing": "✅ IA prédictive consultée", 
                    "culture_parameters": "🍅 Optimisé pour tomate",
                    "timestamp": datetime.now().isoformat()
                }
            }
            
    except Exception as e:
        logger.error(f"❌ Erreur workflow prédiction tomate: {e}")
        return {
            "status": "error", 
            "message": f"Erreur dans le workflow de prédiction tomate: {str(e)}",
            "error": str(e)
        }


def _generate_tomato_recommendation(ai_result):
    """Génère une recommandation spécifique à la tomate"""
    if not ai_result or not ai_result.get("success"):
        return "Impossible de générer une recommandation pour la tomate"
    
    irrigation_mm = ai_result.get("irrigation_mm", 0)
    
    if irrigation_mm == 0:
        return "🍅 ✅ Tomate: Pas d'irrigation nécessaire actuellement"
    elif irrigation_mm < 3:
        return f"🍅 💧 Tomate: Irrigation légère recommandée : {irrigation_mm}mm"
    elif irrigation_mm < 8:
        return f"🍅 🚿 Tomate: Irrigation modérée nécessaire : {irrigation_mm}mm"
    else:
        return f"🍅 🌊 Tomate: Irrigation importante requise : {irrigation_mm}mm - Les tomates ont besoin d'eau régulière"


def _generate_recommendation(ai_result):
    """Génère une recommandation basée sur le résultat IA"""
    if not ai_result or not ai_result.get("success"):
        return "Impossible de générer une recommandation"
    
    irrigation_mm = ai_result.get("irrigation_mm", 0)
    
    if irrigation_mm == 0:
        return "✅ Pas d'irrigation nécessaire actuellement"
    elif irrigation_mm < 5:
        return f"💧 Irrigation légère recommandée : {irrigation_mm}mm"
    elif irrigation_mm < 15:
        return f"🚿 Irrigation modérée nécessaire : {irrigation_mm}mm"
    else:
        return f"🌊 Irrigation importante requise : {irrigation_mm}mm"
