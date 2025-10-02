"""
Script pour générer des images de démonstration pour l'interface AgriBlue
Utilise des API d'images gratuites pour créer des visuels réalistes
"""

import streamlit as st
import requests
from PIL import Image, ImageDraw, ImageFont
import io
import base64

def create_field_image(width=600, height=400, field_type="wheat"):
    """Crée une image de champ simulée"""
    
    # Couleurs selon le type de culture
    colors = {
        "wheat": ["#F4D03F", "#F7DC6F", "#F1C40F"],
        "corn": ["#58D68D", "#2ECC71", "#27AE60"],
        "sunflower": ["#F39C12", "#E67E22", "#D35400"]
    }
    
    # Créer une image de base
    img = Image.new('RGB', (width, height), color='#87CEEB')  # Couleur ciel
    draw = ImageDraw.Draw(img)
    
    # Dessiner le champ
    field_colors = colors.get(field_type, colors["wheat"])
    
    # Zones de culture avec différentes nuances
    for i in range(0, width, 50):
        for j in range(height//3, height, 30):
            color = field_colors[i % len(field_colors)]
            draw.rectangle([i, j, i+45, j+25], fill=color)
    
    return img

def create_satellite_map(width=600, height=400, parcelle="A12"):
    """Crée une carte satellite simulée"""
    
    # Créer l'image de base
    img = Image.new('RGB', (width, height), color='#2E8B57')  # Vert forêt
    draw = ImageDraw.Draw(img)
    
    # Dessiner des parcelles
    parcelles = [
        {"name": "A12", "color": "#228B22", "coords": (50, 50, 250, 180)},
        {"name": "B05", "color": "#32CD32", "coords": (280, 80, 480, 200)},
        {"name": "C03", "color": "#90EE90", "coords": (150, 220, 350, 350)}
    ]
    
    for p in parcelles:
        draw.rectangle(p["coords"], fill=p["color"], outline="#000000", width=2)
        
        # Ajouter le nom de la parcelle
        text_x = p["coords"][0] + 20
        text_y = p["coords"][1] + 20
        draw.text((text_x, text_y), p["name"], fill="white")
        
        if p["name"] == parcelle:
            # Mettre en évidence la parcelle sélectionnée
            draw.rectangle(p["coords"], outline="#FF0000", width=4)
    
    return img

def create_chart_placeholder(width=400, height=300, chart_type="line"):
    """Crée un placeholder pour les graphiques"""
    
    img = Image.new('RGB', (width, height), color='#F8F9FA')
    draw = ImageDraw.Draw(img)
    
    # Dessiner un graphique simple
    if chart_type == "line":
        # Ligne de tendance
        points = [(50, 250), (100, 200), (150, 180), (200, 160), (250, 140), (300, 120), (350, 100)]
        for i in range(len(points)-1):
            draw.line([points[i], points[i+1]], fill="#4CAF50", width=3)
            draw.ellipse([points[i][0]-3, points[i][1]-3, points[i][0]+3, points[i][1]+3], fill="#2196F3")
    
    elif chart_type == "bar":
        # Barres
        bars = [120, 150, 180, 160, 200, 140]
        bar_width = 40
        start_x = 50
        
        for i, height in enumerate(bars):
            x = start_x + i * 50
            draw.rectangle([x, 250-height, x+bar_width, 250], fill="#4CAF50")
    
    # Axes
    draw.line([(40, 260), (360, 260)], fill="#000000", width=2)  # X
    draw.line([(40, 260), (40, 40)], fill="#000000", width=2)   # Y
    
    return img

def get_demo_images():
    """Retourne un dictionnaire d'images de démonstration"""
    
    images = {}
    
    # Images de champs
    images["wheat_field"] = create_field_image(field_type="wheat")
    images["corn_field"] = create_field_image(field_type="corn")
    images["sunflower_field"] = create_field_image(field_type="sunflower")
    
    # Cartes satellite
    images["satellite_a12"] = create_satellite_map(parcelle="A12")
    images["satellite_b05"] = create_satellite_map(parcelle="B05")
    images["satellite_c03"] = create_satellite_map(parcelle="C03")
    
    # Graphiques
    images["line_chart"] = create_chart_placeholder(chart_type="line")
    images["bar_chart"] = create_chart_placeholder(chart_type="bar")
    
    return images

def image_to_base64(img):
    """Convertit une image PIL en base64"""
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    return f"data:image/png;base64,{img_str}"

def display_demo_image(image_key, caption="", width=None):
    """Affiche une image de démonstration dans Streamlit"""
    
    images = get_demo_images()
    
    if image_key in images:
        img = images[image_key]
        
        # Convertir en base64 pour affichage
        img_b64 = image_to_base64(img)
        
        if width:
            st.markdown(f'<img src="{img_b64}" width="{width}" style="border-radius: 10px;"/>', 
                       unsafe_allow_html=True)
        else:
            st.image(img, caption=caption, use_column_width=True)
    else:
        # Image placeholder par défaut
        st.image(f"https://via.placeholder.com/400x300/4CAF50/FFFFFF?text={image_key}", 
                caption=caption, use_column_width=True)

# URLs d'images réalistes gratuites (Unsplash/Pexels)
DEMO_IMAGES_URLS = {
    "agriculture_field": "https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?w=600&h=400&fit=crop",
    "wheat_field": "https://images.unsplash.com/photo-1560493676-04071c5f467b?w=600&h=400&fit=crop",
    "corn_field": "https://images.unsplash.com/photo-1593126398374-97eac93100c5?w=600&h=400&fit=crop",
    "irrigation_system": "https://images.unsplash.com/photo-1416879595882-3373a0480b5b?w=600&h=400&fit=crop",
    "satellite_view": "https://images.unsplash.com/photo-1446776877081-d282a0f896e2?w=600&h=400&fit=crop",
    "weather_station": "https://images.unsplash.com/photo-1504608524841-42fe6f032b4b?w=600&h=400&fit=crop",
    "smart_farming": "https://images.unsplash.com/photo-1605000797499-95a51c5269ae?w=600&h=400&fit=crop"
}

def get_realistic_image_url(image_type):
    """Retourne une URL d'image réaliste"""
    return DEMO_IMAGES_URLS.get(image_type, "https://via.placeholder.com/400x300/4CAF50/FFFFFF?text=AgriBlue")