#!/usr/bin/env python3
"""
Script de validation : vérifie que tous les composants compilent correctement
"""

import sys
from typing import List, Tuple

def test_import(module_name: str, description: str) -> Tuple[bool, str]:
    """Teste l'import d'un module"""
    try:
        __import__(module_name)
        return True, f"✅ {description}"
    except ImportError as e:
        return False, f"❌ {description}: {str(e)}"
    except Exception as e:
        return False, f"⚠️  {description}: {str(e)}"

def main():
    """Exécute tous les tests"""
    print("=" * 60)
    print("🧪 VALIDATION DATA-COLLECTOR MICROSERVICE")
    print("=" * 60)
    print()
    
    tests = [
        # Configuration
        ("app.config", "Configuration"),
        ("app.main", "Application FastAPI"),
        
        # Modèles
        ("app.models.base", "Modèles de base"),
        ("app.models.weather_data", "Modèles météo"),
        ("app.models.soil_data", "Modèles type de sol"),
        ("app.models.soil_moisture_data", "Modèles humidité sol"),
        ("app.models.regulation_data", "Modèles réglementations"),
        
        # Collecteurs
        ("app.collectors.weather_collector", "Collecteur météo (OpenWeather)"),
        ("app.collectors.soil_type_collector", "Collecteur type de sol (SoilGrids)"),
        ("app.collectors.soil_moisture_collector", "Collecteur humidité (Sentinel-1)"),
        
        # Routes
        ("app.api.weather_routes", "Routes météo"),
        ("app.api.soil_routes", "Routes type de sol"),
        ("app.api.soil_moisture_routes", "Routes humidité sol"),
        
        # Utils
        ("app.utils.logger", "Utilitaires logging"),
    ]
    
    results: List[Tuple[bool, str]] = []
    
    print("📦 Test des imports...")
    print("-" * 60)
    
    for module, description in tests:
        success, message = test_import(module, description)
        results.append((success, message))
        print(message)
    
    print()
    print("=" * 60)
    
    # Résumé
    total = len(results)
    passed = sum(1 for success, _ in results if success)
    failed = total - passed
    
    print(f"📊 RÉSULTAT: {passed}/{total} tests réussis")
    
    if failed > 0:
        print(f"❌ {failed} échec(s)")
        print()
        print("💡 Pour installer les dépendances manquantes:")
        print("   pip install -r requirements.txt")
        sys.exit(1)
    else:
        print("✅ Tous les tests ont réussi!")
        print()
        print("🚀 Pour démarrer l'application:")
        print("   python -m app.main")
        print()
        print("📚 Documentation API:")
        print("   http://localhost:8000/docs")
        sys.exit(0)

if __name__ == "__main__":
    main()
