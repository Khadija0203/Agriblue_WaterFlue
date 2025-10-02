"""
🤖 Page Prédiction ML - AgriBlue WaterFlow
Interface pour les prédictions d'irrigation basées sur l'IA
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import sys
import os

# Ajouter les services au path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'services'))
from api_services import get_api_service, get_predictive_service, display_service_status

def render_ml_prediction_page():
    """Rendu de la page de prédiction ML"""
    
    st.title("🤖 Prédiction ML d'Irrigation")
    st.markdown("---")
    
    # Affichage du statut des services
    display_service_status()
    
    # Services
    api_service = get_api_service()
    predictive_service = get_predictive_service()
    
    # Colonnes principales
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("### 🌱 Paramètres de Culture")
        
        # Paramètres de culture
        culture = st.selectbox(
            "Type de culture",
            ["maïs", "tomate"],
            help="Sélectionnez le type de culture à analyser"
        )
        
        stade = st.selectbox(
            "Stade phénologique",
            ["croissance", "floraison", "nouaison", "maturation", "récolte"],
            index=1,  # Par défaut : floraison
            help="Stade de développement actuel de la culture"
        )
        
        jours_plantation = st.slider(
            "Jours depuis plantation",
            min_value=1,
            max_value=200,
            value=75,
            help="Nombre de jours écoulés depuis la plantation"
        )
        
        st.markdown("### 🌡️ Conditions Météorologiques")
        
        temperature = st.slider(
            "Température moyenne (°C)",
            min_value=-10.0,
            max_value=50.0,
            value=28.5,
            step=0.5,
            help="Température moyenne sur les derniers jours"
        )
        
        humidite_air = st.slider(
            "Humidité de l'air (%)",
            min_value=10.0,
            max_value=100.0,
            value=55.0,
            step=1.0,
            help="Humidité relative de l'air"
        )
        
        pluie_7j = st.slider(
            "Précipitations 7 derniers jours (mm)",
            min_value=0.0,
            max_value=200.0,
            value=8.0,
            step=1.0,
            help="Cumul de pluie sur les 7 derniers jours"
        )
        
    with col2:
        st.markdown("### 🏞️ Conditions du Sol")
        
        humidite_sol = st.slider(
            "Humidité du sol (%)",
            min_value=5.0,
            max_value=100.0,
            value=32.0,
            step=1.0,
            help="Pourcentage d'humidité dans le sol"
        )
        
        type_sol = st.selectbox(
            "Type de sol",
            ["argileux", "limoneux", "sableux"],
            index=1,  # Par défaut : limoneux
            help="Type de sol de la parcelle"
        )
        
        st.markdown("### ⚙️ Paramètres Avancés")
        
        show_advanced = st.checkbox("Afficher paramètres avancés")
        
        if show_advanced:
            jour_annee = st.slider(
                "Jour de l'année",
                min_value=1,
                max_value=365,
                value=180,
                help="Jour de l'année (1-365)"
            )
            
            vent = st.slider(
                "Vitesse du vent (m/s)",
                min_value=0.0,
                max_value=20.0,
                value=2.5,
                step=0.1,
                help="Vitesse moyenne du vent"
            )
            
            pression = st.slider(
                "Pression atmosphérique (hPa)",
                min_value=950.0,
                max_value=1050.0,
                value=1013.0,
                step=1.0,
                help="Pression atmosphérique"
            )
        else:
            jour_annee = 180
            vent = 2.5
            pression = 1013.0
    
    # Boutons d'action
    st.markdown("---")
    col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1])
    
    with col_btn1:
        predict_button = st.button("🚀 Prédire Irrigation", type="primary", use_container_width=True)
    
    with col_btn2:
        test_sample_button = st.button("🧪 Test avec Échantillon", use_container_width=True)
    
    with col_btn3:
        if st.button("📊 Statut Modèle", use_container_width=True):
            with st.spinner("Vérification du modèle..."):
                model_status = predictive_service.get_model_status()
                if "error" not in model_status:
                    st.success("✅ Modèle ML opérationnel")
                    st.json(model_status)
                else:
                    st.error("❌ Problème avec le modèle ML")
                    st.error(model_status["error"])
    
    # Prédiction personnalisée
    if predict_button:
        with st.spinner("🤖 Calcul de la prédiction ML..."):
            prediction_data = {
                "culture": culture,
                "stade": stade,
                "jours_plantation": jours_plantation,
                "temperature": temperature,
                "humidite_air": humidite_air,
                "pluie_7j": pluie_7j,
                "humidite_sol": humidite_sol,
                "type_sol": type_sol,
                "jour_annee": jour_annee,
                "vent": vent,
                "pression": pression
            }
            
            # Appel via API Gateway
            result = api_service.predict_irrigation(**prediction_data)
            
            if "error" not in result and result.get("success"):
                display_prediction_results(result, prediction_data)
            else:
                st.error("❌ Erreur lors de la prédiction")
                st.error(result.get("message", "Erreur inconnue"))
    
    # Test avec échantillon
    if test_sample_button:
        with st.spinner("🧪 Test avec données échantillon..."):
            result = api_service.test_predictive_ai()
            
            if "error" not in result and result.get("success"):
                display_prediction_results(result, result.get("data_sent", {}))
            else:
                st.error("❌ Erreur lors du test")
                st.error(result.get("message", "Erreur inconnue"))


def display_prediction_results(result: dict, input_data: dict):
    """Affiche les résultats de prédiction de manière attractive"""
    
    st.markdown("---")
    st.markdown("## 📊 Résultats de la Prédiction")
    
    # Extraction des données
    ai_response = result.get("ai_response", {})
    irrigation_mm = ai_response.get("irrigation_mm", 0)
    confidence = ai_response.get("confidence", 0)
    interpretation = ai_response.get("interpretation", "")
    model_version = ai_response.get("model_version", "N/A")
    
    # Métriques principales
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="💧 Besoin en Eau",
            value=f"{irrigation_mm:.1f} mm/jour",
            help="Quantité d'eau recommandée par jour"
        )
    
    with col2:
        confidence_pct = confidence * 100
        color = "normal"
        if confidence_pct >= 80:
            color = "normal"
        elif confidence_pct >= 60:
            color = "off"
        else:
            color = "inverse"
            
        st.metric(
            label="🎯 Confiance",
            value=f"{confidence_pct:.0f}%",
            help="Niveau de confiance du modèle ML"
        )
    
    with col3:
        st.metric(
            label="🌡️ Température",
            value=f"{input_data.get('temperature', 0):.1f}°C",
            help="Température utilisée pour la prédiction"
        )
    
    with col4:
        st.metric(
            label="💧 Humidité Sol",
            value=f"{input_data.get('humidite_sol', 0):.0f}%",
            help="Humidité du sol utilisée"
        )
    
    # Interprétation
    st.markdown("### 🧠 Interprétation de l'IA")
    
    # Couleur selon le niveau d'irrigation
    if irrigation_mm == 0:
        alert_type = "success"
        icon = "✅"
    elif irrigation_mm <= 3:
        alert_type = "info"
        icon = "ℹ️"
    elif irrigation_mm <= 6:
        alert_type = "warning"
        icon = "⚠️"
    else:
        alert_type = "error"
        icon = "🚨"
    
    if alert_type == "success":
        st.success(f"{icon} {interpretation}")
    elif alert_type == "info":
        st.info(f"{icon} {interpretation}")
    elif alert_type == "warning":
        st.warning(f"{icon} {interpretation}")
    else:
        st.error(f"{icon} {interpretation}")
    
    # Graphique de visualisation
    st.markdown("### 📈 Visualisation")
    
    # Données pour le graphique
    categories = ['Température', 'Humidité Air', 'Humidité Sol', 'Pluie 7j']
    values = [
        input_data.get('temperature', 0) / 50 * 100,  # Normalisation
        input_data.get('humidite_air', 0),
        input_data.get('humidite_sol', 0),
        min(input_data.get('pluie_7j', 0) / 50 * 100, 100)  # Normalisation
    ]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories,
        fill='toself',
        name='Conditions Actuelles',
        line_color='rgb(76, 175, 80)'
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100]
            )),
        showlegend=True,
        title="Conditions Environnementales",
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Recommandations
    st.markdown("### 💡 Recommandations")
    
    recommendations = generate_recommendations(irrigation_mm, input_data)
    for rec in recommendations:
        st.markdown(f"• {rec}")
    
    # Détails techniques
    with st.expander("🔧 Détails Techniques"):
        st.markdown(f"**Modèle ML :** Version {model_version}")
        st.markdown(f"**Date de prédiction :** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        st.markdown("**Données d'entrée :**")
        st.json(input_data)


def generate_recommendations(irrigation_mm: float, input_data: dict) -> list:
    """Génère des recommandations basées sur la prédiction"""
    
    recommendations = []
    
    # Recommandations d'irrigation
    if irrigation_mm == 0:
        recommendations.append("Aucune irrigation nécessaire pour le moment")
        recommendations.append("Surveiller l'évolution de l'humidité du sol")
    elif irrigation_mm <= 3:
        recommendations.append("Irrigation légère recommandée le matin")
        recommendations.append("Vérifier l'humidité du sol avant arrosage")
    elif irrigation_mm <= 6:
        recommendations.append("Irrigation modérée nécessaire")
        recommendations.append("Arroser par aspersion ou goutte-à-goutte")
    else:
        recommendations.append("Irrigation importante requise")
        recommendations.append("Envisager plusieurs apports dans la journée")
    
    # Recommandations selon les conditions
    temperature = input_data.get('temperature', 20)
    humidite_sol = input_data.get('humidite_sol', 50) 
    pluie_7j = input_data.get('pluie_7j', 0)
    
    if temperature > 30:
        recommendations.append("Température élevée : privilégier l'irrigation tôt le matin")
    
    if humidite_sol < 25:
        recommendations.append("Sol sec : augmenter la fréquence d'arrosage")
    
    if pluie_7j > 20:
        recommendations.append("Pluies récentes : réduire l'irrigation si possible")
    
    return recommendations


if __name__ == "__main__":
    render_ml_prediction_page()