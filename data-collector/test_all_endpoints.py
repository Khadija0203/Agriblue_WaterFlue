"""
Script de test complet pour tous les endpoints du Data Collector
Teste avec les vraies données de Poitiers
"""

import asyncio
import httpx
import json
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

BASE_URL = "http://localhost:8000"

# Résultats des tests
test_results = {}


async def test_endpoint(
    client: httpx.AsyncClient,
    name: str,
    url: str,
    method: str = "GET",
    requires_api_key: bool = False
) -> dict:
    """
    Teste un endpoint et retourne les résultats
    
    Returns:
        dict: {
            "success": bool,
            "status_code": int,
            "response_time": float,
            "data": dict or None,
            "error": str or None
        }
    """
    start_time = datetime.now()
    
    try:
        if method == "GET":
            response = await client.get(url, timeout=30.0)
        else:
            response = await client.post(url, timeout=30.0)
        
        elapsed = (datetime.now() - start_time).total_seconds()
        
        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "status_code": 200,
                "response_time": elapsed,
                "data": data,
                "error": None
            }
        else:
            return {
                "success": False,
                "status_code": response.status_code,
                "response_time": elapsed,
                "data": None,
                "error": response.text[:200]
            }
            
    except Exception as e:
        elapsed = (datetime.now() - start_time).total_seconds()
        return {
            "success": False,
            "status_code": 0,
            "response_time": elapsed,
            "data": None,
            "error": str(e)[:200]
        }


def print_test_header(title: str):
    """Affiche un en-tête de test"""
    console.print(f"\n{'='*70}", style="blue")
    console.print(f"  {title}", style="bold blue")
    console.print(f"{'='*70}", style="blue")


def print_test_result(name: str, result: dict):
    """Affiche le résultat d'un test"""
    if result["success"]:
        console.print(f"✅ {name}", style="bold green")
        console.print(f"   ⏱️  Temps de réponse: {result['response_time']:.2f}s", style="dim green")
        
        # Afficher un aperçu des données
        if result["data"]:
            data = result["data"]
            if "source" in data:
                console.print(f"   📡 Source: {data['source']}", style="dim cyan")
            if "location" in data:
                loc = data["location"]
                if isinstance(loc, dict) and "city" in loc:
                    console.print(f"   📍 Ville: {loc['city']}", style="dim cyan")
            if "current" in data:
                curr = data["current"]
                if isinstance(curr, dict) and "temperature" in curr:
                    console.print(f"   🌡️  Température: {curr['temperature']}°C", style="dim cyan")
            if "moisture_data" in data:
                moisture = data["moisture_data"]
                if isinstance(moisture, dict) and "root_zone_0_100cm" in moisture:
                    rz = moisture["root_zone_0_100cm"]
                    if isinstance(rz, dict) and "moisture_m3_m3" in rz:
                        console.print(f"   💧 Humidité: {rz['moisture_m3_m3']:.1%}", style="dim cyan")
    else:
        console.print(f"❌ {name}", style="bold red")
        console.print(f"   Status: {result['status_code']}", style="dim red")
        console.print(f"   Erreur: {result['error']}", style="dim red")


def save_sample_data(endpoint_name: str, data: dict):
    """Sauvegarde les données d'exemple dans un fichier JSON"""
    import os
    
    # Créer le dossier samples s'il n'existe pas
    samples_dir = "samples"
    os.makedirs(samples_dir, exist_ok=True)
    
    # Nom du fichier
    filename = f"{samples_dir}/{endpoint_name.replace('/', '_').replace(' ', '_')}.json"
    
    # Sauvegarder
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    console.print(f"   💾 Sample sauvegardé: {filename}", style="dim yellow")


