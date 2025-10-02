"""
💬 Page Chatbot IA - AgriBlue WaterFlow  
Interface pour l'assistant conversationnel d'irrigation (RAG + Mistral)
"""

import streamlit as st
import sys
import os
from datetime import datetime
import uuid

# Ajouter les services au path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'services'))
from api_services import get_genai_service, display_service_status

def render_chatbot_page():
    """Rendu de la page du chatbot IA"""
    
    st.title("💬 Assistant IA d'Irrigation")
    st.markdown("Posez vos questions sur l'irrigation, nos experts virtuels vous répondent !")
    st.markdown("---")
    
    # Affichage du statut des services
    display_service_status()
    
    # Service Gen AI
    genai_service = get_genai_service()
    
    # Initialisation de l'état de session
    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = str(uuid.uuid4())
    
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    
    if "knowledge_search_history" not in st.session_state:
        st.session_state.knowledge_search_history = []
    
    # Sidebar pour les options
    with st.sidebar:
        st.markdown("### 🎛️ Options du Chat")
        
        # Type de chat
        chat_mode = st.selectbox(
            "Mode de conversation",
            ["💬 Chat Général", "🌾 Conseils d'Irrigation", "📚 Recherche Documentaire"],
            help="Sélectionnez le type d'assistance souhaité"
        )
        
        # Paramètres avancés
        with st.expander("⚙️ Paramètres Avancés"):
            max_tokens = st.slider(
                "Longueur max. réponse",
                min_value=100,
                max_value=2000,
                value=1000,
                step=100,
                help="Nombre maximum de tokens pour la réponse"
            )
            
            temperature = st.slider(
                "Créativité (si supporté)",
                min_value=0.0,
                max_value=1.0,
                value=0.7,
                step=0.1,
                help="Niveau de créativité de l'IA (0=factuel, 1=créatif)"
            )
        
        # Actions
        st.markdown("### 🔧 Actions")
        
        if st.button("🗑️ Effacer Conversation"):
            st.session_state.chat_history = []
            st.session_state.conversation_id = str(uuid.uuid4())
            st.success("Conversation effacée !")
        
        if st.button("📊 Statut Système IA"):
            with st.spinner("Vérification du système..."):
                status = genai_service.get_system_status()
                if "error" not in status:
                    st.success("✅ Système IA opérationnel")
                    st.json(status)
                else:
                    st.error("❌ Problème avec le système IA")
                    st.error(status["error"])
        
        # Exemples de questions
        st.markdown("### 💡 Questions Exemples")
        example_questions = [
            "Comment calculer les besoins en eau du maïs ?",
            "Quand irriguer les tomates en floraison ?",
            "Différence entre sol argileux et sableux ?",
            "Méthodes d'irrigation économiques ?",
            "Signes de stress hydrique des cultures ?"
        ]
        
        for question in example_questions:
            if st.button(f"💭 {question[:30]}...", key=f"example_{hash(question)}"):
                st.session_state.temp_question = question
    
    # Interface principale selon le mode
    if chat_mode == "💬 Chat Général":
        render_general_chat(genai_service, max_tokens, temperature)
    elif chat_mode == "🌾 Conseils d'Irrigation":
        render_irrigation_advice(genai_service, max_tokens)
    else:  # Recherche Documentaire
        render_knowledge_search(genai_service)


def render_general_chat(genai_service, max_tokens: int, temperature: float):
    """Interface de chat général"""
    
    st.markdown("### 💬 Conversation Générale")
    st.markdown("Discutez librement avec l'assistant IA sur tous les aspects de l'irrigation.")
    
    # Affichage de l'historique de chat
    chat_container = st.container()
    
    with chat_container:
        display_chat_history()
    
    # Zone de saisie
    col1, col2 = st.columns([4, 1])
    
    with col1:
        # Récupération de la question temporaire (depuis les exemples)
        default_message = st.session_state.get("temp_question", "")
        if default_message:
            del st.session_state.temp_question
        
        user_message = st.text_input(
            "💭 Votre question :", 
            value=default_message,
            placeholder="Posez votre question sur l'irrigation...",
            key="user_input"
        )
    
    with col2:
        send_button = st.button("📤 Envoyer", type="primary", use_container_width=True)
    
    # Traitement du message - seulement si bouton cliqué
    if send_button and user_message.strip():
        process_chat_message(genai_service, user_message, max_tokens, temperature)


