# Routes de chatbot pour Gen AI Assistant Service
# AgriBlue WaterFlue - Endpoints RAG + Chatbot

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime
import os
import requests

logger = logging.getLogger(__name__)

try:
    from rag.irrigation_rag import IrrigationRAG
    from rag.mistral_chatbot import IrrigationChatbot
    FULL_RAG_AVAILABLE = True
except ImportError as e:
    logger.warning(f"RAG complet non disponible : {e}, utilisation version simplifiée")
    FULL_RAG_AVAILABLE = False

# Fallback vers version simplifiée
from rag.simple_irrigation_rag import SimpleIrrigationRAG, SimpleMistralChatbot

router = APIRouter()

# Instances globales (chargées au démarrage)
rag_system: Optional[IrrigationRAG] = None
chatbot: Optional[IrrigationChatbot] = None

# ============================================================================
# MODÈLES PYDANTIC
# ============================================================================

class ChatMessage(BaseModel):
    """Message de chat"""
    role: str = Field(..., description="user ou assistant")
    content: str = Field(..., description="Contenu du message")
    timestamp: Optional[str] = Field(default=None, description="Timestamp")

class ChatRequest(BaseModel):
    """Requête de chat"""
    message: str = Field(..., description="Question/message utilisateur")
    conversation_id: Optional[str] = Field(default=None, description="ID conversation")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Contexte additionnel")
    max_tokens: Optional[int] = Field(default=1000, description="Limite tokens réponse")

class ChatResponse(BaseModel):
    """Réponse de chat"""
    message: str = Field(..., description="Réponse du chatbot")
    conversation_id: str = Field(..., description="ID de conversation")
    sources: List[str] = Field(..., description="Sources utilisées pour RAG")
    confidence: float = Field(..., description="Confiance de la réponse (0-1)")
    timestamp: str = Field(..., description="Timestamp de la réponse")
    context_used: List[str] = Field(..., description="Extraits de contexte utilisés")

class RAGSearchRequest(BaseModel):
    """Requête de recherche RAG"""
    query: str = Field(..., description="Requête de recherche")
    top_k: Optional[int] = Field(default=5, description="Nombre de résultats")

class RAGSearchResponse(BaseModel):
    """Réponse recherche RAG"""
    query: str
    results: List[Dict[str, Any]]
    total_found: int
    search_time_ms: float

class SystemStatusResponse(BaseModel):
    """Status du système RAG + Chatbot"""
    rag_loaded: bool
    chatbot_loaded: bool
    mistral_api_configured: bool
    knowledge_base_documents: int
    embedding_model: str
    system_ready: bool

# ============================================================================
# UTILITAIRES
# ============================================================================

def get_predictive_ai_forecast() -> Optional[Dict[str, Any]]:
    """Récupère une prévision d'irrigation du service Predictive AI"""
    try:
        # URL du service Predictive AI
        predictive_url = "http://predictive-ai:8000/api/v1/predictions/test-ai"
        
        response = requests.post(
            predictive_url,
            json={"use_sample_data": True},
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            logger.warning(f"Erreur Predictive AI: {response.status_code}")
            return None
            
    except Exception as e:
        logger.warning(f"Impossible de contacter Predictive AI: {e}")
        return None

def load_systems_if_needed():
    """Charge RAG et Chatbot si pas encore chargés"""
    global rag_system, chatbot
    
    try:
        # Chargement RAG
        if rag_system is None:
            logger.info("📚 Chargement système RAG...")
            
            if FULL_RAG_AVAILABLE:
                try:
                    rag_system = IrrigationRAG()
                    logger.info("✅ RAG complet chargé avec succès")
                except Exception as e:
                    logger.warning(f"⚠️ RAG complet échoué : {e}, basculement vers version simple")
                    rag_system = SimpleIrrigationRAG()
                    logger.info("✅ RAG simple chargé avec succès")
            else:
                rag_system = SimpleIrrigationRAG()
                logger.info("✅ RAG simple chargé avec succès")
        
        # Chargement Chatbot
        if chatbot is None:
            logger.info("🤖 Chargement Chatbot...")
            
            if FULL_RAG_AVAILABLE and hasattr(rag_system, '__class__') and rag_system.__class__.__name__ == 'IrrigationRAG':
                try:
                    chatbot = IrrigationChatbot(rag_system=rag_system)
                    logger.info("✅ Mistral Chatbot chargé avec succès")
                except Exception as e:
                    logger.warning(f"⚠️ Mistral Chatbot échoué : {e}, basculement vers version simple")
                    chatbot = SimpleMistralChatbot(rag_system=rag_system)
                    logger.info("✅ Chatbot simple chargé avec succès")
            else:
                chatbot = SimpleMistralChatbot(rag_system=rag_system)
                logger.info("✅ Chatbot simple chargé avec succès")
            
    except Exception as e:
        logger.error(f"❌ Erreur chargement systèmes : {e}")
        # Dernière tentative avec version ultra-simple
        try:
            rag_system = SimpleIrrigationRAG()
            chatbot = SimpleMistralChatbot(rag_system=rag_system)
            logger.info("✅ Systèmes simples chargés en mode dégradé")
        except Exception as fatal_e:
            logger.error(f"❌ Échec total du chargement : {fatal_e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Erreur initialisation : {str(fatal_e)}"
            )

# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/system/status", response_model=SystemStatusResponse)
async def get_system_status():
    """Status du système RAG + Chatbot"""
    
    load_systems_if_needed()
    
    # Détermination du modèle utilisé
    if rag_system and hasattr(rag_system, '__class__'):
        if rag_system.__class__.__name__ == 'SimpleIrrigationRAG':
            embedding_model = "simple-text-matching"
            rag_mode = "Simple"
        else:
            embedding_model = "sentence-transformers/all-MiniLM-L6-v2"
            rag_mode = "Complet"
    else:
        embedding_model = "unknown"
        rag_mode = "Non chargé"
    
    return SystemStatusResponse(
        rag_loaded=rag_system is not None,
        chatbot_loaded=chatbot is not None,
        mistral_api_configured=bool(os.getenv("MISTRAL_API_KEY")),
        knowledge_base_documents=len(rag_system.knowledge_base) if rag_system else 0,
        embedding_model=f"{embedding_model} ({rag_mode})",
        system_ready=rag_system is not None and chatbot is not None
    )

@router.post("/rag/search", response_model=RAGSearchResponse)
async def search_knowledge_base(request: RAGSearchRequest):
    """Recherche dans la base de connaissances RAG"""
    
    load_systems_if_needed()
    
    if not rag_system:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Système RAG non disponible"
        )
    
    try:
        import time
        start_time = time.time()
        
        # Recherche RAG
        results = rag_system.search(request.query, top_k=request.top_k)
        
        search_time = (time.time() - start_time) * 1000  # en ms
        
        return RAGSearchResponse(
            query=request.query,
            results=results,
            total_found=len(results),
            search_time_ms=round(search_time, 2)
        )
        
    except Exception as e:
        logger.error(f"❌ Erreur recherche RAG : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur recherche : {str(e)}"
        )

