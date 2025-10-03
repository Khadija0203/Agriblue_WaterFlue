"""
🌱 AgriBlue WaterFlow - Interface Streamlit
Interface utilisateur simple et interactive pour la gestion intelligente de l'irrigation
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
from PIL import Image
import io
import base64
import sys
import os

# Ajouter les dossiers au path
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'src', 'pages'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'src', 'services'))

try:
    from image_generator import get_realistic_image_url, DEMO_IMAGES_URLS
except ImportError:
    # Fallback si le module n'est pas disponible
    def get_realistic_image_url(image_type):
        return f"https://via.placeholder.com/400x300/4CAF50/FFFFFF?text={image_type}"

# Import des nouvelles pages AI
try:
    from ml_prediction import render_ml_prediction_page
    from ai_chatbot import render_chatbot_page
    from api_services import check_services_status, get_api_service
except ImportError as e:
    st.error(f"❌ Erreur d'import des modules AI : {e}")
    # Fallback functions
    def render_ml_prediction_page():
        st.error("❌ Module de prédiction ML non disponible")
    def render_chatbot_page():  
        st.error("❌ Module chatbot IA non disponible")
    def check_services_status():
        return {"API Gateway": False, "Predictive AI": False, "Gen AI": False}
    def get_api_service():
        class FakeApiService:
            def test_predictive_ai(self):
                return {"error": "Service API non disponible"}
        return FakeApiService()

# Configuration de la page
st.set_page_config(
    page_title="AgriBlue WaterFlow",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personnalisé avec les couleurs AgriBlue (vert et bleu)
st.markdown("""
<style>
    /* Variables CSS pour les couleurs AgriBlue */
    :root {
        --agriblue-green: #4CAF50;
        --agriblue-blue: #2196F3;
        --agriblue-light-green: #81C784;
        --agriblue-light-blue: #64B5F6;
        --agriblue-dark-green: #388E3C;
        --agriblue-dark-blue: #1976D2;
    }
    
    /* Header principal */
    .main-header {
        background: linear-gradient(135deg, var(--agriblue-green) 0%, var(--agriblue-blue) 100%);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    /* Cartes de fonctionnalités */
    .feature-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid var(--agriblue-green);
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        margin: 1rem 0;
        transition: transform 0.3s ease;
    }
    
    .feature-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
    }
    
    /* Métriques personnalisées */
    .metric-card {
        background: linear-gradient(135deg, var(--agriblue-light-green), var(--agriblue-light-blue));
        padding: 1rem;
        border-radius: 8px;
        color: white;
        text-align: center;
        margin: 0.5rem 0;
    }
    
    /* Sidebar styling */
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, var(--agriblue-light-green) 0%, var(--agriblue-light-blue) 100%);
    }
    
    /* Boutons personnalisés */
    .stButton > button {
        background: linear-gradient(135deg, var(--agriblue-green), var(--agriblue-blue));
        color: white;
        border: none;
        border-radius: 5px;
        padding: 0.5rem 1rem;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, var(--agriblue-dark-green), var(--agriblue-dark-blue));
        transform: scale(1.05);
    }
    
    /* Alertes personnalisées */
    .alert-success {
        background: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    
    .alert-warning {
        background: #fff3cd;
        border: 1px solid #ffeaa7;
        color: #856404;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    
    /* Animations */
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.7; }
        100% { opacity: 1; }
    }
    
    .pulse {
        animation: pulse 2s infinite;
    }
</style>
""", unsafe_allow_html=True)

# Configuration de l'API
API_BASE_URL = "http://localhost:8000/api/v1"

def get_api_data(endpoint):
    """Récupère les données de l'API"""
    try:
        response = requests.get(f"{API_BASE_URL}/{endpoint}", timeout=5)
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except:
        return None

