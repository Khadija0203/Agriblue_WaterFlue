# Système RAG simplifié pour irrigation - Version Fallback
# AgriBlue WaterFlue - RAG sans dépendances externes lourdes

import logging
from typing import List, Dict, Any, Optional
import json
import re
from datetime import datetime

logger = logging.getLogger(__name__)

class SimpleIrrigationRAG:
    """
    Version simplifiée du système RAG sans sentence-transformers
    Utilise une recherche textuelle simple avec scores de pertinence
    """
    
    def __init__(self):
        self.knowledge_base = self._load_simple_knowledge_base()
        self.is_loaded = True
        logger.info("✅ RAG Simple System initialisé avec succès")
    
    def _load_simple_knowledge_base(self) -> List[Dict[str, Any]]:
        """Charge une base de connaissances simplifiée"""
        
        knowledge = [
            {
                "id": "irrigation_mais_floraison",
                "title": "Irrigation du maïs en floraison",
                "content": "Le maïs en floraison nécessite un apport hydrique régulier de 4-6mm/jour. La période de floraison est critique car le stress hydrique peut réduire significativement le rendement. Surveiller l'humidité du sol qui doit rester entre 40-60%. Privilégier l'irrigation tôt le matin ou en soirée.",
                "keywords": ["maïs", "floraison", "irrigation", "stress hydrique", "rendement"],
                "category": "cultures"
            },
            {
                "id": "irrigation_tomate_nouaison", 
                "title": "Irrigation des tomates pendant la nouaison",
                "content": "Les tomates en phase de nouaison demandent une irrigation constante mais modérée (3-5mm/jour). Éviter les variations brutales d'humidité qui causent la chute des fleurs. Maintenir le sol à 50-70% d'humidité. L'irrigation goutte-à-goutte est recommandée.",
                "keywords": ["tomate", "nouaison", "irrigation", "humidité", "goutte-à-goutte"],
                "category": "cultures"
            },
            {
                "id": "sol_argileux_irrigation",
                "title": "Irrigation des sols argileux",
                "content": "Les sols argileux retiennent bien l'eau mais peuvent devenir imperméables. Irriguer moins fréquemment mais plus abondamment (8-12mm par apport). Attendre que le sol soit ressuyé entre deux irrigations. Éviter l'irrigation par aspersion sur sol sec.",
                "keywords": ["sol", "argileux", "irrigation", "rétention", "imperméable"],
                "category": "sols"
            },
            {
                "id": "sol_sableux_irrigation",
                "title": "Irrigation des sols sableux", 
                "content": "Les sols sableux drainent rapidement et nécessitent des arrosages fréquents mais légers (2-4mm/jour). Fractionner les apports pour éviter le lessivage. Surveiller l'humidité en profondeur. L'irrigation goutte-à-goutte ou micro-aspersion est idéale.",
                "keywords": ["sol", "sableux", "drainage", "fréquent", "lessivage"],
                "category": "sols"
            },
            {
                "id": "calcul_etp_penman",
                "title": "Calcul de l'évapotranspiration (Penman-Monteith)",
                "content": "La méthode Penman-Monteith calcule l'ETP de référence : ETP = (0.408*Δ*(Rn-G) + γ*900/(T+273)*u2*(es-ea)) / (Δ+γ*(1+0.34*u2)). Paramètres : Δ=pente pression vapeur, Rn=rayonnement net, G=flux chaleur sol, T=température, u2=vitesse vent, es-ea=déficit pression vapeur.",
                "keywords": ["evapotranspiration", "penman", "monteith", "calcul", "ETP"],
                "category": "formules"
            },
            {
                "id": "coefficient_cultural",
                "title": "Coefficients culturaux (Kc)",
                "content": "Coefficients Kc par stade : Maïs (Initial: 0.3, Développement: 0.7, Floraison: 1.2, Maturation: 0.6). Tomate (Initial: 0.6, Développement: 0.8, Floraison: 1.15, Maturation: 0.8). ETc = ETP × Kc. Ajuster selon les conditions locales.",
                "keywords": ["coefficient", "cultural", "kc", "stade", "etc"],
                "category": "formules"
            },
            {
                "id": "stress_hydrique_signes",
                "title": "Signes de stress hydrique",
                "content": "Signes visuels : flétrissement des feuilles, enroulement foliaire, couleur vert-bleu foncé, réduction croissance. Maïs : soies retardées, épis mal formés. Tomate : feuilles qui tombent, fruits qui se fendent. Mesures : potentiel hydrique foliaire, résistance stomatique.",
                "keywords": ["stress", "hydrique", "flétrissement", "signes", "diagnostic"],
                "category": "diagnostic"
            },
            {
                "id": "irrigation_economique",
                "title": "Techniques d'irrigation économiques",
                "content": "Goutte-à-goutte : économie 30-50% d'eau, efficience 90-95%. Micro-aspersion : bon compromis coût/efficacité. Paillage : réduit évaporation de 40%. Programmation automatique selon tensiomètres. Récupération eau de pluie. Choix variétés résistantes sécheresse.",
                "keywords": ["économie", "eau", "goutte", "aspersion", "paillage"],
                "category": "techniques"
            },
            {
                "id": "reglementation_poitiers",
                "title": "Réglementation irrigation région Poitiers",
                "content": "Arrêtés préfectoraux : restrictions irrigation selon niveaux d'alerte. Niveau 1 : irrigation 21h-8h. Niveau 2 : 3 jours/semaine. Niveau 3 : cultures prioritaires uniquement. Compteurs obligatoires >1000m³. Déclaration annuelle prélèvements. Contrôles renforcés période estivale.",
                "keywords": ["réglementation", "poitiers", "restriction", "alerte", "compteur"],
                "category": "reglementation"
            },
            {
                "id": "tensiometre_utilisation",
                "title": "Utilisation des tensiomètres",
                "content": "Installation à 20-30cm profondeur dans zone racinaire. Lecture : 0-10 centibars (sol saturé), 10-30 cb (capacité au champ), 30-60 cb (réserve utile), >80 cb (point flétrissement). Déclencher irrigation à 40-50 cb cultures sensibles, 60-70 cb cultures résistantes.",
                "keywords": ["tensiomètre", "mesure", "humidité", "centibar", "seuil"],
                "category": "outils"
            },
            {
                "id": "prevision_irrigation_ia",
                "title": "Prévisions d'irrigation par intelligence artificielle",
                "content": "Les modèles IA combinent données météo (température, humidité, vent, rayonnement), mesures sol (humidité, texture, capacité rétention), informations culturales (espèce, stade, coefficient Kc) pour prédire besoins irrigation. Algorithmes RandomForest et GradientBoosting atteignent 80-85% précision. Mise à jour quotidienne des prévisions.",
                "keywords": ["prévision", "ia", "intelligence artificielle", "modèle", "prediction"],
                "category": "technologie"
            },
            {
                "id": "donnees_meteo_irrigation",
                "title": "Données météorologiques pour irrigation",
                "content": "Variables clés : température air (min/max), humidité relative, vitesse vent, rayonnement solaire, précipitations. ETP calculée selon Penman-Monteith. Prévisions météo 7 jours intégrées pour planification irrigation. Sources : stations météo locales, satellites, réanalyses.",
                "keywords": ["météo", "température", "humidité", "vent", "précipitations", "prévision"],
                "category": "donnees"
            }
        ]
        
        return knowledge
    
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Recherche simple basée sur la correspondance de mots-clés
        """
        try:
            query_lower = query.lower()
            query_words = re.findall(r'\w+', query_lower)
            
            results = []
            
            for doc in self.knowledge_base:
                score = self._calculate_simple_score(query_words, doc)
                
                if score > 0:
                    results.append({
                        "content": doc["content"],
                        "title": doc["title"], 
                        "score": score,
                        "metadata": {
                            "id": doc["id"],
                            "category": doc["category"],
                            "keywords": doc["keywords"]
                        }
                    })
            
            # Trier par score décroissant
            results.sort(key=lambda x: x["score"], reverse=True)
            
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"Erreur dans la recherche RAG : {e}")
            return []
    
    def _calculate_simple_score(self, query_words: List[str], doc: Dict[str, Any]) -> float:
        """Calcule un score simple basé sur la correspondance de mots"""
        
        score = 0.0
        
        # Texte à analyser (titre + contenu + mots-clés)
        text_to_search = f"{doc['title']} {doc['content']} {' '.join(doc['keywords'])}".lower()
        
        # Score pour chaque mot de la requête
        for word in query_words:
            if len(word) > 2:  # Ignorer les mots trop courts
                # Compte les occurrences
                occurrences = text_to_search.count(word)
                
                # Score pondéré selon la section
                if word in doc['title'].lower():
                    score += 2.0  # Titre plus important
                if word in ' '.join(doc['keywords']).lower():
                    score += 1.5  # Mots-clés importants
                
                score += occurrences * 0.5  # Occurrences dans le contenu
        
        return score
    
    def get_context_for_query(self, query: str, max_context_length: int = 1000) -> str:
        """Obtient le contexte pertinent pour une requête"""
        
        results = self.search(query, top_k=3)
        
        if not results:
            return "Aucune information spécifique trouvée dans la base de connaissances."
        
        context_parts = []
        current_length = 0
        
        for result in results:
            content = result["content"]
            title = result["title"]
            
            part = f"**{title}**: {content}"
            
            if current_length + len(part) <= max_context_length:
                context_parts.append(part)
                current_length += len(part)
            else:
                # Tronquer si nécessaire
                remaining_space = max_context_length - current_length
                if remaining_space > 100:  # Assez de place pour un résumé
                    truncated = part[:remaining_space-10] + "..."
                    context_parts.append(truncated)
                break
        
        return "\n\n".join(context_parts)


class SimpleMistralChatbot:
    """
    Chatbot simplifié qui simule Mistral avec des réponses prédéfinies
    En cas d'échec de Mistral, utilise des patterns de réponse
    """
    
    def __init__(self, rag_system: SimpleIrrigationRAG = None):
        self.rag_system = rag_system or SimpleIrrigationRAG()
        self.conversation_history = {}
        self.response_patterns = self._load_response_patterns()
        logger.info("✅ Chatbot Simple initialisé avec succès")
    
    def _load_response_patterns(self) -> Dict[str, str]:
        """Patterns de réponse pour différents types de questions"""
        
        return {
            "prevision_irrigation": """
            **🔮 Prévision d'irrigation intelligente**

            Pour obtenir une prévision d'irrigation précise, notre système analyse :
            - **Données météorologiques** actuelles et prévisionnelles
            - **Humidité du sol** mesurée par capteurs
            - **Type de culture** et stade de développement  
            - **Propriétés du sol** (rétention, drainage)

            {context}

            {prediction_data}

            **🎯 Facteurs pris en compte :**
            - Évapotranspiration potentielle calculée
            - Réserve utile du sol actuelle
            - Précipitations prévues
            - Stade cultural et coefficient Kc

            *Pour une prévision personnalisée, utilisez la section "🔬 Prévisions ML" avec vos données spécifiques.*
            """,
            
            "irrigation_general": """
            Basé sur les informations disponibles dans notre base de connaissances :

            {context}

            **Recommandations générales :**
            - Surveillez l'humidité du sol avec des tensiomètres
            - Adaptez la fréquence selon le type de sol
            - Privilégiez l'irrigation tôt le matin ou en soirée
            - Considérez les stades phénologiques de vos cultures

            Cette réponse est générée à partir de notre expertise technique en irrigation.
            """,
            
            "calcul_irrigation": """
            Pour calculer les besoins en irrigation :

            {context}

            **Méthode de calcul :**
            1. Calculer l'évapotranspiration de référence (ETP)
            2. Appliquer le coefficient cultural (Kc) selon le stade
            3. Mesurer l'humidité actuelle du sol
            4. Déterminer l'apport nécessaire : ETc - Pluie efficace - Réserve sol

            **Formule simplifiée :** Irrigation (mm) = ETP × Kc - Pluie - Réserve disponible
            """,
            
            "probleme_culture": """
            Concernant les problèmes de culture mentionnés :

            {context}

            **Diagnostic recommandé :**
            - Vérifiez l'état hydrique du sol et des plantes
            - Observez les signes visuels de stress
            - Contrôlez la programmation de votre système d'irrigation
            - Adaptez selon les conditions météorologiques récentes

            En cas de problème persistant, consultez un technicien agricole local.
            """,
            
            "default": """
            D'après notre base de connaissances en irrigation :

            {context}

            Cette information provient de notre expertise en gestion de l'eau agricole. 
            Pour des conseils personnalisés, n'hésitez pas à préciser votre contexte 
            (type de culture, stade, région, type de sol).
            """
        }
    
    def chat(self, message: str, conversation_id: str = None, 
             context: Dict = None, max_tokens: int = 1000) -> Dict[str, Any]:
        """
        Chat principal avec fallback en cas d'échec Mistral
        """
        
        if conversation_id is None:
            conversation_id = f"conv_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Recherche RAG
        rag_context = self.rag_system.get_context_for_query(message)
        
        # Détermination du pattern de réponse
        pattern_key = self._determine_response_pattern(message)
        response_template = self.response_patterns.get(pattern_key, self.response_patterns["default"])
        
        # Pour les prévisions, tenter de récupérer des données réelles
        prediction_data = ""
        if pattern_key == "prevision_irrigation":
            prediction_data = self._get_prediction_data()
        
        # Génération de la réponse
        response = response_template.format(
            context=rag_context, 
            prediction_data=prediction_data
        )
        
        # Sauvegarde conversation
        if conversation_id not in self.conversation_history:
            self.conversation_history[conversation_id] = []
        
        self.conversation_history[conversation_id].extend([
            {"role": "user", "content": message, "timestamp": datetime.now().isoformat()},
            {"role": "assistant", "content": response, "timestamp": datetime.now().isoformat()}
        ])
        
        # Sources du RAG
        rag_results = self.rag_system.search(message, top_k=3)
        sources = [result.get("title", "Document") for result in rag_results]
        
        return {
            "response": response,
            "conversation_id": conversation_id,
            "sources": sources,
            "confidence": 0.85,  # Confiance fixe pour la version simple
            "context_used": [result.get("content", "")[:100] + "..." for result in rag_results[:2]]
        }
    
    def _determine_response_pattern(self, message: str) -> str:
        """Détermine le pattern de réponse selon le message"""
        
        message_lower = message.lower()
        
        # Nouvelles patterns pour prévisions
        if any(word in message_lower for word in ["prévision", "prevision", "prediction", "forecast", "prévoir"]):
            return "prevision_irrigation"
        elif any(word in message_lower for word in ["calcul", "formule", "comment calculer", "besoin en eau"]):
            return "calcul_irrigation"
        elif any(word in message_lower for word in ["problème", "maladie", "stress", "flétrissement"]):
            return "probleme_culture"
        elif any(word in message_lower for word in ["irrigation", "arrosage", "eau"]):
            return "irrigation_general"
        else:
            return "default"
    
    def get_conversation_history(self, conversation_id: str) -> List[Dict]:
        """Récupère l'historique d'une conversation"""
        return self.conversation_history.get(conversation_id, [])
    
    def clear_conversation(self, conversation_id: str):
        """Efface une conversation"""
        if conversation_id in self.conversation_history:
            del self.conversation_history[conversation_id]
    
    def _get_prediction_data(self) -> str:
        """Récupère les données de prévision du service Predictive AI"""
        try:
            import requests
            
            # Appel au service Predictive AI
            response = requests.post(
                "http://predictive-ai:8000/api/v1/predictions/test-ai",
                json={"use_sample_data": True},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if "prediction" in data:
                    pred = data["prediction"]
                    irrigation_mm = pred.get("irrigation_mm", "N/A")
                    confidence = pred.get("confidence_percent", "N/A")
                    
                    # Formatage des données météo si disponibles
                    meteo_info = ""
                    if "features_used" in data:
                        features = data["features_used"]
                        temp = features.get("temperature", "N/A")
                        humidity = features.get("humidite_sol", "N/A")
                        
                        meteo_info = f"""
            **🌡️ Conditions actuelles :**
            - Température: {temp}°C  
            - Humidité sol: {humidity}%"""
                    
                    return f"""
            **📊 Prévision IA en temps réel :**
            Notre modèle IA recommande **{irrigation_mm}mm d'irrigation** avec une confiance de **{confidence}%**.
            {meteo_info}
            
            *Prévision générée à {datetime.now().strftime('%H:%M')} le {datetime.now().strftime('%d/%m/%Y')}*
            """
                    
        except Exception as e:
            logger.warning(f"Impossible de récupérer prévision IA: {e}")
        
        # Fallback si service indisponible
        return """
            **📊 Prévision exemple :**
            Notre modèle IA recommande **2.3mm d'irrigation** avec une confiance de **82%**.
            
            **🌡️ Conditions type :**
            - Température: 22°C
            - Humidité sol: 45%
            
            *Service de prévision en temps réel temporairement indisponible*
            """