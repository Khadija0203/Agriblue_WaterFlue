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
    from api_services import check_services_status
except ImportError as e:
    st.error(f"❌ Erreur d'import des modules AI : {e}")
    # Fallback functions
    def render_ml_prediction_page():
        st.error("❌ Module de prédiction ML non disponible")
    def render_chatbot_page():  
        st.error("❌ Module chatbot IA non disponible")
    def check_services_status():
        return {"API Gateway": False, "Predictive AI": False, "Gen AI": False}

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
                "👨‍🌾 Configuration Agriculteur",
                "🏠 Accueil",
                "🛰️ Données Satellite",
                "🌦️ Météo & Prédictions", 
                "💧 Recommandations d'Irrigation",
                "🤖 Prédiction ML",
                "💬 Assistant IA Chatbot",
                "📊 Tableau de Bord",
                "📈 Historique & Suivi"
            ]
        )
        
        st.markdown("---")
        st.markdown("### ⚡ État des Services")
        
        # Vérification de l'état des services
        services_status = check_services_status()
        for service, status in services_status.items():
            if status:
                st.success(f"✅ {service}")
            else:
                st.error(f"❌ {service}")
    
    # Routage des pages
    if page == "👨‍🌾 Configuration Agriculteur":
        show_farmer_config_page()
    elif page == "🏠 Accueil":
        show_home_page()
    elif page == "🛰️ Données Satellite":
        show_satellite_page()
    elif page == "🌦️ Météo & Prédictions":
        show_weather_page()
    elif page == "💧 Recommandations d'Irrigation":
        show_irrigation_page()
    elif page == "🤖 Prédiction ML":
        render_ml_prediction_page()
    elif page == "💬 Assistant IA Chatbot":
        render_chatbot_page()
    elif page == "📊 Tableau de Bord":
        show_dashboard_page()
    elif page == "📈 Historique & Suivi":
        show_history_page()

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