def render_irrigation_advice(genai_service, max_tokens: int):
    """Interface pour conseils d'irrigation spécialisés"""
    
    st.markdown("### 🌾 Conseils d'Irrigation Spécialisés")
    st.markdown("Obtenez des conseils personnalisés basés sur votre contexte agricole.")
    
    # Contexte agricole
    col1, col2 = st.columns(2)
    
    with col1:
        culture_context = st.selectbox(
            "Culture concernée",
            ["", "Maïs", "Tomate", "Blé", "Pomme de terre", "Autre"],
            help="Sélectionnez la culture pour des conseils personnalisés"
        )
        
        stade_context = st.selectbox(
            "Stade de développement",
            ["", "Semis/Plantation", "Croissance", "Floraison", "Nouaison", "Maturation", "Récolte"],
            help="Stade actuel de la culture"
        )
    
    with col2:
        saison_context = st.selectbox(
            "Saison",
            ["", "Printemps", "Été", "Automne", "Hiver"],
            help="Saison actuelle"
        )
        
        region_context = st.text_input(
            "Région (optionnel)",
            placeholder="ex: Poitou-Charentes",
            help="Votre région pour des conseils localisés"
        )
    
    # Question avec contexte
    user_message = st.text_area(
        "💭 Votre question détaillée :",
        placeholder="Décrivez votre situation et posez votre question...",
        height=100
    )
    
    if st.button("🌾 Obtenir Conseils", type="primary", use_container_width=True):
        if user_message.strip():
            # Construction du contexte
            context = {
                "type": "irrigation_advice",
                "culture": culture_context,
                "stade": stade_context,
                "saison": saison_context,
                "region": region_context
            }
            
            process_irrigation_advice(genai_service, user_message, context, max_tokens)
        else:
            st.warning("⚠️ Veuillez poser une question avant de continuer.")
    
    # Affichage de l'historique
    display_chat_history()


def render_knowledge_search(genai_service):
    """Interface de recherche dans la base de connaissances"""
    
    st.markdown("### 📚 Recherche Documentaire")
    st.markdown("Recherchez des informations spécifiques dans notre base de connaissances.")
    
    # Paramètres de recherche
    col1, col2 = st.columns([3, 1])
    
    with col1:
        search_query = st.text_input(
            "🔍 Recherche :",
            placeholder="Mots-clés à rechercher...",
            help="Saisissez les termes à rechercher dans la documentation"
        )
    
    with col2:
        top_k = st.selectbox(
            "Nb résultats",
            [3, 5, 8, 10],
            index=1,
            help="Nombre de résultats à afficher"
        )
    
    if st.button("🔍 Rechercher", type="primary", use_container_width=True):
        if search_query.strip():
            with st.spinner("🔍 Recherche en cours..."):
                search_results = genai_service.search_knowledge_base(search_query, top_k)
                
                if "error" not in search_results:
                    display_search_results(search_results, search_query)
                    
                    # Sauvegarde dans l'historique
                    st.session_state.knowledge_search_history.append({
                        "query": search_query,
                        "results": search_results,
                        "timestamp": datetime.now().isoformat()
                    })
                else:
                    st.error(f"❌ Erreur de recherche : {search_results['error']}")
        else:
            st.warning("⚠️ Veuillez saisir des mots-clés pour la recherche.")
    
    # Historique de recherche
    if st.session_state.knowledge_search_history:
        st.markdown("### 📋 Historique de Recherche")
        
        for i, search in enumerate(reversed(st.session_state.knowledge_search_history[-5:])):
            with st.expander(f"🔍 {search['query']} - {search['timestamp'][:19]}"):
                display_search_results(search['results'], search['query'])


