"""
🌍 Page Données Environnementales - AgriBlue WaterFlow
Interface simplifiée pour la surveillance des conditions agricoles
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
from api_services import get_api_service


def render_ml_prediction_page():
    """Page simplifiée des données environnementales"""
    
    st.title("🌍 Données Environnementales")
    st.markdown("*Surveillance temps réel des conditions agricoles de Poitiers*")
    st.markdown("---")
    
    # Service API
    api_service = get_api_service()
    
    # Contrôles simples
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown("📍 **Localisation :** Poitiers")
    
    with col2:
        if st.button("🔄 Actualiser"):
            st.rerun()
    
    # Récupération des données temps réel
    try:
        with st.spinner("📡 Récupération des données..."):
            latest_data = api_service.get_latest_environmental_data("Poitiers")
            summary_data = api_service.get_environmental_summary("Poitiers")
        
        if latest_data.get("error") or summary_data.get("error"):
            st.error("❌ Données temps réel indisponibles")
            st.info("Vérifiez que l'API Gateway et les services backend sont démarrés.")
            return
        
        # Affichage principal
        if latest_data.get("status") == "success":
            _display_environmental_data(latest_data["data"], summary_data.get("summary", {}))
        else:
            st.warning("⚠️ Impossible de récupérer les données")
            
    except Exception as e:
        st.error(f"❌ Erreur de connexion : {str(e)}")
        st.info("Vérifiez la connexion à l'API Gateway (port 8000)")


def _display_environmental_data(data, summary):
    """Affichage des données environnementales"""
    
    # Extraction des données depuis la vraie structure
    weather = data.get("weather", {})
    conditions = summary.get("conditions", {})
    
    # Métriques principales
    st.markdown("## 📊 Conditions Actuelles")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        temp = weather.get("temperature", conditions.get("temperature", 0))
        feels_like = weather.get("feels_like", temp)
        delta_temp = feels_like - temp if temp > 0 else None
        st.metric(
            label="🌡️ Température",
            value=f"{temp:.1f}°C",
            delta=f"Ressenti: {feels_like:.1f}°C" if delta_temp else None,
            help="Température actuelle et ressentie"
        )
    
    with col2:
        soil_moisture = conditions.get("soil_moisture", 0) * 100 if conditions.get("soil_moisture") else 0
        # Interprétation pour l'agriculteur
        if soil_moisture > 70:
            soil_status = "💧 Très humide"
        elif soil_moisture > 40:
            soil_status = "🌱 Correct"
        elif soil_moisture > 20:
            soil_status = "⚠️ Sec"
        else:
            soil_status = "🚨 Très sec"
            
        st.metric(
            label="💧 Humidité Sol",
            value=f"{soil_moisture:.0f}%",
            delta=soil_status,
            help="Niveau d'humidité dans le sol"
        )
    
    with col3:
        # Chercher les précipitations dans différents endroits
        rain = data.get("precipitation_7d", 
                       weather.get("precipitation_7d", 
                                  conditions.get("precipitation_7d", 0)))
        
        # Interprétation pour l'agriculteur
        if rain > 30:
            rain_status = "☔ Pluies abondantes"
        elif rain > 10:
            rain_status = "🌦️ Pluies modérées"
        elif rain > 0:
            rain_status = "🌧️ Légères pluies"
        else:
            rain_status = "☀️ Pas de pluie"
            
        st.metric(
            label="🌧️ Pluie 7j",
            value=f"{rain:.1f} mm",
            delta=rain_status,
            help="Cumul de pluie sur 7 jours"
        )
    
    with col4:
        score = summary.get("irrigation_score", 0)
        
        # Conseil d'irrigation pour l'agriculteur
        if score >= 80:
            irrigation_advice = "🚨 Urgent"
            advice_color = "red"
        elif score >= 60:
            irrigation_advice = "⏰ Bientôt"
            advice_color = "orange"
        elif score >= 40:
            irrigation_advice = "📅 À surveiller"
            advice_color = "yellow"
        else:
            irrigation_advice = "✅ Pas besoin"
            advice_color = "green"
            
        st.metric(
            label="🎯 Besoin d'Irrigation",
            value=f"{score}/100",
            delta=irrigation_advice,
            help="Urgence d'irrigation calculée par l'IA"
        )
    
    # Recommandations
    if summary.get("recommendations"):
        st.markdown("## 💡 Recommandations")
        for rec in summary["recommendations"]:
            st.info(rec)
    
    # Graphique des conditions
    st.markdown("## 📈 Visualisation")
    
    # Graphique radar des conditions (avec vraies données)
    categories = ['Température', 'Humidité Sol', 'Précipitations']
    
    # Récupération des vraies valeurs
    temp_value = weather.get("temperature", conditions.get("temperature", 0))
    soil_value = conditions.get("soil_moisture", 0) * 100 if conditions.get("soil_moisture") else 0
    rain_value = data.get("precipitation_7d", weather.get("precipitation_7d", conditions.get("precipitation_7d", 0)))
    
    values = [
        min(temp_value / 40 * 100, 100),  # Normalisation température
        soil_value,  # Déjà en pourcentage
        min(rain_value / 50 * 100, 100)  # Normalisation pluie
    ]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories,
        fill='toself',
        name='Conditions Actuelles',
        line_color='#2E86AB'
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100]
            )
        ),
        showlegend=True,
        title="Conditions Environnementales Actuelles",
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Informations complémentaires pour l'agriculteur
    with st.expander("� Informations Détaillées"):
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 🌤️ Conditions Météo")
            air_humidity = weather.get("air_humidity", conditions.get("air_humidity", 0))
            wind_speed = weather.get("wind_speed", 0)
            pressure = weather.get("pressure", 0)
            cloudiness = weather.get("cloudiness", 0)
            
            st.write(f"**Humidité de l'air :** {air_humidity}%")
            st.write(f"**Vitesse du vent :** {wind_speed:.1f} km/h")
            st.write(f"**Pression atmosphérique :** {pressure} hPa")
            st.write(f"**Couverture nuageuse :** {cloudiness}%")
            
            # État du ciel
            weather_condition = conditions.get("weather", "ciel dégagé")
            if weather_condition == "ciel":
                weather_condition = "ciel dégagé"
            st.write(f"**État du ciel :** {weather_condition}")
        
        with col2:
            st.markdown("### 🚜 Conseils d'Action")
            
            # Recommandation d'irrigation
            irrigation_allowed = summary.get("irrigation_allowed", True)
            recommendation = summary.get("recommendation", "Pas de recommandation")
            action = summary.get("action", "monitor")
            
            if irrigation_allowed:
                st.success("✅ Irrigation autorisée")
            else:
                st.warning("⚠️ Irrigation déconseillée")
                
            st.info(f"**Recommandation :** {recommendation}")
            
            # Actions suggérées
            if action == "irrigate_now":
                st.error("🚨 **Action : Irriguer maintenant**")
            elif action == "irrigate_soon":
                st.warning("⏰ **Action : Prévoir irrigation sous 24h**")
            elif action == "monitor":
                st.info("📊 **Action : Continuer la surveillance**")
            else:
                st.success("✅ **Action : Aucune action nécessaire**")
                
            # Localisation
            location = data.get("location", {})
            if location:
                st.markdown("### 📍 Localisation")
                st.write(f"**Ville :** {location.get('city', 'Poitiers')}")
                st.write(f"**Département :** {location.get('department', '86')}")


if __name__ == "__main__":
    render_ml_prediction_page()