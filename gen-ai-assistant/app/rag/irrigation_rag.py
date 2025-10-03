# Système RAG pour AgriBlue WaterFlue
# Adapté du code Google Colab - Retrieval-Augmented Generation

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
import spacy
import pickle
import json
from typing import List, Dict, Any, Tuple, Optional
import logging
import os

from knowledge.knowledge_base import IRRIGATION_KNOWLEDGE, load_knowledge_base

logger = logging.getLogger(__name__)


class IrrigationRAG:
    """Système RAG pour irrigation intelligente"""
    
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """
        Initialisation du système RAG
        
        Args:
            model_name: Modèle sentence-transformers à utiliser
        """
        
        # Modèle d'embeddings (multilingue français/anglais)
        self.embedding_model = SentenceTransformer(model_name)
        self.embedding_dim = self.embedding_model.get_sentence_embedding_dimension()
        
        # Index FAISS pour recherche sémantique
        self.index = None
        self.documents = []
        self.metadata = []
        
        # spaCy pour preprocessing français
        try:
            self.nlp = spacy.load("fr_core_news_sm")
        except OSError:
            logger.warning("Modèle spaCy français non trouvé, utilisation modèle de base")
            self.nlp = None
        
        # Paramètres recherche
        self.top_k = 3  # Nombre de documents pertinents à récupérer
        self.similarity_threshold = 0.3  # Seuil de similarité minimum
        
        logger.info(f"🔍 RAG initialisé avec {model_name}")
        logger.info(f"📊 Dimension embeddings : {self.embedding_dim}")

    def preprocess_text(self, text: str) -> str:
        """
        Preprocessing du texte français
        
        Args:
            text: Texte brut
            
        Returns:
            Texte preprocessé
        """
        
        if self.nlp is None:
            return text.lower().strip()
        
        # Processing spaCy
        doc = self.nlp(text)
        
        # Suppression stopwords, ponctuation, espaces
        tokens = [
            token.lemma_.lower() 
            for token in doc 
            if not token.is_stop 
            and not token.is_punct 
            and not token.is_space
            and len(token.text) > 2
        ]
        
        return " ".join(tokens)

    def load_knowledge_base(self, knowledge_file: str = "knowledge_base.json") -> None:
        """
        Charge la base de connaissances et crée les embeddings
        
        Args:
            knowledge_file: Fichier JSON de la base de connaissances
        """
        
        logger.info("📚 Chargement base de connaissances...")
        
        # Chargement documents
        if os.path.exists(knowledge_file):
            self.documents = load_knowledge_base(knowledge_file)
        else:
            # Utiliser base par défaut
            self.documents = IRRIGATION_KNOWLEDGE
            # Sauvegarder pour la prochaine fois
            with open(knowledge_file, 'w', encoding='utf-8') as f:
                json.dump(self.documents, f, ensure_ascii=False, indent=2)
        
        # Préparation textes pour embeddings
        texts_to_embed = []
        self.metadata = []
        
        for doc in self.documents:
            # Combiner titre + contenu pour embedding plus riche
            full_text = f"{doc['title']} {doc['content']}"
            
            # Preprocessing optionnel
            processed_text = self.preprocess_text(full_text)
            texts_to_embed.append(processed_text)
            
            # Métadonnées pour récupération
            self.metadata.append({
                'id': doc['id'],
                'title': doc['title'],
                'category': doc['category'],
                'keywords': doc['keywords'],
                'original_content': doc['content']
            })
        
        # Création embeddings
        logger.info("🧠 Génération embeddings...")
        embeddings = self.embedding_model.encode(
            texts_to_embed,
            convert_to_numpy=True,
            show_progress_bar=True
        )
        
        # Index FAISS (recherche par similarité cosinus)
        logger.info("🔍 Construction index FAISS...")
        self.index = faiss.IndexFlatIP(self.embedding_dim)  # Inner Product (cosinus)
        
        # Normalisation pour similarité cosinus
        faiss.normalize_L2(embeddings)
        self.index.add(embeddings)
        
        logger.info(f"✅ RAG prêt : {len(self.documents)} documents indexés")

    def search(self, query: str, top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Recherche sémantique dans la base de connaissances
        
        Args:
            query: Question/requête utilisateur
            top_k: Nombre de résultats (défaut : self.top_k)
            
        Returns:
            Liste des documents pertinents avec scores
        """
        
        if self.index is None:
            raise ValueError("Index FAISS non initialisé. Appeler load_knowledge_base() d'abord.")
        
        if top_k is None:
            top_k = self.top_k
        
        # Preprocessing query
        processed_query = self.preprocess_text(query)
        
        # Embedding query
        query_embedding = self.embedding_model.encode([processed_query])
        faiss.normalize_L2(query_embedding)
        
        # Recherche FAISS
        scores, indices = self.index.search(query_embedding, top_k)
        
        # Construction résultats
        results = []
        for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
            if score >= self.similarity_threshold:
                result = {
                    'rank': i + 1,
                    'score': float(score),
                    'document': self.metadata[idx],
                    'relevance': 'high' if score > 0.7 else 'medium' if score > 0.5 else 'low'
                }
                results.append(result)
        
        logger.info(f"🔍 Recherche '{query}' → {len(results)} résultats pertinents")
        
        return results

    def get_context_for_query(self, query: str, max_context_length: int = 2000) -> str:
        """
        Récupère le contexte pertinent pour une requête
        
        Args:
            query: Question utilisateur
            max_context_length: Longueur max du contexte (tokens)
            
        Returns:
            Contexte formaté pour le LLM
        """
        
        # Recherche documents pertinents
        relevant_docs = self.search(query, top_k=self.top_k)
        
        if not relevant_docs:
            return "Aucune information pertinente trouvée dans la base de connaissances."
        
        # Construction contexte
        context_parts = []
        current_length = 0
        
        for doc in relevant_docs:
            doc_info = doc['document']
            
            # Format : [TITRE] (catégorie) - score
            header = f"[{doc_info['title']}] ({doc_info['category']}) - Pertinence: {doc['relevance']}"
            content = doc_info['original_content'].strip()
            
            # Estimation longueur (approximative)
            section_length = len(header.split()) + len(content.split())
            
            if current_length + section_length > max_context_length:
                break
            
            context_parts.append(f"{header}\n{content}")
            current_length += section_length
        
        context = "\n\n" + "="*50 + "\n\n".join(context_parts)
        
        logger.info(f"📄 Contexte généré : {current_length} mots approximatifs")
        
        return context

    def save_index(self, index_path: str = "knowledge/faiss_index.bin", metadata_path: str = "knowledge/metadata.pkl") -> bool:
        """
        Sauvegarde l'index FAISS et métadonnées
        
        Args:
            index_path: Chemin index FAISS
            metadata_path: Chemin métadonnées
            
        Returns:
            True si succès
        """
        
        try:
            os.makedirs(os.path.dirname(index_path), exist_ok=True)
            
            # Sauvegarde index FAISS
            faiss.write_index(self.index, index_path)
            
            # Sauvegarde métadonnées
            with open(metadata_path, 'wb') as f:
                pickle.dump(self.metadata, f)
            
            logger.info(f"💾 Index RAG sauvegardé : {index_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erreur sauvegarde index : {e}")
            return False

    def load_index(self, index_path: str = "knowledge/faiss_index.bin", metadata_path: str = "knowledge/metadata.pkl") -> bool:
        """
        Charge l'index FAISS sauvegardé
        
        Args:
            index_path: Chemin index FAISS
            metadata_path: Chemin métadonnées
            
        Returns:
            True si succès
        """
        
        try:
            # Chargement index FAISS
            self.index = faiss.read_index(index_path)
            
            # Chargement métadonnées
            with open(metadata_path, 'rb') as f:
                self.metadata = pickle.load(f)
            
            logger.info(f"📥 Index RAG chargé : {len(self.metadata)} documents")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erreur chargement index : {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """Statistiques du système RAG"""
        
        categories = {}
        for meta in self.metadata:
            cat = meta['category']
            categories[cat] = categories.get(cat, 0) + 1
        
        return {
            'total_documents': len(self.metadata),
            'embedding_dimension': self.embedding_dim,
            'categories': categories,
            'index_loaded': self.index is not None,
            'similarity_threshold': self.similarity_threshold,
            'top_k': self.top_k
        }


# ============================================================================
# FONCTIONS UTILITAIRES
# ============================================================================

def initialize_rag_system(force_rebuild: bool = False) -> IrrigationRAG:
    """
    Initialise le système RAG complet
    
    Args:
        force_rebuild: Force la reconstruction de l'index
        
    Returns:
        Instance IrrigationRAG prête
    """
    
    logger.info("🚀 Initialisation système RAG...")
    
    # Création instance RAG
    rag = IrrigationRAG()
    
    # Chemins fichiers
    index_path = "knowledge/faiss_index.bin"
    metadata_path = "knowledge/metadata.pkl"
    knowledge_path = "knowledge/knowledge_base.json"
    
    # Tentative chargement index existant
    if not force_rebuild and os.path.exists(index_path) and os.path.exists(metadata_path):
        logger.info("📥 Chargement index existant...")
        if rag.load_index(index_path, metadata_path):
            logger.info("✅ Index RAG chargé avec succès")
            return rag
        else:
            logger.info("⚠️ Échec chargement, reconstruction nécessaire")
    
    # Construction nouvel index
    logger.info("🔧 Construction nouvel index RAG...")
    rag.load_knowledge_base(knowledge_path)
    
    # Sauvegarde pour prochaines fois
    rag.save_index(index_path, metadata_path)
    
    logger.info("✅ Système RAG initialisé et sauvegardé")
    
    return rag


def test_rag_system():
    """Test du système RAG"""
    
    print("🧪 Test du système RAG")
    print("="*50)
    
    # Initialisation
    rag = initialize_rag_system()
    
    # Questions test
    test_queries = [
        "Comment irriguer le maïs en floraison ?",
        "Quel est le meilleur pilotage pour sol argileux ?",
        "Réglementation irrigation à Poitiers",
        "Symptômes stress hydrique tomate",
        "Calcul dose irrigation"
    ]
    
    for query in test_queries:
        print(f"\n❓ Question : {query}")
        print("-" * 30)
        
        # Recherche
        results = rag.search(query, top_k=2)
        
        for result in results:
            doc = result['document'] 
            print(f"📄 {doc['title']} (score: {result['score']:.3f})")
            print(f"   Catégorie: {doc['category']}")
            print(f"   Extrait: {doc['original_content'][:100]}...")
        
        if not results:
            print("   Aucun résultat pertinent")


if __name__ == "__main__":
    # Configuration logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # Test complet
    test_rag_system()