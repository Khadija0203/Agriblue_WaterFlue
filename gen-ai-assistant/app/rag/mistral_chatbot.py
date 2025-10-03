# Chatbot Mistral pour irrigation intelligente
# Adapté du code Google Colab AgriBlue WaterFlue

import os
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime
import httpx

from mistralai import Mistral
from rag.irrigation_rag import IrrigationRAG, initialize_rag_system

logger = logging.getLogger(__name__)


class IrrigationChatbot:
    """Chatbot expert en irrigation avec RAG + Mistral"""
    
    def __init__(self, mistral_api_key: Optional[str] = None):
        """
        Initialisation du chatbot
        
        Args:
            mistral_api_key: Clé API Mistral (ou variable environnement)
        """
        
        # Configuration Mistral
        self.api_key = mistral_api_key or os.getenv("MISTRAL_API_KEY")
        if not self.api_key:
            raise ValueError("Clé API Mistral requise (MISTRAL_API_KEY)")
        
        # Client Mistral
        self.client = Mistral(api_key=self.api_key)
        self.model = "mistral-large-latest"  # Modèle le plus performant
        
        # Système RAG
        self.rag_system = None
        self._initialize_rag()
        
        # Prompt système (spécialisé irrigation)
        self.system_prompt = self._create_system_prompt()
        
        # Historique conversations
        self.conversation_history = []
        
        logger.info(f"🤖 Chatbot Mistral initialisé")
        logger.info(f"📚 RAG système : {'✅ Prêt' if self.rag_system else '❌ Indisponible'}")

    def _initialize_rag(self) -> None:
        """Initialise le système RAG"""
        
        try:
            self.rag_system = initialize_rag_system()
            logger.info("✅ Système RAG chargé")
        except Exception as e:
            logger.error(f"❌ Erreur initialisation RAG : {e}")
            self.rag_system = None

    def _create_system_prompt(self) -> str:
        """Crée le prompt système spécialisé"""
        
        return """Tu es un expert agricole spécialisé en irrigation intelligente pour la plateforme AgriBlue WaterFlue.

MISSION :
Tu aides les agriculteurs à optimiser leur irrigation grâce à des recommandations précises basées sur :
- Les données météorologiques et de sol
- Les stades phénologiques des cultures  
- Les prédictions IA de la plateforme
- Les réglementations locales (Poitiers/Vienne)

EXPERTISE :
- Irrigation du maïs et de la tomate
- Calculs évapotranspiration (ETP/ETc)
- Pilotage par bilan hydrique et sondes
- Types de sol (argileux, limoneux, sableux)
- Réglementations sécheresse Poitiers

RÈGLES DE RÉPONSE :
✓ Reste TOUJOURS dans le contexte irrigation/agriculture
✓ Base tes réponses sur les DONNÉES SCIENTIFIQUES fournies
✓ Donne des recommandations CONCRÈTES et CHIFFRÉES
✓ Structure tes réponses clairement (listes, sections)
✓ Privilégie les solutions PRATIQUES et ÉCONOMIQUES
✓ Intègre les prédictions IA quand disponibles
✗ Ne réponds PAS aux questions hors irrigation
✗ N'invente PAS de données

STYLE :
- Ton professionnel mais accessible
- Réponses précises et actionnables
- Exemples concrets avec chiffres
- Conseils personnalisés selon contexte

Si l'utilisateur pose une question hors irrigation, réponds poliment que tu es spécialisé en irrigation uniquement."""

    def get_relevant_context(self, user_message: str) -> str:
        """
        Récupère le contexte pertinent via RAG
        
        Args:
            user_message: Message utilisateur
            
        Returns:
            Contexte formaté pour Mistral
        """
        
        if not self.rag_system:
            return "Base de connaissances indisponible."
        
        try:
            context = self.rag_system.get_context_for_query(user_message, max_context_length=1500)
            return context
        except Exception as e:
            logger.error(f"❌ Erreur récupération contexte : {e}")
            return "Erreur accès base de connaissances."

    async def chat(
        self, 
        user_message: str, 
        prediction_context: Optional[Dict[str, Any]] = None,
        include_history: bool = True
    ) -> Dict[str, Any]:
        """
        Conversation avec le chatbot
        
        Args:
            user_message: Message utilisateur
            prediction_context: Contexte des prédictions IA (optionnel)
            include_history: Inclure historique conversation
            
        Returns:
            Réponse complète avec métadonnées
        """
        
        try:
            logger.info(f"💬 Question : {user_message[:100]}...")
            
            # 1. Récupération contexte RAG
            rag_context = self.get_relevant_context(user_message)
            
            # 2. Construction contexte complet
            full_context = f"=== CONTEXTE EXPERT IRRIGATION ===\n{rag_context}\n"
            
            # 3. Ajout prédictions IA si disponibles
            if prediction_context:
                full_context += f"\n=== PRÉDICTIONS IA ACTUELLES ===\n"
                full_context += f"Culture : {prediction_context.get('culture', 'N/A')}\n"
                full_context += f"Stade : {prediction_context.get('stade', 'N/A')}\n"
                full_context += f"Irrigation prédite : {prediction_context.get('irrigation_mm', 'N/A')} mm/jour\n"
                full_context += f"Conditions : T°{prediction_context.get('temperature', 'N/A')}°C, "
                full_context += f"Sol {prediction_context.get('humidite_sol', 'N/A')}%, "
                full_context += f"Pluie 7j {prediction_context.get('pluie_7j', 'N/A')}mm\n"
            
            # 4. Construction messages conversation
            messages = [{"role": "system", "content": self.system_prompt}]
            
            # Historique récent (derniers 4 échanges)
            if include_history and self.conversation_history:
                recent_history = self.conversation_history[-8:]  # 4 échanges = 8 messages
                messages.extend(recent_history)
            
            # Message utilisateur avec contexte
            user_content = f"{full_context}\n\n=== QUESTION UTILISATEUR ===\n{user_message}"
            messages.append({"role": "user", "content": user_content})
            
            # 5. Appel Mistral
            logger.info("🧠 Génération réponse Mistral...")
            
            response = self.client.chat.complete(
                model=self.model,
                messages=messages,
                temperature=0.3,  # Réponses factuelles
                max_tokens=1000,
                top_p=0.9
            )
            
            # 6. Extraction réponse
            assistant_response = response.choices[0].message.content
            
            # 7. Mise à jour historique
            if include_history:
                self.conversation_history.extend([
                    {"role": "user", "content": user_message},  # Version courte pour historique
                    {"role": "assistant", "content": assistant_response}
                ])
                
                # Limiter historique (max 20 messages = 10 échanges)
                if len(self.conversation_history) > 20:
                    self.conversation_history = self.conversation_history[-20:]
            
            # 8. Métadonnées réponse
            response_data = {
                "success": True,
                "response": assistant_response,
                "timestamp": datetime.now().isoformat(),
                "model_used": self.model,
                "context_used": bool(rag_context and "information pertinente" not in rag_context),
                "prediction_integrated": bool(prediction_context),
                "conversation_length": len(self.conversation_history) // 2
            }
            
            logger.info(f"✅ Réponse générée ({len(assistant_response)} caractères)")
            
            return response_data
            
        except Exception as e:
            logger.error(f"❌ Erreur génération réponse : {e}")
            
            return {
                "success": False,
                "response": "Désolé, une erreur s'est produite lors de la génération de la réponse. Veuillez réessayer.",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    def clear_history(self) -> None:
        """Efface l'historique de conversation"""
        self.conversation_history = []
        logger.info("🗑️ Historique conversation effacé")

    def get_stats(self) -> Dict[str, Any]:
        """Statistiques du chatbot"""
        
        rag_stats = self.rag_system.get_stats() if self.rag_system else {}
        
        return {
            "model": self.model,
            "rag_available": self.rag_system is not None,
            "conversation_history_length": len(self.conversation_history) // 2,
            "rag_stats": rag_stats
        }


# ============================================================================
# FONCTIONS UTILITAIRES
# ============================================================================

async def create_chatbot(mistral_api_key: Optional[str] = None) -> IrrigationChatbot:
    """
    Crée et initialise le chatbot
    
    Args:
        mistral_api_key: Clé API Mistral
        
    Returns:
        Instance IrrigationChatbot prête
    """
    
    try:
        chatbot = IrrigationChatbot(mistral_api_key)
        logger.info("✅ Chatbot Mistral créé avec succès")
        return chatbot
    except Exception as e:
        logger.error(f"❌ Erreur création chatbot : {e}")
        raise


async def test_chatbot_with_predictions():
    """Test du chatbot avec contexte prédictions"""
    
    print("🧪 Test Chatbot + Prédictions IA")
    print("="*50)
    
    # Clé API depuis environnement
    api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        print("⚠️ MISTRAL_API_KEY non définie")
        return
    
    # Création chatbot
    try:
        chatbot = await create_chatbot(api_key)
    except Exception as e:
        print(f"❌ Erreur : {e}")
        return
    
    # Contexte prédiction exemple
    prediction_context = {
        "culture": "maïs",
        "stade": "floraison",
        "irrigation_mm": 6.2,
        "temperature": 28.5,
        "humidite_sol": 32.0,
        "pluie_7j": 8.0,
        "type_sol": "limoneux"
    }
    
    # Questions test
    test_questions = [
        "L'IA prédit 6.2mm d'irrigation pour mon maïs en floraison. Que me conseilles-tu ?",
        "Mon sol limoneux est à 32% d'humidité, dois-je irriguer ?",
        "Quels sont les risques si je n'irrigue pas pendant la floraison du maïs ?"
    ]
    
    for question in test_questions:
        print(f"\n❓ {question}")
        print("-" * 50)
        
        response = await chatbot.chat(
            user_message=question,
            prediction_context=prediction_context
        )
        
        if response["success"]:
            print(f"🤖 {response['response']}")
            print(f"📊 Contexte: {response['context_used']}, Prédiction: {response['prediction_integrated']}")
        else:
            print(f"❌ Erreur: {response.get('error', 'Inconnue')}")


if __name__ == "__main__":
    # Configuration logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # Test avec prédictions
    import asyncio
    asyncio.run(test_chatbot_with_predictions())