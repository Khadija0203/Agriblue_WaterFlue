# Script de Test PowerShell pour Agriblue Data Collector
# Usage: .\run_tests.ps1

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "   AGRIBLUE - TESTS DU PIPELINE" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

$baseUrl = "http://localhost:8001"
$testsPassed = 0
$testsFailed = 0

# Fonction pour afficher les résultats
function Test-Endpoint {
    param(
        [string]$Name,
        [string]$Url,
        [string]$Method = "GET"
    )
    
    Write-Host "Test: $Name" -ForegroundColor Yellow
    Write-Host "URL: $Url" -ForegroundColor Gray
    
    try {
        $response = Invoke-RestMethod -Uri $Url -Method $Method -ErrorAction Stop
        Write-Host "✅ SUCCÈS" -ForegroundColor Green
        $response | ConvertTo-Json -Depth 5
        Write-Host "`n---`n" -ForegroundColor Gray
        return $true
    }
    catch {
        Write-Host "❌ ÉCHEC: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host "`n---`n" -ForegroundColor Gray
        return $false
    }
}

# TEST 1: Health Check
Write-Host "`n[TEST 1] Health Check`n" -ForegroundColor Cyan
if (Test-Endpoint -Name "Health Check" -Url "$baseUrl/health") {
    $testsPassed++
} else {
    $testsFailed++
}

# TEST 2: Météo Actuelle
Write-Host "`n[TEST 2] Collecteur Météo - Current`n" -ForegroundColor Cyan
if (Test-Endpoint -Name "Météo Actuelle" -Url "$baseUrl/weather/current?lat=46.5802&lon=0.3404") {
    $testsPassed++
} else {
    $testsFailed++
}

# TEST 3: Météo Prévisions
Write-Host "`n[TEST 3] Collecteur Météo - Forecast`n" -ForegroundColor Cyan
if (Test-Endpoint -Name "Prévisions Météo" -Url "$baseUrl/weather/forecast?lat=46.5802&lon=0.3404") {
    $testsPassed++
} else {
    $testsFailed++
}

# TEST 4: Type de Sol
Write-Host "`n[TEST 4] Collecteur Type de Sol`n" -ForegroundColor Cyan
if (Test-Endpoint -Name "Type de Sol" -Url "$baseUrl/soil/type?lat=46.5802&lon=0.3404") {
    $testsPassed++
} else {
    $testsFailed++
}

# TEST 5: Humidité du Sol
Write-Host "`n[TEST 5] Collecteur Humidité du Sol`n" -ForegroundColor Cyan
if (Test-Endpoint -Name "Humidité du Sol" -Url "$baseUrl/soil/moisture?lat=46.5802&lon=0.3404") {
    $testsPassed++
} else {
    $testsFailed++
}

# TEST 6: Réglementations
Write-Host "`n[TEST 6] Collecteur Réglementations`n" -ForegroundColor Cyan
if (Test-Endpoint -Name "Réglementations Poitiers" -Url "$baseUrl/regulations/poitiers") {
    $testsPassed++
} else {
    $testsFailed++
}

# TEST 7: Pipeline Complet (PRINCIPAL)
Write-Host "`n[TEST 7] 🎯 PIPELINE COMPLET - Collecte et Sauvegarde`n" -ForegroundColor Magenta
if (Test-Endpoint -Name "Pipeline Complet" -Url "$baseUrl/api/v1/data/poitiers/save") {
    $testsPassed++
    Write-Host "⭐ Pipeline complet exécuté avec succès!" -ForegroundColor Green
} else {
    $testsFailed++
    Write-Host "⚠️ Le pipeline complet a échoué" -ForegroundColor Red
}

# Résumé
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "           RÉSUMÉ DES TESTS" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "✅ Tests réussis: $testsPassed" -ForegroundColor Green
Write-Host "❌ Tests échoués: $testsFailed" -ForegroundColor Red
Write-Host "Total: $($testsPassed + $testsFailed)" -ForegroundColor Gray

if ($testsFailed -eq 0) {
    Write-Host "`n🎉 TOUS LES TESTS ONT RÉUSSI!" -ForegroundColor Green
    Write-Host "`nProchaine étape: Vérifier PostgreSQL" -ForegroundColor Yellow
    Write-Host "docker-compose exec postgres psql -U agriblue_user -d agriblue_db" -ForegroundColor Gray
} else {
    Write-Host "`n⚠️ Certains tests ont échoué. Vérifiez les logs:" -ForegroundColor Yellow
    Write-Host "docker-compose logs --tail=50 data-collector" -ForegroundColor Gray
}

Write-Host "`n========================================`n" -ForegroundColor Cyan