async def main():
    """Lance tous les tests"""
    
    console.print("\n🧪 Tests complets Data Collector - Poitiers", style="bold blue")
    console.print("=" * 70, style="blue")
    console.print(f"🕐 Début des tests: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", style="cyan")
    console.print(f"🌐 URL de base: {BASE_URL}", style="cyan")
    console.print("=" * 70, style="blue")
    
    async with httpx.AsyncClient() as client:
        
        # =====================================================================
        # TESTS DE BASE (pas de clé API requise)
        # =====================================================================
        
        print_test_header("1️⃣ Tests de base (sans clé API)")
        
        # Test 1.1 : Root endpoint
        result = await test_endpoint(client, "Root endpoint", f"{BASE_URL}/")
        test_results["root"] = result
        print_test_result("Root endpoint", result)
        if result["success"]:
            save_sample_data("root", result["data"])
        
        # Test 1.2 : Health check
        result = await test_endpoint(client, "Health check", f"{BASE_URL}/health")
        test_results["health"] = result
        print_test_result("Health check", result)
        if result["success"]:
            save_sample_data("health", result["data"])
        
        # Test 1.3 : Configuration Poitiers
        result = await test_endpoint(
            client, 
            "Config Poitiers", 
            f"{BASE_URL}/api/v1/config/poitiers"
        )
        test_results["config_poitiers"] = result
        print_test_result("Config Poitiers", result)
        if result["success"]:
            save_sample_data("config_poitiers", result["data"])
        
        # =====================================================================
        # TESTS SOL (Type de sol - pas de clé API, Humidité - clé requise)
        # =====================================================================
        
        print_test_header("2️⃣ Tests collecte de données SOL")
        
        # Test 2.1 : Type de sol générique
        result = await test_endpoint(
            client,
            "Type de sol (générique)",
            f"{BASE_URL}/api/v1/soil/type?latitude=46.5802&longitude=0.3404"
        )
        test_results["soil_type_generic"] = result
        print_test_result("Type de sol (générique)", result)
        if result["success"]:
            save_sample_data("soil_type_generic", result["data"])
        
        # Test 2.2 : Type de sol Poitiers
        result = await test_endpoint(
            client,
            "Type de sol (Poitiers)",
            f"{BASE_URL}/api/v1/soil/poitiers/type"
        )
        test_results["soil_type_poitiers"] = result
        print_test_result("Type de sol (Poitiers)", result)
        if result["success"]:
            save_sample_data("soil_type_poitiers", result["data"])
        
        # Test 2.3 : Humidité du sol générique
        result = await test_endpoint(
            client,
            "Humidité du sol (générique)",
            f"{BASE_URL}/api/v1/soil/moisture?latitude=46.5802&longitude=0.3404",
            requires_api_key=True
        )
        test_results["soil_moisture_generic"] = result
        print_test_result("Humidité du sol (générique)", result)
        if result["success"]:
            save_sample_data("soil_moisture_generic", result["data"])
        
        # Test 2.4 : Humidité du sol Poitiers
        result = await test_endpoint(
            client,
            "Humidité du sol (Poitiers)",
            f"{BASE_URL}/api/v1/soil/poitiers/moisture",
            requires_api_key=True
        )
        test_results["soil_moisture_poitiers"] = result
        print_test_result("Humidité du sol (Poitiers)", result)
        if result["success"]:
            save_sample_data("soil_moisture_poitiers", result["data"])
        
        # =====================================================================
        # TESTS MÉTÉO (clé API requise)
        # =====================================================================
        
        print_test_header("3️⃣ Tests collecte de données MÉTÉO")
        
        # Test 3.1 : Météo actuelle générique
        result = await test_endpoint(
            client,
            "Météo actuelle (générique)",
            f"{BASE_URL}/api/v1/weather/current?latitude=46.5802&longitude=0.3404",
            requires_api_key=True
        )
        test_results["weather_current_generic"] = result
        print_test_result("Météo actuelle (générique)", result)
        if result["success"]:
            save_sample_data("weather_current_generic", result["data"])
        
        # Test 3.2 : Météo actuelle Poitiers
        result = await test_endpoint(
            client,
            "Météo actuelle (Poitiers)",
            f"{BASE_URL}/api/v1/weather/poitiers/current",
            requires_api_key=True
        )
        test_results["weather_current_poitiers"] = result
        print_test_result("Météo actuelle (Poitiers)", result)
        if result["success"]:
            save_sample_data("weather_current_poitiers", result["data"])
        
        # Test 3.3 : Prévisions météo génériques
        result = await test_endpoint(
            client,
            "Prévisions météo (générique)",
            f"{BASE_URL}/api/v1/weather/forecast?latitude=46.5802&longitude=0.3404",
            requires_api_key=True
        )
        test_results["weather_forecast_generic"] = result
        print_test_result("Prévisions météo (générique)", result)
        if result["success"]:
            save_sample_data("weather_forecast_generic", result["data"])
        
        # Test 3.4 : Prévisions météo Poitiers
        result = await test_endpoint(
            client,
            "Prévisions météo (Poitiers)",
            f"{BASE_URL}/api/v1/weather/poitiers/forecast",
            requires_api_key=True
        )
        test_results["weather_forecast_poitiers"] = result
        print_test_result("Prévisions météo (Poitiers)", result)
        if result["success"]:
            save_sample_data("weather_forecast_poitiers", result["data"])
    
    # =========================================================================
    # RÉSUMÉ FINAL
    # =========================================================================
    
    console.print("\n" + "=" * 70, style="blue")
    console.print("📊 RÉSUMÉ DES TESTS", style="bold blue")
    console.print("=" * 70, style="blue")
    
    # Créer un tableau récapitulatif
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Endpoint", style="cyan", width=35)
    table.add_column("Statut", justify="center", width=10)
    table.add_column("Temps", justify="right", width=10)
    table.add_column("Clé API", justify="center", width=10)
    
    endpoints_info = [
        ("Root endpoint", test_results["root"], "❌"),
        ("Health check", test_results["health"], "❌"),
        ("Config Poitiers", test_results["config_poitiers"], "❌"),
        ("Type de sol (générique)", test_results["soil_type_generic"], "❌"),
        ("Type de sol (Poitiers)", test_results["soil_type_poitiers"], "❌"),
        ("Humidité sol (générique)", test_results["soil_moisture_generic"], "🔑"),
        ("Humidité sol (Poitiers)", test_results["soil_moisture_poitiers"], "🔑"),
        ("Météo actuelle (générique)", test_results["weather_current_generic"], "🔑"),
        ("Météo actuelle (Poitiers)", test_results["weather_current_poitiers"], "🔑"),
        ("Prévisions météo (générique)", test_results["weather_forecast_generic"], "🔑"),
        ("Prévisions météo (Poitiers)", test_results["weather_forecast_poitiers"], "🔑"),
    ]
    
    for name, result, auth in endpoints_info:
        status_icon = "✅" if result["success"] else "❌"
        time_str = f"{result['response_time']:.2f}s" if result["response_time"] > 0 else "N/A"
        table.add_row(name, status_icon, time_str, auth)
    
    console.print(table)
    
    # Statistiques
    total = len(test_results)
    passed = sum(1 for r in test_results.values() if r["success"])
    failed = total - passed
    
    console.print(f"\n✅ Tests réussis: {passed}/{total}", style="bold green")
    if failed > 0:
        console.print(f"❌ Tests échoués: {failed}/{total}", style="bold red")
        
        # Détails des échecs
        console.print("\n⚠️  Détails des échecs:", style="yellow")
        for name, result in test_results.items():
            if not result["success"]:
                console.print(f"  • {name}: {result['error']}", style="dim red")
        
        console.print("\n💡 Vérifiez vos clés API dans le fichier .env", style="yellow")
    else:
        console.print("\n🎉 TOUS LES TESTS ONT RÉUSSI !", style="bold green")
        console.print("✨ Le Data Collector fonctionne parfaitement avec les vraies données !", style="green")
    
    # Temps total
    console.print(f"\n🕐 Fin des tests: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", style="cyan")
    console.print("=" * 70, style="blue")
    
    # Informations sur les samples
    console.print("\n💾 Samples de données sauvegardés dans le dossier 'samples/'", style="yellow")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n⚠️  Tests interrompus par l'utilisateur", style="yellow")
    except Exception as e:
        console.print(f"\n❌ Erreur lors des tests: {str(e)}", style="bold red")