def main():
    """Fonction principale de l'application"""
    
    # Header principal
    st.markdown("""
    <div class="main-header">
        <h1>🌱 AgriBlue WaterFlow</h1>
        <p>Votre assistant intelligent pour une irrigation de précision</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar pour la navigation
    with st.sidebar:
        # Logo AgriBlue
        st.markdown("""
        <div style="text-align: center; padding: 1rem;">
            <div style="background: linear-gradient(135deg, #4CAF50, #2196F3); 
                        color: white; padding: 1rem; border-radius: 10px; margin-bottom: 1rem;">
                <h2>🌱 AgriBlue</h2>
                <p>WaterFlow</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("### 🧭 Navigation")
        
        page = st.selectbox(
            "Choisir une page",
            [
                "Configuration Agriculteur",
                "Accueil",
                "Recommandations d'Irrigation",
                "Assistant IA Chatbot",
                "Tableau de Bord"
            ]
        )
    
    # Routage des pages
    if page == "Configuration Agriculteur":
        show_farmer_config_page()
    elif page == "Accueil":
        show_home_page()
    elif page == "Recommandations d'Irrigation":
        show_irrigation_page()
    elif page == "Assistant IA Chatbot":
        render_chatbot_page()
    elif page == "Tableau de Bord":
        show_dashboard_page()

def check_services_status():
    """Vérifie l'état des microservices"""
    services = {
        "API Gateway": False,
        "Data Collector": False,
        "Predictive AI": False,
        "Gen AI Assistant": False
    }
    
    # Test API Gateway
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        services["API Gateway"] = response.status_code == 200
    except:
        pass
    
    return services

def afficher_carte_localisation(ville):
    """Affiche une carte avec la localisation du champs ou message d'erreur"""
    
    # Dictionnaire des coordonnées des villes supportées
    coordonnees_villes = {
        "Poitiers": {"lat": 46.5802, "lon": 0.3404, "region": "Nouvelle-Aquitaine"},
        "Paris": {"lat": 48.8566, "lon": 2.3522, "region": "Île-de-France"},
        "Lyon": {"lat": 45.7640, "lon": 4.8357, "region": "Auvergne-Rhône-Alpes"},
        "Marseille": {"lat": 43.2965, "lon": 5.3698, "region": "Provence-Alpes-Côte d'Azur"},
        "Toulouse": {"lat": 43.6047, "lon": 1.4442, "region": "Occitanie"},
        "Nice": {"lat": 43.7102, "lon": 7.2620, "region": "Provence-Alpes-Côte d'Azur"},
        "Nantes": {"lat": 47.2184, "lon": -1.5536, "region": "Pays de la Loire"},
        "Montpellier": {"lat": 43.6110, "lon": 3.8767, "region": "Occitanie"},
        "Strasbourg": {"lat": 48.5734, "lon": 7.7521, "region": "Grand Est"},
        "Bordeaux": {"lat": 44.8378, "lon": -0.5792, "region": "Nouvelle-Aquitaine"},
        "Lille": {"lat": 50.6292, "lon": 3.0573, "region": "Hauts-de-France"},
        "Rennes": {"lat": 48.1173, "lon": -1.6778, "region": "Bretagne"},
        "Reims": {"lat": 49.2583, "lon": 4.0317, "region": "Grand Est"},
        "Tours": {"lat": 47.3941, "lon": 0.6848, "region": "Centre-Val de Loire"},
        "Amiens": {"lat": 49.8942, "lon": 2.2957, "region": "Hauts-de-France"}
    }
    
    st.markdown("---")
    st.markdown("### 🗺️ Localisation du Champs")
    
    if ville in coordonnees_villes:
        coord = coordonnees_villes[ville]
        
        # Affichage des informations de localisation
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📍 Ville", ville)
        with col2:
            st.metric("🗺️ Région", coord["region"])
        with col3:
            st.metric("🌐 Coordonnées", f"{coord['lat']:.2f}, {coord['lon']:.2f}")
        
        # Création de la carte réelle avec Streamlit
        st.markdown("### 🗺️ Localisation sur la Carte")
        
        # Données pour la carte
        map_data = pd.DataFrame({
            'lat': [coord['lat']],
            'lon': [coord['lon']]
        })
        
        # Affichage de la vraie carte géographique
        st.map(map_data, zoom=10)
        
        st.success(f"✅ Localisation trouvée: {ville}, {coord['region']}")
        
    else:
        # Localisation non supportée - afficher la France
        st.warning(f"⚠️ Localisation '{ville}' non prise en charge")
        
        # Coordonnées du centre de la France
        france_center = pd.DataFrame({
            'lat': [46.603354],  # Centre géographique de la France
            'lon': [1.888334]
        })
        
        st.markdown("### 🗺️ Carte Générale de la France")
        
        # Affichage de la carte de France avec zoom large
        st.map(france_center, zoom=5)
        
        st.info("📍 Localisation générale de la France affichée. Contactez-nous pour ajouter votre ville.")

def show_farmer_config_page():
    """Page de configuration des informations agriculteur"""
    
    st.markdown("## 👨‍🌾 Configuration de Votre Exploitation")
    st.markdown("Configurez vos informations agricoles pour des recommandations personnalisées")
    
    # Initialiser les données de session si nécessaire
    if "farmer_config" not in st.session_state:
        st.session_state.farmer_config = {
            "champs": [],
            "agriculteur_nom": "",
            "exploitation_nom": ""
        }
    
    # Informations générales de l'agriculteur
    st.markdown("---")
    st.markdown("### 📋 Informations Générales")
    
    col1, col2 = st.columns(2)
    
    with col1:
        agriculteur_nom = st.text_input(
            "Nom de l'agriculteur", 
            value=st.session_state.farmer_config.get("agriculteur_nom", ""),
            placeholder="Ex: Jean Dupont"
        )
        
    with col2:
        exploitation_nom = st.text_input(
            "Nom de l'exploitation", 
            value=st.session_state.farmer_config.get("exploitation_nom", ""),
            placeholder="Ex: Ferme des Champs Verts"
        )
    
    # Configuration des champs
    st.markdown("---")
    st.markdown("### 🌾 Configuration de Vos Champs")
    
    # Données de culture disponibles
    cultures_data = {
        "Maïs": {
            "stades": ["Semis", "Levée", "3-4 feuilles", "6-8 feuilles", "Montaison", "Floraison", "Grain laiteux", "Grain pâteux", "Maturité"],
            "duree_floraison": 14,
            "besoins_eau": {"Semis": 20, "Levée": 25, "3-4 feuilles": 30, "6-8 feuilles": 35, "Montaison": 40, "Floraison": 50, "Grain laiteux": 45, "Grain pâteux": 35, "Maturité": 20}
        },
        "Tomate": {
            "stades": ["Semis", "Repiquage", "Croissance végétative", "Première floraison", "Nouaison", "Grossissement fruits", "Début récolte", "Pleine récolte"],
            "duree_floraison": 21,
            "besoins_eau": {"Semis": 15, "Repiquage": 25, "Croissance végétative": 35, "Première floraison": 45, "Nouaison": 50, "Grossissement fruits": 55, "Début récolte": 50, "Pleine récolte": 45}
        },
        "Blé": {
            "stades": ["Semis", "Levée", "Tallage", "Montaison", "Épiaison", "Floraison", "Grain laiteux", "Grain pâteux", "Maturité"],
            "duree_floraison": 10,
            "besoins_eau": {"Semis": 15, "Levée": 20, "Tallage": 25, "Montaison": 35, "Épiaison": 40, "Floraison": 45, "Grain laiteux": 40, "Grain pâteux": 30, "Maturité": 15}
        },
        "Tournesol": {
            "stades": ["Semis", "Levée", "4-6 feuilles", "Bouton floral", "Floraison", "Remplissage graines", "Maturité"],
            "duree_floraison": 12,
            "besoins_eau": {"Semis": 20, "Levée": 25, "4-6 feuilles": 30, "Bouton floral": 35, "Floraison": 45, "Remplissage graines": 40, "Maturité": 20}
        }
    }
    
    # Interface d'ajout de champs
    with st.expander("➕ Ajouter un nouveau champs", expanded=len(st.session_state.farmer_config["champs"]) == 0):
        col1, col2 = st.columns(2)
        
        with col1:
            nom_champs = st.text_input("Nom du champs", placeholder="Ex: Champs A12")
            
            # Liste des villes disponibles
            villes_disponibles = [
                "Poitiers", "Paris", "Lyon", "Marseille", "Toulouse", 
                "Nice", "Nantes", "Montpellier", "Strasbourg", "Bordeaux",
                "Lille", "Rennes", "Reims", "Tours", "Amiens"
            ]
            localisation = st.selectbox("Localisation du champs", villes_disponibles, index=0)
            
            culture = st.selectbox("Type de culture", list(cultures_data.keys()))
            superficie = st.number_input("Superficie (hectares)", min_value=0.1, max_value=1000.0, value=1.0, step=0.1)
            
        with col2:
            if culture:
                stade = st.selectbox("Stade actuel", cultures_data[culture]["stades"])
                
                if "floraison" in stade.lower():
                    jours_floraison = st.number_input(
                        f"Jours depuis le début de floraison (sur {cultures_data[culture]['duree_floraison']} jours total)",
                        min_value=1,
                        max_value=cultures_data[culture]["duree_floraison"],
                        value=1
                    )
                else:
                    jours_floraison = 0
                    st.info(f"⏳ La floraison interviendra au stade '{[s for s in cultures_data[culture]['stades'] if 'floraison' in s.lower()][0] if any('floraison' in s.lower() for s in cultures_data[culture]['stades']) else 'Floraison'}'")
            
            date_semis = st.date_input("Date de semis", value=datetime.now() - timedelta(days=30))
        
        # Informations complémentaires
        col3, col4 = st.columns(2)
        with col3:
            type_sol = st.selectbox("Type de sol", ["Argileux", "Limoneux", "Sableux", "Argilo-limoneux", "Limono-sableux"])
            irrigation_type = st.selectbox("Type d'irrigation", ["Aspersion", "Goutte-à-goutte", "Gravitaire", "Pivot", "Rampe"])
        
        # Informations simplifiées (Pente et Exposition supprimées)
        
        if st.button("➕ Ajouter ce champs", type="primary"):
            if nom_champs:
                nouveau_champs = {
                    "nom": nom_champs,
                    "localisation": localisation,
                    "culture": culture,
                    "stade": stade,
                    "superficie": superficie,
                    "jours_floraison": jours_floraison,
                    "date_semis": date_semis.strftime("%Y-%m-%d"),
                    "type_sol": type_sol,
                    "irrigation_type": irrigation_type,
                    "besoins_eau_estimés": cultures_data[culture]["besoins_eau"].get(stade, 30)
                }
                st.session_state.farmer_config["champs"].append(nouveau_champs)
                st.session_state.farmer_config["agriculteur_nom"] = agriculteur_nom
                st.session_state.farmer_config["exploitation_nom"] = exploitation_nom
                st.success(f"✅ Champs '{nom_champs}' ajouté avec succès à {localisation}!")
                
                # Affichage de la carte de localisation
                afficher_carte_localisation(localisation)
                
                st.rerun()
            else:
                st.error("⚠️ Veuillez saisir un nom de champs")
    
    # Affichage des champs configurés
    if st.session_state.farmer_config["champs"]:
        st.markdown("---")
        st.markdown("### 📊 Vos Champs Configurés")
        
        for i, champs in enumerate(st.session_state.farmer_config["champs"]):
            with st.expander(f"🌾 {champs['nom']} - {champs['culture']} ({champs['superficie']} ha)", expanded=False):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric("Culture", champs['culture'])
                    st.metric("Stade actuel", champs['stade'])
                    st.metric("Superficie", f"{champs['superficie']} ha")
                    st.metric("Type de sol", champs['type_sol'])
                
                with col2:
                    st.metric("Irrigation", champs['irrigation_type'])
                    st.metric("Date de semis", champs['date_semis'])
                    st.metric("Besoins estimés", f"{champs['besoins_eau_estimés']} L/m²")
                    if champs['jours_floraison'] > 0:
                        st.metric("Jours floraison", f"{champs['jours_floraison']} jours")
                
                if st.button(f"🗑️ Supprimer {champs['nom']}", key=f"delete_{i}"):
                    st.session_state.farmer_config["champs"].pop(i)
                    st.success(f"Champs '{champs['nom']}' supprimé")
                    st.rerun()
        
        # Résumé de l'exploitation
        st.markdown("---")
        st.markdown("### 📈 Résumé de Votre Exploitation")
        
        total_superficie = sum(c['superficie'] for c in st.session_state.farmer_config["champs"])
        cultures_count = {}
        for c in st.session_state.farmer_config["champs"]:
            cultures_count[c['culture']] = cultures_count.get(c['culture'], 0) + c['superficie']
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("📏 Superficie Totale", f"{total_superficie:.1f} ha")
        
        with col2:
            st.metric("🌾 Nombre de Champs", len(st.session_state.farmer_config["champs"]))
        
        with col3:
            st.metric("🌱 Types de Cultures", len(cultures_count))
        
        with col4:
            besoins_totaux = sum(c['besoins_eau_estimés'] * c['superficie'] * 10000 for c in st.session_state.farmer_config["champs"])
            st.metric("💧 Besoins Estimés", f"{besoins_totaux/1000:.0f} m³")
        
        # Graphique répartition des cultures
        if len(cultures_count) > 1:
            st.markdown("#### 🥧 Répartition des Cultures")
            fig = px.pie(
                values=list(cultures_count.values()),
                names=list(cultures_count.keys()),
                color_discrete_sequence=["#4CAF50", "#2196F3", "#FF9800", "#9C27B0", "#F44336"]
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        # Bouton de sauvegarde
        if st.button("💾 Sauvegarder la Configuration", type="primary"):
            st.success("✅ Configuration sauvegardée avec succès!")
            st.info("👉 Vous pouvez maintenant accéder aux autres pages pour des recommandations personnalisées")
            
            # Afficher un aperçu JSON pour debug (optionnel)
            if st.checkbox("🔧 Afficher les données JSON (debug)"):
                st.json(st.session_state.farmer_config)
    
    else:
        # Image d'illustration
        st.image("https://images.unsplash.com/photo-1500651230702-0e2d8a49d4ad?w=800&h=400&fit=crop&q=80", 
                caption="Configurez vos champs pour des recommandations personnalisées")

def show_home_page():
    """Page d'accueil"""
    
    # Vérifier si l'agriculteur a configuré ses parcelles
    if "farmer_config" not in st.session_state or not st.session_state.farmer_config.get("parcelles"):
        st.warning("⚠️ Veuillez d'abord configurer vos parcelles dans la page 'Configuration Agriculteur'")
        st.markdown("👈 Utilisez le menu à gauche pour accéder à la configuration")
        
        # Image d'illustration
        st.image("https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?w=800&h=300&fit=crop&q=80", 
                caption="Bienvenue sur AgriBlue WaterFlow - Configurez d'abord vos champs")
        return
    
    # Récupérer les données de configuration
    config = st.session_state.farmer_config
    champs = config.get("champs", [])
    nom_agriculteur = config.get("agriculteur_nom", "Agriculteur")
    nom_exploitation = config.get("exploitation_nom", "Votre exploitation")
    
    # Header personnalisé
    st.markdown(f"""
    <div class="main-header">
        <h1>🌱 Bonjour {nom_agriculteur} !</h1>
        <p>Tableau de bord de {nom_exploitation}</p>
        <p style="font-size: 0.9em; opacity: 0.9;">
            {len(champs)} champs • {sum(c['superficie'] for c in champs):.1f} hectares
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Métriques principales basées sur les vraies données
    total_superficie = sum(c['superficie'] for c in champs)
    besoins_totaux = sum(c['besoins_eau_estimés'] * c['superficie'] * 10000 for c in champs) / 1000  # en m³
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <h3>🌱 Champs</h3>
            <h2>{len(champs)}</h2>
            <p>Surveillées</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <h3> Superficie</h3>
            <h2>{total_superficie:.1f} ha</h2>
            <p>Total exploitation</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <h3> Besoins</h3>
            <h2>{besoins_totaux:.0f} m³</h2>
            <p>Estimés/semaine</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <h3> Économies</h3>
            <h2>25%</h2>
            <p>Prévues</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # État des champs
    st.markdown("## 🌾 État de Vos Champs")
    
    for champ in champs:
        with st.expander(f"📍 {champ['nom']} - {champ['culture']}", expanded=False):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Superficie", f"{champ['superficie']} ha")
                st.metric("Stade actuel", champ['stade'])
                
            with col2:
                st.metric("Type de sol", champ['type_sol'])
                besoin = champ['besoins_eau_estimés']
                if besoin > 40:
                    st.metric("Besoin en eau", f"{besoin} L/m²", delta="Élevé", delta_color="normal")
                elif besoin > 25:
                    st.metric("Besoin en eau", f"{besoin} L/m²", delta="Moyen", delta_color="normal")
                else:
                    st.metric("Besoin en eau", f"{besoin} L/m²", delta="Faible", delta_color="inverse")
                    
            with col3:
                st.metric("Irrigation", champ['irrigation_type'])
                
                # Calcul des jours depuis semis
                date_semis = datetime.strptime(champ['date_semis'], "%Y-%m-%d")
                jours_depuis_semis = (datetime.now() - date_semis).days
                st.metric("Jours depuis semis", f"{jours_depuis_semis} jours")
    
    # Section principales fonctionnalités
    st.markdown("---")
    st.markdown("## 🚀 Fonctionnalités Principales")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div class="feature-card">
            <h3>🛰️ Analyse Satellite</h3>
            <p>Surveillance en temps réel de vos champs grâce aux données satellite Copernicus. 
            Détection automatique du stress hydrique et des anomalies.</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Voir les données satellite", key="satellite"):
            st.switch_page("satellite")
    
    with col2:
        st.markdown("""
        <div class="feature-card">
            <h3>🤖 Prédictions IA</h3>
            <p>Algorithmes d'apprentissage automatique pour prédire les besoins en eau de vos cultures 
            avec une précision inégalée.</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Voir les prédictions", key="predictions"):
            st.switch_page("predictions")
    
    col3, col4 = st.columns(2)
    
    with col3:
        st.markdown("""
        <div class="feature-card">
            <h3>💧 Recommandations</h3>
            <p>Conseils personnalisés d'irrigation basés sur l'analyse de vos champs, 
            la météo et les prédictions IA.</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Voir les recommandations", key="recommendations"):
            st.switch_page("irrigation")
    
    with col4:
        st.markdown("""
        <div class="feature-card">
            <h3>💬 Assistant IA</h3>
            <p>Posez vos questions en langage naturel et obtenez des réponses expertes 
            sur l'irrigation et l'agronomie.</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Parler à l'assistant", key="chatbot"):
            st.switch_page("chatbot")
    
    # Section actualités/alertes
    st.markdown("---")
    
    # Image d'illustration agricole
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.image("https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?w=800&h=300&fit=crop&q=80", 
                caption="Agriculture intelligente avec AgriBlue WaterFlow")
    
    st.markdown("## 🔔 Alertes & Notifications")
    
    # Simulation d'alertes
    st.markdown("""
    <div class="alert-warning">
        <strong>⚠️ Alerte Météo:</strong> Forte chaleur prévue cette semaine. 
        Vérifiez vos systèmes d'irrigation.
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div class="alert-success">
        <strong>✅ Irrigation Optimisée:</strong> Parcelle A12 - Économie de 150L aujourd'hui grâce aux recommandations IA.
    </div>
    """, unsafe_allow_html=True)

def show_satellite_page():
    """Page des données satellite"""
    st.markdown("## 🛰️ Données Satellite - Analyse de Vos Champs")
    
    # Sélection de la parcelle
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("### 📍 Sélectionner une Parcelle")
        parcelle = st.selectbox(
            "Choisir une parcelle",
            ["Parcelle A12 - Blé", "Parcelle B05 - Maïs", "Parcelle C03 - Tournesol"]
        )
        
        date_analyse = st.date_input("Date d'analyse", datetime.now())
        
        if st.button("🔍 Analyser"):
            st.success("Analyse en cours...")
            time.sleep(2)
            st.success("✅ Analyse terminée!")
    
    with col2:
        st.markdown("### 🗺️ Carte du Champs")
        # Image satellite réaliste
        st.image("https://images.unsplash.com/photo-1446776877081-d282a0f896e2?w=600&h=400&fit=crop&q=80", 
                caption="Vue satellite de la parcelle sélectionnée - Analyse NDVI en temps réel")
        
        # Ajouter une légende colorée
        st.markdown("""
        **Légende de l'analyse :**
        - 🟢 **Vert foncé** : Végétation saine (NDVI > 0.7)
        - 🟡 **Jaune** : Stress modéré (NDVI 0.4-0.7)  
        - 🔴 **Rouge** : Stress sévère (NDVI < 0.4)
        """)
    
    # Métriques satellite
    st.markdown("---")
    st.markdown("### 📊 Indices de Végétation")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("NDVI Moyen", "0.75", "0.05")
    with col2:
        st.metric("Stress Hydrique", "Faible", "-2%")
    with col3:
        st.metric("Couverture Végétale", "85%", "3%")
    with col4:
        st.metric("Zones d'Alerte", "2", "-1")

def show_weather_page():
    """Page météo et prédictions"""
    st.markdown("## 🌦️ Météo & Prédictions")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🌡️ Conditions Actuelles")
        
        # Simulation de données météo
        weather_data = {
            "Température": "24°C",
            "Humidité": "65%",
            "Vent": "12 km/h",
            "Précipitations": "0 mm"
        }
        
        for key, value in weather_data.items():
            st.metric(key, value)
    


def show_irrigation_page():
    """Page des recommandations d'irrigation avec prédictions IA"""
    st.markdown("## 💧 Recommandations d'Irrigation Intelligentes")
    st.markdown("*Prédictions basées sur l'IA et les données environnementales temps réel*")
    
    # Contrôles
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.markdown("📍 **Localisation :** Poitiers")
    
    with col2:
        culture_selectionnee = st.selectbox("🌱 Culture", ["Tomate", "Maïs"], index=0)
    
    with col3:
        if st.button("🔄 Actualiser Prédictions", type="primary"):
            st.rerun()
    
    # Récupération des prédictions AI
    st.markdown("---")
    with st.spinner("🤖 Génération des prédictions IA..."):
        prediction_data = get_irrigation_predictions(culture_selectionnee)
    
    if prediction_data.get("error"):
        st.error(f"❌ Erreur lors de la récupération des prédictions : {prediction_data['error']}")
        st.info("Vérifiez que l'API Gateway et le service Predictive AI sont démarrés.")
        return
    
    # Affichage des prédictions
    display_irrigation_predictions(prediction_data, culture_selectionnee)


def get_irrigation_predictions(culture):
    """Récupère les prédictions d'irrigation avec les données réelles depuis l'API"""
    try:
        # Utilisation du service API avec les données réelles
        api_service = get_api_service()
        
        # Appel à l'endpoint approprié selon la culture sélectionnée
        if culture.lower() == "tomate":
            result = api_service.predict_with_real_data_tomato()
        else:
            # Par défaut (Maïs ou autres)
            result = api_service.predict_with_real_data()
        
        # Récupération des données environnementales complètes (incluant réglementations)
        try:
            env_data = api_service.get_latest_data(location="Poitiers")
            if env_data.get("status") == "success":
                result["environmental_data"] = env_data["data"]
        except Exception as e:
            # Si erreur, on continue sans les données environnementales
            result["environmental_data"] = None
        
        if result.get("status") == "success":
            return result
        else:
            return {"error": result.get("message", "Erreur lors de la prédiction avec données réelles")}
            
    except Exception as e:
        return {"error": f"Erreur lors de la récupération des prédictions : {str(e)}"}


def display_irrigation_predictions(prediction_data, culture):
    """Affiche les résultats de prédiction d'irrigation avec données réelles"""
    
    # Extraction des données réelles utilisées
    real_data = prediction_data.get("real_data_used", {})
    ai_prediction = prediction_data.get("ai_prediction", {})
    recommendation = prediction_data.get("recommendation", "")
    
    # Extraction des valeurs de prédiction
    irrigation_mm = ai_prediction.get("irrigation_mm", 0)
    confidence = ai_prediction.get("confidence", 0) * 100  # Convertir en pourcentage
    interpretation = ai_prediction.get("interpretation", "")
    
    # Résultat principal
    st.markdown("## 🎯 Recommandation IA avec Données Réelles")
    st.markdown(f"*Basé sur les conditions actuelles de Poitiers - {real_data.get('timestamp', 'N/A')[:16]}*")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if irrigation_mm > 1:
            st.success("💧 **Irrigation Recommandée**")
        elif irrigation_mm > 0:
            st.info("💧 **Irrigation Légère**") 
        else:
            st.success("🌱 **Pas d'irrigation nécessaire**")
    
    with col2:
        st.metric(
            label="💧 Quantité d'eau",
            value=f"{irrigation_mm:.1f} mm",
            help="Quantité d'eau recommandée par l'IA"
        )
    
    with col3:
        st.metric(
            label="🎯 Confiance IA",
            value=f"{confidence:.1f}%",
            help="Niveau de confiance du modèle prédictif"
        )
    
    # Interprétation de l'IA
    if interpretation:
        st.info(f"🧠 **Analyse IA :** {interpretation}")
    

    
    # Affichage des réglementations - NOUVEAUTÉ AgriBlue
    st.markdown("---")
    st.markdown("### 📋 Conformité Réglementaire - Nouveauté AgriBlue")
    
    # Récupération des données de réglementation
    env_data = prediction_data.get("environmental_data")
    if env_data and "regulation" in env_data:
        regulation = env_data["regulation"]
        
        col_reg1, col_reg2, col_reg3 = st.columns(3)
        
        with col_reg1:
            if regulation.get("irrigation_allowed", True):
                st.success("✅ **Irrigation Autorisée**")
            else:
                st.error("🚫 **Irrigation Interdite**")
        
        with col_reg2:
            restriction_level = regulation.get("restriction_level", "none")
            if restriction_level == "none":
                st.info("🟢 **Aucune Restriction**")
            else:
                st.warning(f"🟡 **Niveau: {restriction_level.title()}**")
        
        with col_reg3:
            st.metric(
                label="📍 Département",
                value="86 - Vienne",
                help="Réglementation locale appliquée"
            )
        
        # Résumé réglementaire
        summary = regulation.get("summary", "Aucune information disponible")
        if restriction_level == "none":
            st.success(f"🏛️ **Réglementation:** {summary}")
        else:
            st.warning(f"⚠️ **Restriction Active:** {summary}")
        
        # Recommandations réglementaires
        st.markdown("#### 🎯 Recommandations Conformité")
        if restriction_level == "none":
            st.markdown("""
            - ✅ **Irrigation libre** selon les besoins des cultures
            - 💡 **Bonnes pratiques** : Privilégier l'irrigation matinale (6h-8h)
            - 📊 **Suivi recommandé** : Surveiller l'évolution des restrictions
            - 🌱 **AgriBlue avantage** : Suivi automatique des changements réglementaires
            """)
        else:
            st.markdown("""
            - ⚠️ **Respecter les horaires** d'irrigation autorisés
            - 💧 **Privilégier le goutte-à-goutte** et techniques économes
            - 📋 **Tenir un registre** des volumes utilisés
            - 🚨 **AgriBlue alerte** : Notification automatique des nouvelles restrictions
            """)
    else:
        st.info("📋 Données réglementaires en cours de récupération...")
    
    # Détails de la recommandation
    st.markdown("---")
    st.markdown("### Plan d'Irrigation Détaillé")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 💧 Détails Techniques")
        
        # Calculs pour l'irrigation
        superficie_ha = 2.5  # Exemple
        superficie_m2 = superficie_ha * 10000
        volume_total = irrigation_mm * superficie_m2 / 1000  # en m³
        duree_minutes = volume_total * 0.8  # Estimation durée
        
        st.markdown(f"""
        **Culture analysée:** {culture}  
        **Superficie:** {superficie_ha} hectares  
        **Volume total requis:** {volume_total:.0f} m³  
        **Durée d'irrigation:** {duree_minutes:.0f} minutes  
        **Heure optimale:** 06h30 - 08h00 (matin)  
        **Fréquence recommandée:** {"Quotidienne" if irrigation_mm > 1 else "Tous les 3-4 jours"}  
        """)
        
        # Justification IA
        st.markdown("#### 🧠 Justification de l'IA")
        if interpretation:
            st.info(f"🧠 **Analyse IA détaillée :** {interpretation}")
        elif irrigation_mm > 1:
            st.info(f"L'IA recommande une irrigation de {irrigation_mm:.1f}mm basée sur l'analyse des conditions réelles : température {real_data.get('temperature', 0):.1f}°C, humidité sol {real_data.get('humidite_sol', 0):.0f}%, humidité air {real_data.get('humidite_air', 0):.0f}%.")
        else:
            st.info(f"L'IA considère que les conditions actuelles sont suffisantes. Conditions analysées : température {real_data.get('temperature', 0):.1f}°C, humidité sol {real_data.get('humidite_sol', 0):.0f}%.")
    
    with col2:
        st.markdown("#### 📊 Analyse Comparative")
        
        # Graphique de comparaison
        methodes_data = {
            "Méthode": ["Irrigation Traditionnelle", "Prédiction IA AgriBlue"],
            "Consommation (m³)": [volume_total * 1.35, volume_total],
            "Coût (€)": [volume_total * 1.35 * 1.5, volume_total * 1.5],
            "Efficacité (%)": [75, 96]
        }
        
        fig = px.bar(
            methodes_data, 
            x="Méthode", 
            y="Consommation (m³)",
            color="Méthode",
            color_discrete_map={"Irrigation Traditionnelle": "#FF6B6B", "Prédiction IA AgriBlue": "#4CAF50"},
            text="Coût (€)"
        )
        fig.update_traces(texttemplate='%{text:.0f}€', textposition='outside')
        fig.update_layout(height=400, title="Comparaison des Méthodes d'Irrigation")
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Métriques d'économies
        economie_volume = volume_total * 0.35
        economie_cout = economie_volume * 1.5
        
        st.metric("💧 Eau économisée", f"{economie_volume:.0f} m³")
        st.metric("💰 Coût économisé", f"{economie_cout:.0f} €")
        st.metric("🌱 Gain efficacité", "21%")
    

    

    
    # Actions recommandées
    st.markdown("---")
    st.markdown("### ⚡ Actions Recommandées")
    
    if irrigation_mm > 1:
        st.success(f"""
        **🚀 Plan d'Action Immédiat :**
        1. **Démarrer l'irrigation** dès demain matin (06h30)
        2. **Durée recommandée :** {duree_minutes:.0f} minutes
        3. **Quantité recommandée :** {irrigation_mm:.1f}mm
        4. **Vérifier l'humidité** du sol après irrigation
        5. **Surveiller** les prévisions météo des prochains jours
        """)
    elif irrigation_mm > 0:
        st.info(f"""
        **💧 Irrigation Légère Recommandée :**
        1. **Irrigation modérée** de {irrigation_mm:.1f}mm conseillée
        2. **Surveiller** l'évolution dans les prochaines heures
        3. **Ajuster** selon l'évolution météorologique
        """)
    else:
        st.success("""
        **🌱 Conditions Optimales :**
        1. **Pas d'irrigation** nécessaire actuellement
        2. **Surveiller** l'évolution de l'humidité du sol
        3. **Vérifier** les prédictions dans 24-48h
        4. **Ajuster** selon les conditions météo
        """)

def show_chatbot_page():
    """Page de l'assistant IA conversationnel"""
    st.markdown("## 🤖 Assistant IA - Posez Vos Questions")
    
    # Historique de conversation
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Bonjour! Je suis votre assistant AgriBlue. Comment puis-je vous aider avec votre irrigation aujourd'hui? 🌱"}
        ]
    
    # Affichage des messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Saisie utilisateur
    if prompt := st.chat_input("Posez votre question sur l'irrigation..."):
        # Ajouter le message utilisateur
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Simulation de réponse IA
        with st.chat_message("assistant"):
            response = generate_ai_response(prompt)
            st.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})

def generate_ai_response(prompt):
    """Génère une réponse de l'assistant IA (simulation)"""
    # Simulation d'une réponse intelligente
    responses = {
        "irrigation": "Pour optimiser votre irrigation, je recommande d'analyser d'abord l'humidité du sol. Basé sur vos données satellite, la parcelle A12 nécessite 25L/m² demain matin.",
        "économie": "Avec AgriBlue, vous pouvez économiser jusqu'à 35% d'eau grâce à nos prédictions précises. Cela représente environ 150€ d'économies par mois.",
        "météo": "Les prévisions indiquent une période sèche de 5 jours. Je recommande d'augmenter l'irrigation de 20% pour vos cultures sensibles.",
        "default": "Je comprends votre question sur l'irrigation. Basé sur l'analyse de vos parcelles et les données météo, voici mes recommandations personnalisées..."
    }
    
    prompt_lower = prompt.lower()
    
    if any(word in prompt_lower for word in ["irrigation", "arroser", "eau"]):
        return responses["irrigation"]
    elif any(word in prompt_lower for word in ["économie", "coût", "argent"]):
        return responses["économie"]
    elif any(word in prompt_lower for word in ["météo", "pluie", "température"]):
        return responses["météo"]
    else:
        return responses["default"]

def show_dashboard_page():
    """Tableau de bord principal avec onglets"""
    st.markdown("## 📊 Tableau de Bord")
    
    # Onglets pour organiser le contenu
    tab1, tab2 = st.tabs(["📊 Vue d'Ensemble", "📈 Historique & Suivi"])
    
    with tab1:
        st.markdown("### Vue d'Ensemble - Temps Réel")
        
        # KPIs principaux
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("💧 Consommation Totale", "1,250 L", "-15%")
            st.metric("💰 Coûts du Mois", "375 €", "-12%")
        
        with col2:
            st.metric("🌱 Champs Actifs", "12", "+2")
            st.metric("📈 Rendement Moyen", "95%", "+8%")
        
        with col3:
            st.metric("⚠️ Alertes", "3", "-2")
            st.metric("🎯 Efficacité IA", "98%", "+1%")
        
        # Graphiques de suivi
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### 📈 Évolution de la Consommation")
            
            # Données de consommation
            dates = pd.date_range(start="2025-09-01", end="2025-10-01", freq='D')
            consommation = [350 + i*2 + (i%7)*50 for i in range(len(dates))]
            
            fig = px.line(
                x=dates, 
                y=consommation,
                title="Consommation d'eau quotidienne (L)",
                color_discrete_sequence=["#4CAF50"]
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("#### 🎯 Répartition par Culture")
            
            cultures_data = {
                "Culture": ["Blé", "Maïs", "Tournesol", "Colza"],
                "Consommation": [35, 30, 20, 15]
            }
            
            fig = px.pie(
                cultures_data,
                values="Consommation",
                names="Culture",
                color_discrete_sequence=["#4CAF50", "#2196F3", "#81C784", "#64B5F6"]
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.markdown("### Historique & Suivi des Performances")
        
        # Filtres
        col1, col2, col3 = st.columns(3)
        
        with col1:
            date_debut = st.date_input("Date de début", datetime.now() - timedelta(days=30))
        with col2:
            date_fin = st.date_input("Date de fin", datetime.now())
        with col3:
            champs_filter = st.selectbox("Filtrer par champs", ["Tous", "A12", "B05", "C03"])
        
        # Tableau d'historique
        st.markdown("#### 📋 Historique des Irrigations")
        
        historique_data = [
            {"Date": "2025-10-01", "Champs": "A12", "Quantité (L)": 250, "Efficacité": "98%", "Économie": "25L"},
            {"Date": "2025-09-30", "Champs": "B05", "Quantité (L)": 180, "Efficacité": "95%", "Économie": "18L"},
            {"Date": "2025-09-29", "Champs": "C03", "Quantité (L)": 120, "Efficacité": "97%", "Économie": "12L"},
            {"Date": "2025-09-28", "Champs": "A12", "Quantité (L)": 230, "Efficacité": "96%", "Économie": "23L"}
        ]
        
        df_historique = pd.DataFrame(historique_data)
        st.dataframe(df_historique, use_container_width=True)
        
        # Analyses de performance
        st.markdown("---")
        st.markdown("#### 📊 Analyses de Performance")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("##### 💧 Évolution des Économies")
            
            # Graphique des économies
            dates_eco = pd.date_range(start="2025-09-01", periods=30, freq='D')
            economies = [10 + i*0.5 + (i%5)*3 for i in range(30)]
            
            fig = px.area(
                x=dates_eco,
                y=economies,
                title="Économies d'eau quotidiennes (L)",
                color_discrete_sequence=["#4CAF50"]
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("##### 🎯 Précision des Prédictions")
            
            # Graphique de précision
            precision_data = {
                "Semaine": ["S1", "S2", "S3", "S4"],
                "Précision (%)": [92, 95, 97, 98]
            }
            
            fig = px.bar(
                precision_data,
                x="Semaine",
                y="Précision (%)",
                color_discrete_sequence=["#2196F3"]
            )
            
            st.plotly_chart(fig, use_container_width=True)


if __name__ == "__main__":
    main()