def show_farmer_config_page():
    """Page de configuration des informations agriculteur"""
    
    st.markdown("## 👨‍🌾 Configuration de Votre Exploitation")
    st.markdown("Configurez vos informations agricoles pour des recommandations personnalisées")
    
    # Initialiser les données de session si nécessaire
    if "farmer_config" not in st.session_state:
        st.session_state.farmer_config = {
            "parcelles": [],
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
    
    # Configuration des parcelles
    st.markdown("---")
    st.markdown("### 🌾 Configuration de Vos Parcelles")
    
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
    
    # Interface d'ajout de parcelle
    with st.expander("➕ Ajouter une nouvelle parcelle", expanded=len(st.session_state.farmer_config["parcelles"]) == 0):
        col1, col2 = st.columns(2)
        
        with col1:
            nom_parcelle = st.text_input("Nom de la parcelle", placeholder="Ex: Parcelle A12")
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
        
        with col4:
            pente = st.selectbox("Pente du terrain", ["Plat (0-2%)", "Légère (2-5%)", "Modérée (5-10%)", "Forte (>10%)"])
            exposition = st.selectbox("Exposition", ["Nord", "Sud", "Est", "Ouest", "Sud-Est", "Sud-Ouest"])
        
        if st.button("➕ Ajouter cette parcelle", type="primary"):
            if nom_parcelle:
                nouvelle_parcelle = {
                    "nom": nom_parcelle,
                    "culture": culture,
                    "stade": stade,
                    "superficie": superficie,
                    "jours_floraison": jours_floraison,
                    "date_semis": date_semis.strftime("%Y-%m-%d"),
                    "type_sol": type_sol,
                    "irrigation_type": irrigation_type,
                    "pente": pente,
                    "exposition": exposition,
                    "besoins_eau_estimés": cultures_data[culture]["besoins_eau"].get(stade, 30)
                }
                st.session_state.farmer_config["parcelles"].append(nouvelle_parcelle)
                st.session_state.farmer_config["agriculteur_nom"] = agriculteur_nom
                st.session_state.farmer_config["exploitation_nom"] = exploitation_nom
                st.success(f"✅ Parcelle '{nom_parcelle}' ajoutée avec succès!")
                st.rerun()
            else:
                st.error("⚠️ Veuillez saisir un nom de parcelle")
    
    # Affichage des parcelles configurées
    if st.session_state.farmer_config["parcelles"]:
        st.markdown("---")
        st.markdown("### 📊 Vos Parcelles Configurées")
        
        for i, parcelle in enumerate(st.session_state.farmer_config["parcelles"]):
            with st.expander(f"🌾 {parcelle['nom']} - {parcelle['culture']} ({parcelle['superficie']} ha)", expanded=False):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Culture", parcelle['culture'])
                    st.metric("Stade actuel", parcelle['stade'])
                    st.metric("Superficie", f"{parcelle['superficie']} ha")
                
                with col2:
                    st.metric("Type de sol", parcelle['type_sol'])
                    st.metric("Irrigation", parcelle['irrigation_type'])
                    st.metric("Date de semis", parcelle['date_semis'])
                
                with col3:
                    st.metric("Besoins estimés", f"{parcelle['besoins_eau_estimés']} L/m²")
                    if parcelle['jours_floraison'] > 0:
                        st.metric("Jours floraison", f"{parcelle['jours_floraison']} jours")
                    st.metric("Exposition", parcelle['exposition'])
                
                if st.button(f"🗑️ Supprimer {parcelle['nom']}", key=f"delete_{i}"):
                    st.session_state.farmer_config["parcelles"].pop(i)
                    st.success(f"Parcelle '{parcelle['nom']}' supprimée")
                    st.rerun()
        
        # Résumé de l'exploitation
        st.markdown("---")
        st.markdown("### 📈 Résumé de Votre Exploitation")
        
        total_superficie = sum(p['superficie'] for p in st.session_state.farmer_config["parcelles"])
        cultures_count = {}
        for p in st.session_state.farmer_config["parcelles"]:
            cultures_count[p['culture']] = cultures_count.get(p['culture'], 0) + p['superficie']
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("📏 Superficie Totale", f"{total_superficie:.1f} ha")
        
        with col2:
            st.metric("🌾 Nombre de Parcelles", len(st.session_state.farmer_config["parcelles"]))
        
        with col3:
            st.metric("🌱 Types de Cultures", len(cultures_count))
        
        with col4:
            besoins_totaux = sum(p['besoins_eau_estimés'] * p['superficie'] * 10000 for p in st.session_state.farmer_config["parcelles"])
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
        st.info("🌱 Commencez par ajouter votre première parcelle ci-dessus")
        
        # Image d'illustration
        st.image("https://images.unsplash.com/photo-1500651230702-0e2d8a49d4ad?w=800&h=400&fit=crop&q=80", 
                caption="Configurez vos parcelles pour des recommandations personnalisées")

def show_home_page():
    """Page d'accueil"""
    
    # Vérifier si l'agriculteur a configuré ses parcelles
    if "farmer_config" not in st.session_state or not st.session_state.farmer_config.get("parcelles"):
        st.warning("⚠️ Veuillez d'abord configurer vos parcelles dans la page 'Configuration Agriculteur'")
        st.markdown("👈 Utilisez le menu à gauche pour accéder à la configuration")
        
        # Image d'illustration
        st.image("https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?w=800&h=300&fit=crop&q=80", 
                caption="Bienvenue sur AgriBlue WaterFlow - Configurez d'abord vos parcelles")
        return
    
    # Récupérer les données de configuration
    config = st.session_state.farmer_config
    parcelles = config.get("parcelles", [])
    nom_agriculteur = config.get("agriculteur_nom", "Agriculteur")
    nom_exploitation = config.get("exploitation_nom", "Votre exploitation")
    
    # Header personnalisé
    st.markdown(f"""
    <div class="main-header">
        <h1>🌱 Bonjour {nom_agriculteur} !</h1>
        <p>Tableau de bord de {nom_exploitation}</p>
        <p style="font-size: 0.9em; opacity: 0.9;">
            {len(parcelles)} parcelle(s) • {sum(p['superficie'] for p in parcelles):.1f} hectares
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Métriques principales basées sur les vraies données
    total_superficie = sum(p['superficie'] for p in parcelles)
    besoins_totaux = sum(p['besoins_eau_estimés'] * p['superficie'] * 10000 for p in parcelles) / 1000  # en m³
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <h3>🌱 Parcelles</h3>
            <h2>{len(parcelles)}</h2>
            <p>Surveillées</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <h3>� Superficie</h3>
            <h2>{total_superficie:.1f} ha</h2>
            <p>Total exploitation</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <h3>� Besoins</h3>
            <h2>{besoins_totaux:.0f} m³</h2>
            <p>Estimés/semaine</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <h3>� Économies</h3>
            <h2>25%</h2>
            <p>Prévues</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # État des parcelles
    st.markdown("## 🌾 État de Vos Parcelles")
    
    for parcelle in parcelles:
        with st.expander(f"📍 {parcelle['nom']} - {parcelle['culture']}", expanded=False):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Superficie", f"{parcelle['superficie']} ha")
                st.metric("Stade actuel", parcelle['stade'])
                
            with col2:
                st.metric("Type de sol", parcelle['type_sol'])
                besoin = parcelle['besoins_eau_estimés']
                if besoin > 40:
                    st.metric("Besoin en eau", f"{besoin} L/m²", delta="Élevé", delta_color="normal")
                elif besoin > 25:
                    st.metric("Besoin en eau", f"{besoin} L/m²", delta="Moyen", delta_color="normal")
                else:
                    st.metric("Besoin en eau", f"{besoin} L/m²", delta="Faible", delta_color="inverse")
                    
            with col3:
                st.metric("Irrigation", parcelle['irrigation_type'])
                
                # Calcul des jours depuis semis
                date_semis = datetime.strptime(parcelle['date_semis'], "%Y-%m-%d")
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
            <p>Surveillance en temps réel de vos parcelles grâce aux données satellite Copernicus. 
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
            <p>Conseils personnalisés d'irrigation basés sur l'analyse de vos parcelles, 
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
    st.markdown("## 🛰️ Données Satellite - Analyse de Vos Parcelles")
    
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
        st.markdown("### 🗺️ Carte de la Parcelle")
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
    
    with col2:
        st.markdown("### 📈 Prévisions 7 jours")
        
        # Graphique des prévisions
        dates = pd.date_range(start=datetime.now(), periods=7, freq='D')
        temperatures = [22, 25, 28, 30, 27, 24, 23]
        precipitations = [0, 2, 0, 0, 5, 8, 1]
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=dates, y=temperatures, name="Température (°C)", line=dict(color="#4CAF50")))
        fig.add_trace(go.Bar(x=dates, y=precipitations, name="Précipitations (mm)", marker_color="#2196F3"))
        
        fig.update_layout(
            title="Prévisions Météorologiques",
            xaxis_title="Date",
            yaxis_title="Valeur",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)

def show_irrigation_page():
    """Page des recommandations d'irrigation"""
    st.markdown("## 💧 Recommandations d'Irrigation")
    
    # Vérifier si l'agriculteur a configuré ses parcelles
    if "farmer_config" not in st.session_state or not st.session_state.farmer_config.get("parcelles"):
        st.warning("⚠️ Veuillez d'abord configurer vos parcelles dans la page 'Configuration Agriculteur'")
        return
    
    parcelles = st.session_state.farmer_config["parcelles"]
    
    # Générer des recommandations basées sur les vraies données
    recommandations_data = []
    for parcelle in parcelles:
        besoin_base = parcelle['besoins_eau_estimés']
        
        # Ajustements selon le type de sol
        facteur_sol = {"Argileux": 0.8, "Limoneux": 1.0, "Sableux": 1.3, "Argilo-limoneux": 0.9, "Limono-sableux": 1.1}
        besoin_ajuste = besoin_base * facteur_sol.get(parcelle['type_sol'], 1.0)
        
        # Déterminer l'urgence
        if besoin_ajuste > 45:
            urgence = "🔴"
            niveau = "Élevé"
        elif besoin_ajuste > 30:
            urgence = "🟡"
            niveau = "Moyen"
        else:
            urgence = "🟢"
            niveau = "Faible"
        
        # Horaire optimal selon l'exposition
        timing_map = {"Sud": "06h00", "Sud-Est": "06h30", "Est": "07h00", "Sud-Ouest": "18h00", "Ouest": "18h30", "Nord": "07h30"}
        timing = timing_map.get(parcelle['exposition'], "06h00")
        
        recommandations_data.append({
            "Parcelle": f"{parcelle['nom']} - {parcelle['culture']}",
            "Besoin": niveau,
            "Quantité": f"{besoin_ajuste:.0f} L/m²",
            "Timing": f"{timing} - Matin" if "06" in timing or "07" in timing else f"{timing} - Soir",
            "Urgence": urgence,
            "Superficie": parcelle['superficie'],
            "Type_sol": parcelle['type_sol'],
            "Stade": parcelle['stade']
        })
    
    df = pd.DataFrame(recommandations_data)
    
    st.markdown("### 📋 Recommandations du Jour")
    
    # Affichage sous forme de cartes plus visuelles
    for i, row in df.iterrows():
        with st.container():
            st.markdown(f"""
            <div class="feature-card" style="border-left-color: {'#f44336' if row['Urgence'] == '🔴' else '#ff9800' if row['Urgence'] == '🟡' else '#4caf50'};">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <h4>{row['Urgence']} {row['Parcelle']}</h4>
                        <p><strong>Quantité:</strong> {row['Quantité']} | <strong>Horaire:</strong> {row['Timing']}</p>
                        <p><small>Sol {row['Type_sol']} • Stade {row['Stade']} • {row['Superficie']} ha</small></p>
                    </div>
                    <div style="text-align: right;">
                        <h3 style="margin: 0; color: {'#f44336' if row['Urgence'] == '🔴' else '#ff9800' if row['Urgence'] == '🟡' else '#4caf50'};">
                            {row['Besoin']}
                        </h3>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    # Détail d'une parcelle sélectionnée
    st.markdown("---")
    st.markdown("### 🔍 Détail d'une Parcelle")
    
    selected_parcelle = st.selectbox("Sélectionner une parcelle", df["Parcelle"].tolist())
    selected_data = df[df["Parcelle"] == selected_parcelle].iloc[0]
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 💧 Plan d'Irrigation Recommandé")
        
        quantite = float(selected_data['Quantité'].replace(' L/m²', ''))
        superficie_m2 = selected_data['Superficie'] * 10000
        volume_total = quantite * superficie_m2
        duree_arrosage = volume_total / 1000 * 0.6  # Estimation durée en minutes
        
        st.markdown(f"""
        **Quantité optimale:** {quantite:.0f} L/m²  
        **Volume total:** {volume_total/1000:.0f} m³  
        **Durée estimée:** {duree_arrosage:.0f} minutes  
        **Heure recommandée:** {selected_data['Timing']}  
        **Fréquence:** Tous les 2-3 jours  
        
        **Justification IA:**
        - Stade critique: {selected_data['Stade']}
        - Sol {selected_data['Type_sol']}: rétention adaptée
        - Superficie: {selected_data['Superficie']} hectares
        - Urgence: {selected_data['Besoin']} {selected_data['Urgence']}
        """)
    
    with col2:
        st.markdown("#### 📊 Économies Prévues")
        
        # Calcul des économies
        consommation_traditionnelle = quantite * 1.4  # 40% de surconsommation traditionnelle
        economie_volume = (consommation_traditionnelle - quantite) * superficie_m2 / 1000
        economie_cout = economie_volume * 1.5  # Prix moyen eau 1.5€/m³
        
        # Graphique d'économies
        economie_data = {
            "Méthode": ["Traditionnelle", "AgriBlue"],
            "Consommation (m³)": [consommation_traditionnelle * superficie_m2 / 1000, volume_total / 1000],
            "Coût (€)": [consommation_traditionnelle * superficie_m2 / 1000 * 1.5, volume_total / 1000 * 1.5]
        }
        
        fig = px.bar(
            economie_data, 
            x="Méthode", 
            y="Consommation (m³)",
            color="Méthode",
            color_discrete_map={"Traditionnelle": "#FF6B6B", "AgriBlue": "#4CAF50"},
            text="Coût (€)"
        )
        fig.update_traces(texttemplate='%{text:.0f}€', textposition='outside')
        fig.update_layout(height=400, title=f"Économie: {economie_volume:.0f} m³ ({economie_cout:.0f}€)")
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Métriques d'économies
        st.metric("💧 Eau économisée", f"{economie_volume:.0f} m³")
        st.metric("💰 Coût économisé", f"{economie_cout:.0f} €")
        st.metric("📊 Réduction", f"{((consommation_traditionnelle - quantite) / consommation_traditionnelle * 100):.0f}%")
    
    # Résumé de l'exploitation
    st.markdown("---")
    st.markdown("### 🌍 Résumé Exploitation")
    
    col1, col2, col3, col4 = st.columns(4)
    
    total_volume = sum(float(row['Quantité'].replace(' L/m²', '')) * row['Superficie'] * 10000 for _, row in df.iterrows()) / 1000
    total_economie = total_volume * 0.4 * 1.5  # 40% d'économie sur le coût
    parcelles_urgentes = len(df[df['Urgence'] == '🔴'])
    
    with col1:
        st.metric("💧 Volume Total", f"{total_volume:.0f} m³")
    with col2:
        st.metric("💰 Économie Prévue", f"{total_economie:.0f} €")
    with col3:
        st.metric("⚠️ Parcelles Urgentes", parcelles_urgentes)
    with col4:
        st.metric("🎯 Efficacité", "96%")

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
    """Tableau de bord principal"""
    st.markdown("## 📊 Tableau de Bord - Vue d'Ensemble")
    
    # KPIs principaux
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("💧 Consommation Totale", "1,250 L", "-15%")
        st.metric("💰 Coûts du Mois", "375 €", "-12%")
    
    with col2:
        st.metric("🌱 Parcelles Actives", "12", "+2")
        st.metric("📈 Rendement Moyen", "95%", "+8%")
    
    with col3:
        st.metric("⚠️ Alertes", "3", "-2")
        st.metric("🎯 Efficacité IA", "98%", "+1%")
    
    # Graphiques de suivi
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📈 Évolution de la Consommation")
        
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
        st.markdown("### 🎯 Répartition par Culture")
        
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

def show_history_page():
    """Page d'historique et suivi"""
    st.markdown("## 📈 Historique & Suivi des Performances")
    
    # Filtres
    col1, col2, col3 = st.columns(3)
    
    with col1:
        date_debut = st.date_input("Date de début", datetime.now() - timedelta(days=30))
    with col2:
        date_fin = st.date_input("Date de fin", datetime.now())
    with col3:
        parcelle_filter = st.selectbox("Filtrer par parcelle", ["Toutes", "A12", "B05", "C03"])
    
    # Tableau d'historique
    st.markdown("### 📋 Historique des Irrigations")
    
    historique_data = [
        {"Date": "2025-10-01", "Parcelle": "A12", "Quantité (L)": 250, "Efficacité": "98%", "Économie": "25L"},
        {"Date": "2025-09-30", "Parcelle": "B05", "Quantité (L)": 180, "Efficacité": "95%", "Économie": "18L"},
        {"Date": "2025-09-29", "Parcelle": "C03", "Quantité (L)": 120, "Efficacité": "97%", "Économie": "12L"},
        {"Date": "2025-09-28", "Parcelle": "A12", "Quantité (L)": 230, "Efficacité": "96%", "Économie": "23L"}
    ]
    
    df_historique = pd.DataFrame(historique_data)
    st.dataframe(df_historique, use_container_width=True)
    
    # Analyses de performance
    st.markdown("---")
    st.markdown("### 📊 Analyses de Performance")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 💧 Évolution des Économies")
        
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
        st.markdown("#### 🎯 Précision des Prédictions")
        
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