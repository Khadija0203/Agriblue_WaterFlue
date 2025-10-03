#!/usr/bin/env python3
"""
Script de test pour l'API Predictive AI
AgriBlue WaterFlue - Test des prédictions ML
"""

import requests
import json
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8002/api/v1"

def test_model_status():
    """Test du statut du modèle"""
    print("🔍 Test du statut du modèle...")
    
    response = requests.get(f"{API_BASE_URL}/model/status")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

def test_irrigation_prediction(test_case_name, data):
    """Test d'une prédiction d'irrigation"""
    print(f"🌾 Test: {test_case_name}")
    print(f"Input: {data}")
    
    response = requests.post(
        f"{API_BASE_URL}/predict/irrigation",
        headers={"Content-Type": "application/json"},
        json=data
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Irrigation: {result['irrigation_mm']}mm")
        print(f"📊 Confiance: {result['confidence']:.2f}")
        print(f"💡 Interprétation: {result['interpretation']}")
    else:
        print(f"❌ Erreur: {response.text}")
    print("-" * 80)

def main():
    """Tests principaux"""
    print("🚀 Tests AgriBlue Predictive AI Service")
    print("=" * 80)
    
    # Test statut
    test_model_status()
    
    # Tests de prédiction
    test_cases = [
        {
            "name": "Maïs Floraison - Conditions normales",
            "data": {
                "culture": "maïs",
                "stade": "floraison",
                "jours_plantation": 75,
                "temperature": 28.5,
                "humidite_air": 55.0,
                "pluie_7j": 8.0,
                "humidite_sol": 32.0,
                "type_sol": "limoneux"
            }
        },
        {
            "name": "Tomate Nouaison - Stress hydrique",
            "data": {
                "culture": "tomate",
                "stade": "nouaison",
                "jours_plantation": 45,
                "temperature": 32.0,
                "humidite_air": 35.0,
                "pluie_7j": 0.0,
                "humidite_sol": 15.0,
                "type_sol": "sableux"
            }
        },
        {
            "name": "Maïs Maturation - Sol humide",
            "data": {
                "culture": "maïs",
                "stade": "maturation",
                "jours_plantation": 120,
                "temperature": 25.0,
                "humidite_air": 70.0,
                "pluie_7j": 25.0,
                "humidite_sol": 65.0,
                "type_sol": "argileux"
            }
        },
        {
            "name": "Tomate Croissance - Conditions optimales",
            "data": {
                "culture": "tomate",
                "stade": "croissance",
                "jours_plantation": 30,
                "temperature": 24.0,
                "humidite_air": 60.0,
                "pluie_7j": 12.0,
                "humidite_sol": 45.0,
                "type_sol": "limoneux"
            }
        }
    ]
    
    for test_case in test_cases:
        test_irrigation_prediction(test_case["name"], test_case["data"])
    
    print("✅ Tests terminés!")

if __name__ == "__main__":
    main()