def process_chat_message(genai_service, message: str, max_tokens: int, temperature: float):
    """Traite un message de chat général"""
    
    # Protection contre les envois multiples
    if "last_message" in st.session_state and st.session_state.last_message == message:
        return
    
    st.session_state.last_message = message
    
    with st.spinner("🤖 L'IA réfléchit..."):
        # Contexte pour le chat général
        context = {
            "type": "general_chat",
            "temperature": temperature
        }
        
        response = genai_service.chat(
            message=message,
            conversation_id=st.session_state.conversation_id,
            context=context,
            max_tokens=max_tokens
        )
        
        if "error" not in response:
            # Ajout à l'historique
            st.session_state.chat_history.append({
                "user": message,
                "assistant": response["message"],
                "timestamp": datetime.now().isoformat(),
                "sources": response.get("sources", []),
                "confidence": response.get("confidence", 0.8)
            })
            
            # Réinitialiser la protection
            if "last_message" in st.session_state:
                del st.session_state.last_message
        else:
            st.error(f"❌ Erreur de chat : {response['error']}")
            # Réinitialiser en cas d'erreur aussi
            if "last_message" in st.session_state:
                del st.session_state.last_message


def process_irrigation_advice(genai_service, message: str, context: dict, max_tokens: int):
    """Traite une demande de conseil d'irrigation"""
    
    # Protection contre les envois multiples
    advice_key = f"advice_{hash(message)}"
    if advice_key in st.session_state:
        return
    
    st.session_state[advice_key] = True
    
    with st.spinner("🌾 Génération des conseils personnalisés..."):
        response = genai_service.get_irrigation_advice(
            message=message,
            conversation_id=st.session_state.conversation_id
        )
        
        if "error" not in response:
            # Ajout à l'historique avec contexte
            advice_entry = {
                "user": message,
                "assistant": response["message"],
                "timestamp": datetime.now().isoformat(),
                "sources": response.get("sources", []),
                "confidence": response.get("confidence", 0.8),
                "context": context,
                "type": "irrigation_advice"
            }
            
            st.session_state.chat_history.append(advice_entry)
            # Message ajouté à l'historique
        else:
            st.error(f"❌ Erreur lors de la génération des conseils : {response['error']}")
        
        # Nettoyer la protection après traitement
        if advice_key in st.session_state:
            del st.session_state[advice_key]


def display_chat_history():
    """Affiche l'historique de chat"""
    
    if not st.session_state.chat_history:
        st.info("💬 Commencez la conversation en posant une question !")
        return
    
    st.markdown("### 💬 Conversation")
    
    for i, exchange in enumerate(st.session_state.chat_history):
        # Message utilisateur
        with st.chat_message("user"):
            st.write(exchange["user"])
        
        # Réponse assistant
        with st.chat_message("assistant"):
            st.write(exchange["assistant"])
            
            # Métadonnées
            col1, col2, col3 = st.columns(3)
            
            with col1:
                confidence = exchange.get("confidence", 0.8)
                st.caption(f"🎯 Confiance: {confidence*100:.0f}%")
            
            with col2:
                timestamp = exchange["timestamp"][:19].replace("T", " ")
                st.caption(f"🕒 {timestamp}")
            
            with col3:
                sources = exchange.get("sources", [])
                if sources:
                    st.caption(f"📚 {len(sources)} source(s)")
            
            # Contexte spécialisé pour les conseils d'irrigation
            if exchange.get("type") == "irrigation_advice":
                context = exchange.get("context", {})
                if any(context.values()):
                    with st.expander("🌾 Contexte"):
                        for key, value in context.items():
                            if value and key != "type":
                                st.text(f"{key.title()}: {value}")


def display_search_results(search_results: dict, query: str):
    """Affiche les résultats de recherche"""
    
    results = search_results.get("results", [])
    total_found = search_results.get("total_found", 0)
    search_time = search_results.get("search_time_ms", 0)
    
    st.success(f"✅ {total_found} résultat(s) trouvé(s) en {search_time:.1f}ms")
    
    for i, result in enumerate(results):
        with st.expander(f"📄 Résultat {i+1} - Score: {result.get('score', 0):.3f}"):
            st.markdown(f"**Contenu :** {result.get('content', 'N/A')}")
            
            metadata = result.get("metadata", {})
            if metadata:
                st.markdown("**Métadonnées :**")
                st.json(metadata)


if __name__ == "__main__":
    render_chatbot_page()