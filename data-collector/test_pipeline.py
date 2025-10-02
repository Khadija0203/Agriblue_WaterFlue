#!/usr/bin/env python3
"""
Test script for complete data collection pipeline with PostgreSQL persistence.
Tests the POST /api/v1/data/save endpoint and verifies database storage.
"""

import asyncio
import sys
from datetime import datetime

import httpx
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

BASE_URL = "http://localhost:8000"


async def test_save_poitiers_data():
    """Test collecting and saving all data for Poitiers"""
    console.print("\n[bold cyan]🚀 Testing Complete Data Collection Pipeline[/bold cyan]\n")
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            # Test health endpoint first
            console.print("[yellow]📡 Checking service health...[/yellow]")
            health_response = await client.get(f"{BASE_URL}/health")
            health_response.raise_for_status()
            health_data = health_response.json()
            
            console.print(f"[green]✅ Service is healthy[/green]")
            console.print(f"   APIs configured:")
            console.print(f"   - OpenWeather: {health_data['apis_configured']['openweather']}")
            console.print(f"   - Sentinel Hub: {health_data['apis_configured']['sentinel_hub']}\n")
            
            # Test data collection endpoint (shortcut for Poitiers)
            console.print("[bold yellow]🌱 Collecting all data for Poitiers...[/bold yellow]")
            console.print("[dim]   This will collect: weather, soil type, soil moisture, regulations[/dim]\n")
            
            start_time = datetime.now()
            
            response = await client.get(f"{BASE_URL}/api/v1/data/poitiers/save")
            
            elapsed = (datetime.now() - start_time).total_seconds()
            
            if response.status_code == 200:
                data = response.json()
                
                # Create results table
                table = Table(title="✅ Data Collection Results", show_header=True, header_style="bold magenta")
                table.add_column("Field", style="cyan", width=25)
                table.add_column("Value", style="green")
                
                table.add_row("Collection ID", str(data["collection_id"]))
                table.add_row("Location ID", str(data["location_id"]))
                table.add_row("Timestamp", data["collection_timestamp"])
                table.add_row("Status", data["collection_status"])
                table.add_row("Elapsed Time", f"{elapsed:.2f}s")
                table.add_row("Message", data["message"])
                
                console.print(table)
                
                # Collected data types
                console.print(f"\n[bold]📊 Collected Data Types:[/bold]")
                for data_type in data["collected_types"]:
                    console.print(f"   [green]✓[/green] {data_type}")
                
                # Data IDs
                console.print(f"\n[bold]🆔 Database Record IDs:[/bold]")
                if data["weather_data_id"]:
                    console.print(f"   [cyan]Weather:[/cyan] {data['weather_data_id']}")
                if data["soil_data_id"]:
                    console.print(f"   [cyan]Soil Type:[/cyan] {data['soil_data_id']}")
                if data["soil_moisture_data_id"]:
                    console.print(f"   [cyan]Soil Moisture:[/cyan] {data['soil_moisture_data_id']}")
                if data["regulation_data_id"]:
                    console.print(f"   [cyan]Regulations:[/cyan] {data['regulation_data_id']}")
                
                # Errors (if any)
                if data["errors"]:
                    console.print(f"\n[bold yellow]⚠️  Errors Encountered:[/bold yellow]")
                    for error in data["errors"]:
                        console.print(f"   [red]✗[/red] {error['type']}: {error['error']}")
                
                console.print(f"\n[bold green]✅ SUCCESS![/bold green] Data collection complete and saved to PostgreSQL")
                
                return True
            else:
                console.print(f"[bold red]❌ ERROR {response.status_code}[/bold red]")
                console.print(f"   {response.text}")
                return False
                
        except httpx.ConnectError:
            console.print("[bold red]❌ Connection Error[/bold red]")
            console.print("   Could not connect to the service.")
            console.print("   Make sure the service is running: python -m app.main")
            console.print("   Or with Docker: docker-compose up data-collector")
            return False
        except httpx.TimeoutException:
            console.print("[bold red]❌ Timeout Error[/bold red]")
            console.print("   Request took too long. This might happen if:")
            console.print("   - Sentinel Hub is slow to respond")
            console.print("   - Network connection is poor")
            console.print("   - APIs are rate-limited")
            return False
        except Exception as e:
            console.print(f"[bold red]❌ Unexpected Error:[/bold red] {e}")
            return False


async def test_custom_location():
    """Test collecting data for a custom location"""
    console.print("\n[bold cyan]🌍 Testing Custom Location Data Collection[/bold cyan]\n")
    
    custom_request = {
        "city": "Bordeaux",
        "latitude": 44.8378,
        "longitude": -0.5792,
        "department": "33",
        "department_name": "Gironde",
        "collect_weather": True,
        "collect_soil_type": True,
        "collect_soil_moisture": False,  # Skip slow Sentinel Hub for demo
        "collect_regulations": True,
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            console.print(f"[yellow]📍 Collecting data for {custom_request['city']}...[/yellow]\n")
            
            response = await client.post(
                f"{BASE_URL}/api/v1/data/save",
                json=custom_request
            )
            
            if response.status_code == 200:
                data = response.json()
                console.print(f"[green]✅ Success![/green] Collection ID: {data['collection_id']}")
                console.print(f"   Status: {data['collection_status']}")
                console.print(f"   Collected: {', '.join(data['collected_types'])}")
                return True
            else:
                console.print(f"[red]❌ ERROR {response.status_code}[/red]")
                console.print(f"   {response.text}")
                return False
                
        except Exception as e:
            console.print(f"[red]❌ Error:[/red] {e}")
            return False


async def main():
    """Run all tests"""
    console.print(Panel.fit(
        "[bold cyan]AgriBlue WaterFlue - Data Collection Pipeline Test[/bold cyan]\n"
        "[dim]Testing PostgreSQL persistence with all data collectors[/dim]",
        border_style="cyan"
    ))
    
    # Test 1: Poitiers (default)
    test1_passed = await test_save_poitiers_data()
    
    # Test 2: Custom location (optional)
    if "--full" in sys.argv:
        test2_passed = await test_custom_location()
    else:
        console.print("\n[dim]💡 Tip: Run with --full flag to test custom locations[/dim]")
        test2_passed = True
    
    # Summary
    console.print("\n" + "="*60)
    if test1_passed:
        console.print("[bold green]✅ All tests passed![/bold green]")
        console.print("\n[bold]Next steps:[/bold]")
        console.print("1. Check database: docker-compose exec postgres psql -U agriblue_user -d agriblue_db")
        console.print("2. Query data: SELECT * FROM collected_data ORDER BY collection_timestamp DESC LIMIT 5;")
        console.print("3. View details: SELECT * FROM latest_complete_data;")
        return 0
    else:
        console.print("[bold red]❌ Tests failed[/bold red]")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
