#!/bin/bash

# Script de développement - Utilitaires pour le développement local

# Couleurs pour les messages
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

function print_header() {
    echo -e "${GREEN}🌱 AgriBlue WaterFlue - $1${NC}"
}

function print_info() {
    echo -e "${YELLOW}ℹ️  $1${NC}"
}

function print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Menu principal
function show_menu() {
    echo ""
    print_header "Menu de développement"
    echo ""
    echo "1. Démarrer tous les services"
    echo "2. Arrêter tous les services"
    echo "3. Voir les logs (tous)"
    echo "4. Voir les logs d'un service spécifique"
    echo "5. Reconstruire les images"
    echo "6. Nettoyer les volumes"
    echo "7. État des services"
    echo "8. Accéder au shell d'un service"
    echo "9. Exécuter les tests"
    echo "10. Initialiser la base de données"
    echo "0. Quitter"
    echo ""
}

# Démarrer les services
function start_services() {
    print_info "Démarrage des services..."
    docker-compose up -d
    echo ""
    docker-compose ps
}

# Arrêter les services
function stop_services() {
    print_info "Arrêt des services..."
    docker-compose down
}

# Voir les logs
function view_logs() {
    print_info "Affichage des logs (Ctrl+C pour quitter)..."
    docker-compose logs -f
}

# Logs d'un service spécifique
function view_service_logs() {
    echo "Services disponibles:"
    echo "1. data-collector"
    echo "2. predictive-ai"
    echo "3. gen-ai-assistant"
    echo "4. api-gateway"
    echo "5. frontend"
    echo "6. postgres"
    read -p "Choisir un service (1-6): " service_choice
    
    case $service_choice in
        1) SERVICE="data-collector" ;;
        2) SERVICE="predictive-ai" ;;
        3) SERVICE="gen-ai-assistant" ;;
        4) SERVICE="api-gateway" ;;
        5) SERVICE="frontend" ;;
        6) SERVICE="postgres" ;;
        *) print_error "Choix invalide"; return ;;
    esac
    
    print_info "Logs de $SERVICE..."
    docker-compose logs -f $SERVICE
}

# Reconstruire les images
function rebuild_images() {
    print_info "Reconstruction des images..."
    docker-compose build --no-cache
}

# Nettoyer les volumes
function clean_volumes() {
    read -p "⚠️  Supprimer tous les volumes (données perdues) ? (y/N): " confirm
    if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
        print_info "Nettoyage des volumes..."
        docker-compose down -v
        print_info "Volumes supprimés"
    else
        print_info "Annulé"
    fi
}

# État des services
function services_status() {
    print_info "État des services:"
    docker-compose ps
}

# Accéder au shell
function access_shell() {
    echo "Services disponibles:"
    echo "1. data-collector"
    echo "2. predictive-ai"
    echo "3. gen-ai-assistant"
    echo "4. api-gateway"
    echo "5. postgres"
    read -p "Choisir un service (1-5): " service_choice
    
    case $service_choice in
        1) SERVICE="data-collector" ;;
        2) SERVICE="predictive-ai" ;;
        3) SERVICE="gen-ai-assistant" ;;
        4) SERVICE="api-gateway" ;;
        5) SERVICE="postgres" ;;
        *) print_error "Choix invalide"; return ;;
    esac
    
    print_info "Connexion à $SERVICE..."
    if [ "$SERVICE" = "postgres" ]; then
        docker-compose exec $SERVICE psql -U agriblue_user -d agriblue_db
    else
        docker-compose exec $SERVICE /bin/bash
    fi
}

# Exécuter les tests
function run_tests() {
    echo "Tests de quel service?"
    echo "1. data-collector"
    echo "2. predictive-ai"
    echo "3. gen-ai-assistant"
    echo "4. api-gateway"
    read -p "Choisir (1-4): " service_choice
    
    case $service_choice in
        1) SERVICE="data-collector" ;;
        2) SERVICE="predictive-ai" ;;
        3) SERVICE="gen-ai-assistant" ;;
        4) SERVICE="api-gateway" ;;
        *) print_error "Choix invalide"; return ;;
    esac
    
    print_info "Exécution des tests de $SERVICE..."
    docker-compose exec $SERVICE pytest tests/ -v
}

# Initialiser la base de données
function init_database() {
    print_info "Initialisation de la base de données..."
    docker-compose exec postgres psql -U agriblue_user -d agriblue_db -f /docker-entrypoint-initdb.d/01-init-schema.sql
}

# Boucle principale
while true; do
    show_menu
    read -p "Choisir une option: " choice
    
    case $choice in
        1) start_services ;;
        2) stop_services ;;
        3) view_logs ;;
        4) view_service_logs ;;
        5) rebuild_images ;;
        6) clean_volumes ;;
        7) services_status ;;
        8) access_shell ;;
        9) run_tests ;;
        10) init_database ;;
        0) print_info "Au revoir!"; exit 0 ;;
        *) print_error "Option invalide" ;;
    esac
    
    echo ""
    read -p "Appuyez sur Entrée pour continuer..."
done
