"""
Service pour communiquer avec l'API Gateway AgriBlue
Gère les appels aux services Predictive AI et Gen AI Assistant
"""

import requests
import streamlit as st
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def _get_service_url(localhost_url: str, docker_service_name: str, port: int) -> str:
    """Détermine l'URL à utiliser selon l'environnement (localhost vs Docker)"""
    import os
    
    # Si on est dans Docker, utiliser le nom du service
    if os.path.exists('/.dockerenv') or os.environ.get('DOCKER_CONTAINER'):
        return f"http://{docker_service_name}:{port}"
    else:
        return localhost_url

class AgriBlueAPIService:
    """Service principal pour l'API Gateway AgriBlue"""
    
    def __init__(self, base_url: str = None):
        if base_url is None:
            base_url = _get_service_url("http://localhost:8000", "api-gateway", 8000)
        self.base_url = base_url.rstrip('/')
        self.api_prefix = "/api/v1"
        self.session = requests.Session()
        self.session.timeout = 30
        
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Effectue une requête HTTP avec gestion d'erreurs"""
        url = f"{self.base_url}{self.api_prefix}{endpoint}"
        
        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            st.error("❌ Impossible de se connecter au service AgriBlue. Vérifiez que l'API Gateway est démarré.")
            return {"error": "connection_error", "message": "Service non disponible"}
        except requests.exceptions.Timeout:
            st.error("⏱️ Timeout lors de la requête. Le service prend trop de temps à répondre.")
            return {"error": "timeout", "message": "Timeout"}
        except requests.exceptions.HTTPError as e:
            error_msg = f"Erreur HTTP {e.response.status_code}"
            try:
                error_detail = e.response.json().get("detail", str(e))
                error_msg += f": {error_detail}"
            except:
                error_msg += f": {str(e)}"
            st.error(f"❌ {error_msg}")
            return {"error": "http_error", "message": error_msg}
        except Exception as e:
            st.error(f"❌ Erreur inattendue : {str(e)}")
            return {"error": "unexpected", "message": str(e)}
    
    def health_check(self) -> Dict[str, Any]:
        """Vérifie la santé de l'API Gateway"""
        return self._make_request("GET", "/health")
    
    def test_predictive_ai(self, custom_data: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Test de l'API Predictive AI via l'API Gateway
        
        Args:
            custom_data: Données personnalisées pour le test, sinon utilise les données échantillon
        
        Returns:
            Résultat du test avec prédiction ML
        """
        payload = {
            "use_sample_data": custom_data is None,
            "custom_data": custom_data
        }
        
        return self._make_request("POST", "/predict/predictions/test-ai", json=payload)
    
    def predict_irrigation(self, 
                          culture: str,
                          stade: str, 
                          jours_plantation: int,
                          temperature: float,
                          humidite_air: float,
                          pluie_7j: float,
                          humidite_sol: float,
                          type_sol: str,
                          **kwargs) -> Dict[str, Any]:
        """
        Prédiction d'irrigation via l'API Gateway
        
        Args:
            culture: Type de culture (maïs, tomate)
            stade: Stade phénologique
            jours_plantation: Jours depuis plantation
            temperature: Température moyenne (°C)
            humidite_air: Humidité de l'air (%)
            pluie_7j: Précipitations 7 derniers jours (mm)
            humidite_sol: Humidité du sol (%)
            type_sol: Type de sol (argileux, limoneux, sableux)
            **kwargs: Paramètres optionnels (jour_annee, vent, pression)
            
        Returns:
            Prédiction d'irrigation avec interprétation
        """
        payload = {
            "culture": culture,
            "stade": stade,
            "jours_plantation": jours_plantation,
            "temperature": temperature,
            "humidite_air": humidite_air,
            "pluie_7j": pluie_7j,
            "humidite_sol": humidite_sol,
            "type_sol": type_sol,
            **kwargs  # jour_annee, vent, pression
        }
        
        return self._make_request("POST", "/predict/predictions/test-ai", 
                                json={"use_sample_data": False, "custom_data": payload})
    
    # ========================================================================
    # NOUVEAUX ENDPOINTS POUR DONNÉES TEMPS RÉEL
    # ========================================================================
    
    def get_latest_environmental_data(self, location: str = "Poitiers") -> Dict[str, Any]:
        """Récupère les dernières données environnementales collectées"""
        return self._make_request("GET", "/data/latest", params={"location": location})
    
    def get_weather_history(self, location: str = "Poitiers", days: int = 7) -> Dict[str, Any]:
        """Récupère l'historique météorologique"""
        return self._make_request("GET", "/data/weather/history", 
                                params={"location": location, "days": days})
    
    def get_soil_moisture_trends(self, location: str = "Poitiers", days: int = 7) -> Dict[str, Any]:
        """Récupère les tendances d'humidité du sol"""
        return self._make_request("GET", "/data/soil/trends", 
                                params={"location": location, "days": days})
    
    def get_environmental_summary(self, location: str = "Poitiers") -> Dict[str, Any]:
        """Récupère un résumé des conditions environnementales avec score d'irrigation"""
        return self._make_request("GET", "/data/summary", params={"location": location})
    
    def predict_with_real_data(self) -> Dict[str, Any]:
        """
        Effectue une prédiction d'irrigation avec les données réelles collectées
        
        Utilise le workflow complet :
        1. Récupère les dernières données de la base
        2. Les transforme pour l'IA 
        3. Fait la prédiction
        4. Retourne le résultat avec données réelles + prédiction
        
        Returns:
            Dict contenant les données réelles utilisées et la prédiction IA
        """
        return self._make_request("POST", "/predict/predictions/real-data")
    
    def predict_with_real_data_tomato(self) -> Dict[str, Any]:
        """
        Effectue une prédiction d'irrigation TOMATE avec les données réelles collectées
        
        Utilise le workflow complet optimisé pour la culture de tomate :
        1. Récupère les dernières données environnementales
        2. Applique les paramètres spécifiques à la tomate (cycle court, Kc adapté)
        3. Fait la prédiction IA avec paramètres tomate
        4. Retourne le résultat avec recommandations spécifiques tomate
        
        Returns:
            Dict contenant les données réelles et prédiction spécifique tomate
        """
        return self._make_request("POST", "/predict/predictions/real-data-tomato")
    
    def get_latest_data(self, location: str = "Poitiers") -> Dict[str, Any]:
        """
        Récupère les dernières données environnementales complètes incluant les réglementations
        
        Args:
            location: Ville pour laquelle récupérer les données
            
        Returns:
            Dict contenant toutes les données environnementales (météo, sol, réglementations)
        """
        return self._make_request("GET", "/data/latest", params={"location": location})


class PredictiveAIService:
    """Service direct pour l'API Predictive AI (bypass API Gateway si nécessaire)"""
    
    def __init__(self, base_url: str = None):
        if base_url is None:
            base_url = _get_service_url("http://localhost:8002", "predictive-ai", 8000)
        self.base_url = base_url.rstrip('/')
        self.api_prefix = "/api/v1"
        self.session = requests.Session()
        self.session.timeout = 30
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Effectue une requête HTTP avec gestion d'erreurs"""
        url = f"{self.base_url}{self.api_prefix}{endpoint}"
        
        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            st.error(f"❌ Erreur Predictive AI : {str(e)}")
            return {"error": str(e)}
    
    def get_model_status(self) -> Dict[str, Any]:
        """Statut du modèle ML"""
        return self._make_request("GET", "/model/status")
    
    def train_model(self, n_samples: int = 5000) -> Dict[str, Any]:
        """Entraîner le modèle ML"""
        return self._make_request("POST", "/train", 
                                json={"n_samples": n_samples, "retrain": True})
    
    def predict_irrigation_direct(self, **prediction_data) -> Dict[str, Any]:
        """Prédiction directe (bypass API Gateway)"""
        return self._make_request("POST", "/predict/irrigation", json=prediction_data)


class GenAIService:
    """Service pour le Gen AI Assistant (RAG + Mistral)"""
    
    def __init__(self, base_url: str = None):
        if base_url is None:
            base_url = _get_service_url("http://localhost:8003", "gen-ai-assistant", 8000)
        self.base_url = base_url.rstrip('/')
        self.api_prefix = "/api/v1"
        self.session = requests.Session()
        self.session.timeout = 60  # Plus long pour l'IA générative
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Effectue une requête HTTP avec gestion d'erreurs"""
        url = f"{self.base_url}{self.api_prefix}{endpoint}"
        
        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            st.error(f"❌ Erreur Gen AI : {str(e)}")
            return {"error": str(e)}
    
    def health_check(self) -> Dict[str, Any]:
        """Santé du service Gen AI"""
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=10)
            return response.json()
        except:
            return {"status": "unhealthy"}
    
    def get_system_status(self) -> Dict[str, Any]:
        """Statut du système RAG + Chatbot"""
        return self._make_request("GET", "/system/status")
    
    def search_knowledge_base(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """Recherche dans la base de connaissances RAG"""
        return self._make_request("POST", "/rag/search", 
                                json={"query": query, "top_k": top_k})
    
    def chat(self, message: str, conversation_id: Optional[str] = None, 
             context: Optional[Dict] = None, max_tokens: int = 1000) -> Dict[str, Any]:
        """Chat avec l'assistant IA"""
        payload = {
            "message": message,
            "conversation_id": conversation_id,
            "context": context,
            "max_tokens": max_tokens
        }
        return self._make_request("POST", "/chat", json=payload)
    
    def get_irrigation_advice(self, message: str, 
                            conversation_id: Optional[str] = None) -> Dict[str, Any]:
        """Conseil d'irrigation spécialisé"""
        payload = {
            "message": message,
            "conversation_id": conversation_id
        }
        return self._make_request("POST", "/chat/irrigation-advice", json=payload)


# Instances globales des services (Singleton pattern)
@st.cache_resource
def get_api_service() -> AgriBlueAPIService:
    """Service API Gateway (cached)"""
    return AgriBlueAPIService()

@st.cache_resource  
def get_predictive_service() -> PredictiveAIService:
    """Service Predictive AI (cached)"""
    return PredictiveAIService()

@st.cache_resource
def get_genai_service() -> GenAIService:
    """Service Gen AI Assistant (cached)"""
    return GenAIService()


# Fonctions utilitaires pour le frontend
def check_services_status() -> Dict[str, bool]:
    """Vérifie le statut de tous les services"""
    api_service = get_api_service()
    predictive_service = get_predictive_service()
    genai_service = get_genai_service()
    
    status = {}
    
    # API Gateway
    health = api_service.health_check()
    status["api_gateway"] = "error" not in health
    
    # Predictive AI
    model_status = predictive_service.get_model_status()
    status["predictive_ai"] = model_status.get("is_loaded", False)
    
    # Gen AI Assistant
    genai_health = genai_service.health_check()
    status["gen_ai"] = genai_health.get("status") == "healthy"
    
    return status


def display_service_status():
    """Affiche le statut des services dans la sidebar"""
    with st.sidebar:
        st.markdown("### 🔧 Statut des Services")
        
        status = check_services_status()
        
        services = [
            ("API Gateway", "api_gateway", "🌐"),
            ("Predictive AI", "predictive_ai", "🤖"), 
            ("Gen AI Assistant", "gen_ai", "💬")
        ]
        
        for name, key, icon in services:
            if status.get(key, False):
                st.success(f"{icon} {name} ✅")
            else:
                st.error(f"{icon} {name} ❌")
        
        # Debug : afficher les URLs utilisées
        with st.expander("🔍 URLs de Services"):
            api_service = get_api_service()
            predictive_service = get_predictive_service()
            genai_service = get_genai_service()
            
            st.text(f"API Gateway: {api_service.base_url}")
            st.text(f"Predictive AI: {predictive_service.base_url}")
            st.text(f"Gen AI: {genai_service.base_url}")
        
        if st.button("🔄 Actualiser Statut"):
            st.cache_resource.clear()
            st.rerun()