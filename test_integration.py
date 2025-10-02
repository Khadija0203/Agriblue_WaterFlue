#!/usr/bin/env python3
"""
🧪 Test rapide des intégrations Frontend → API → Services AI
AgriBlue WaterFlue - Validation du pipeline complet
"""

import requests
import json
from datetime import datetime

def test_services():
    """Test de tous les services AgriBlue"""
    
    print("🚀 Tests d'Intégration AgriBlue WaterFlue")
    print("=" * 60)
    
    services = [
        ("🌐 API Gateway", "http://localhost:8000/api/v1/health"),
        ("🤖 Predictive AI", "http://localhost:8002/api/v1/model/status"),
        ("💬 Gen AI Assistant", "http://localhost:8003/health"),
        ("🖥️ Frontend Streamlit", "http://localhost:8501/")
    ]
    
    results = {}
    
    # Test de santé des services
    print("1️⃣ Test de Santé des Services")
    print("-" * 40)
    
    for name, url in services:
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                print(f"✅ {name} - OK")
                results[name] = True
            else:
                print(f"❌ {name} - Status {response.status_code}")
                results[name] = False
        except Exception as e:
            print(f"❌ {name} - Erreur: {str(e)[:50]}...")
            results[name] = False
    
    print()
    
    # Test de la prédiction ML
    print("2️⃣ Test Prédiction ML")
    print("-" * 40)
    
    try:
        prediction_data = {
            "use_sample_data": False,
            "custom_data": {
                "culture": "maïs",
                "stade": "floraison",
                "jours_plantation": 75,
                "temperature": 28.5,
                "humidite_air": 55.0,
                "pluie_7j": 8.0,
                "humidite_sol": 32.0,
                "type_sol": "limoneux"
            }
        }
        
        response = requests.post(
            "http://localhost:8000/api/v1/predict/predictions/test-ai",
            json=prediction_data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                ai_response = result.get("ai_response", {})
                irrigation_mm = ai_response.get("irrigation_mm", 0)
                confidence = ai_response.get("confidence", 0)
                
                print(f"✅ Prédiction ML réussie!")
                print(f"   💧 Irrigation: {irrigation_mm:.1f}mm/jour")
                print(f"   🎯 Confiance: {confidence*100:.0f}%")
                print(f"   💡 Interprétation: {ai_response.get('interpretation', 'N/A')[:80]}...")
                results["ML Prediction"] = True
            else:
                print(f"❌ Prédiction ML échouée: {result.get('message', 'Unknown')}")
                results["ML Prediction"] = False
        else:
            print(f"❌ Erreur HTTP {response.status_code}")
            results["ML Prediction"] = False
            
    except Exception as e:
        print(f"❌ Erreur prédiction ML: {str(e)}")
        results["ML Prediction"] = False
    
    print()
    
    # Test du chatbot (si disponible)
    print("3️⃣ Test Chatbot IA")
    print("-" * 40)
    
    try:
        # Test simple du statut du système
        response = requests.get("http://localhost:8003/api/v1/system/status", timeout=10)
        
        if response.status_code == 200:
            status = response.json()
            print(f"✅ Système chatbot accessible")
            print(f"   🤖 RAG chargé: {status.get('rag_loaded', False)}")
            print(f"   💬 Chatbot chargé: {status.get('chatbot_loaded', False)}")
            print(f"   🔑 Mistral configuré: {status.get('mistral_api_configured', False)}")
            print(f"   📚 Documents: {status.get('knowledge_base_documents', 0)}")
            results["Gen AI System"] = True
        else:
            print(f"❌ Système chatbot - Status {response.status_code}")
            results["Gen AI System"] = False
            
    except Exception as e:
        print(f"❌ Erreur système chatbot: {str(e)}")
        results["Gen AI System"] = False
    
    print()
    
    # Résumé final
    print("4️⃣ Résumé des Tests")
    print("-" * 40)
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    
    print(f"📊 Résultats: {passed_tests}/{total_tests} tests réussis")
    
    if passed_tests == total_tests:
        print("🎉 Tous les services sont opérationnels!")
        print("✅ Le pipeline complet Frontend → API → AI fonctionne!")
    elif passed_tests >= total_tests * 0.8:
        print("⚠️ La plupart des services fonctionnent")
        print("🔧 Quelques ajustements peuvent être nécessaires")
    else:
        print("❌ Plusieurs services rencontrent des problèmes")
        print("🛠️ Vérification et dépannage recommandés")
    
    print()
    print("🌐 Accès aux interfaces:")
    print(f"   • Frontend Streamlit: http://localhost:8501")
    print(f"   • API Gateway Docs: http://localhost:8000/api/v1/docs")
    print(f"   • Predictive AI Docs: http://localhost:8002/docs")
    print(f"   • Gen AI Assistant Docs: http://localhost:8003/docs")
    
    return results

if __name__ == "__main__":
    test_services()