"""
Script de démarrage rapide pour l'interface AgriBlue Streamlit
Usage: python start_interface.py
"""

import subprocess
import sys
import os
import time

def check_python_version():
    """Vérifie la version de Python"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 ou supérieur requis")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} détecté")
    return True

def install_requirements():
    """Installe les dépendances"""
    print("📦 Installation des dépendances...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements_streamlit.txt"
        ])
        print("✅ Dépendances installées")
        return True
    except subprocess.CalledProcessError:
        print("❌ Erreur lors de l'installation des dépendances")
        return False

def start_streamlit():
    """Démarre l'interface Streamlit"""
    print("🚀 Démarrage de l'interface AgriBlue...")
    print("📱 L'interface sera disponible sur: http://localhost:8501")
    print("🛑 Appuyez sur Ctrl+C pour arrêter")
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "streamlit_app.py",
            "--server.address", "0.0.0.0",
            "--server.port", "8501",
            "--theme.primaryColor", "#4CAF50",
            "--theme.backgroundColor", "#FFFFFF",
            "--theme.secondaryBackgroundColor", "#F0F8F0"
        ])
    except KeyboardInterrupt:
        print("\n🛑 Interface arrêtée")
    except Exception as e:
        print(f"❌ Erreur: {e}")

def main():
    print("🌱 AgriBlue WaterFlow - Démarrage Interface")
    print("=" * 50)
    
    # Vérifications
    if not check_python_version():
        return
    
    # Installation des dépendances
    if not install_requirements():
        return
    
    # Petit délai pour l'affichage
    time.sleep(1)
    
    # Démarrage
    start_streamlit()

if __name__ == "__main__":
    main()