@router.post("/chat", response_model=ChatResponse)
async def chat_with_assistant(request: ChatRequest):
    """
    Chat avec l'assistant IA irrigation - ENDPOINT PRINCIPAL
    Utilise RAG + Mistral pour réponses contextuelles
    """
    
    try:
        load_systems_if_needed()
        
        if not chatbot:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Chatbot non disponible"
            )
        
        # Chat avec contexte RAG
        response_data = chatbot.chat(
            message=request.message,
            conversation_id=request.conversation_id,
            context=request.context,
            max_tokens=request.max_tokens
        )
        
        logger.info(f"💬 Chat réponse générée pour : {request.message[:50]}...")
        
        return ChatResponse(
            message=response_data["response"],
            conversation_id=response_data["conversation_id"],
            sources=response_data.get("sources", []),
            confidence=response_data.get("confidence", 0.8),
            timestamp=datetime.now().isoformat(),
            context_used=response_data.get("context_used", [])
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur chat : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur chat : {str(e)}"
        )

@router.post("/chat/irrigation-advice")
async def get_irrigation_advice(request: ChatRequest):
    """
    Conseil d'irrigation spécialisé
    Endpoint optimisé pour questions d'irrigation
    """
    
    # Préparation contexte spécialisé irrigation
    irrigation_context = {
        "topic": "irrigation",
        "focus": "practical_advice",
        "user_type": "farmer"
    }
    
    # Fusion avec contexte utilisateur
    if request.context:
        irrigation_context.update(request.context)
    
    # Appel chat principal avec contexte irrigation
    chat_request = ChatRequest(
        message=request.message,
        conversation_id=request.conversation_id,
        context=irrigation_context,
        max_tokens=request.max_tokens
    )
    
    return await chat_with_assistant(chat_request)

@router.get("/chat/conversations/{conversation_id}")
async def get_conversation_history(conversation_id: str):
    """Récupère l'historique d'une conversation"""
    
    load_systems_if_needed()
    
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chatbot non disponible"
        )
    
    history = chatbot.get_conversation_history(conversation_id)
    
    return {
        "conversation_id": conversation_id,
        "messages": history,
        "message_count": len(history)
    }

@router.delete("/chat/conversations/{conversation_id}")
async def clear_conversation(conversation_id: str):
    """Efface une conversation"""
    
    load_systems_if_needed()
    
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chatbot non disponible"
        )
    
    chatbot.clear_conversation(conversation_id)
    
    return {"message": f"Conversation {conversation_id} effacée"}

# ============================================================================
# ENDPOINTS DE TEST
# ============================================================================

@router.get("/test/sample-chat")
async def test_sample_chat():
    """Test avec question échantillon"""
    
    sample_request = ChatRequest(
        message="Comment calculer les besoins en eau pour du maïs en floraison ?",
        conversation_id="test-conversation"
    )
    
    return await chat_with_assistant(sample_request)

@router.get("/test/rag-search")
async def test_rag_search():
    """Test recherche RAG"""
    
    search_request = RAGSearchRequest(
        query="irrigation maïs floraison",
        top_k=3
    )
    
    return await search_knowledge_base(search_request)

# Initialisation lazy - les systèmes seront chargés à la première requête