"""
Collecteur de réglementations d'eau (restrictions sécheresse)
via l'API VigiEau (data.gouv.fr) - remplaçant officiel de Propluvia

VigiEau expose les données de restrictions d'eau en temps réel via data.gouv.fr
"""

import httpx
from loguru import logger
from datetime import datetime, timedelta, date
from typing import Optional, Dict, Any, List

from app.models.regulation_data import (
    RegulationResponse,
    DepartmentRegulation,
    RestrictionLevel,
    RestrictionType,
    RestrictionDetail,
    RegulationSource
)
from app.models.base import LocationModel
from app.utils.logger import log_execution_time


class RegulationCollector:
    """
    Collecteur pour récupérer les restrictions d'eau depuis l'Open Data VigiEau
    
    Sources de données :
    - GeoJSON des zones d'alerte en cours (mise à jour quotidienne)
    - CSV des arrêtés par département
    
    Documentation : https://www.data.gouv.fr/fr/datasets/donnee-secheresse-vigieau/
    """
    
    def __init__(self):
        # URL des ressources VigiEau (hébergées sur OVH Cloud)
        # GeoJSON des zones avec arrêtés en vigueur pour l'année en cours
        # Source: https://www.data.gouv.fr/fr/datasets/donnee-secheresse-vigieau/
        self.geojson_zones_url = "https://regleau.s3.gra.perf.cloud.ovh.net/geojson/zones_geojson_2025.zip"
        
        # Alternatif: CSV des arrêtés 2024 (plus simple à parser, pas de ZIP)
        self.csv_arretes_url = "https://static.data.gouv.fr/resources/donnee-secheresse-vigieau/20251001-060039/arretes-2024.csv"
        
        self.timeout = 30.0
        self.cache: Dict[str, tuple[Any, datetime]] = {}
        self.cache_duration = timedelta(hours=24)  # Cache 24h (données mises à jour 1x/jour)
    
    @log_execution_time
    async def get_regulations_by_department(
        self,
        department: str,
        department_name: Optional[str] = None
    ) -> RegulationResponse:
        """
        Récupère les restrictions d'eau pour un département
        
        Args:
            department: Numéro de département (ex: "86" pour Vienne)
            department_name: Nom du département (optionnel)
            
        Returns:
            RegulationResponse avec les restrictions en vigueur
        """
        # Vérifier le cache
        cache_key = f"dept_{department}"
        if cache_key in self.cache:
            cached_data, cached_time = self.cache[cache_key]
            if datetime.now() - cached_time < self.cache_duration:
                logger.info(f"📦 Réglementations servies depuis le cache pour département {department}")
                return cached_data
        
        try:
            # Récupérer les données CSV des arrêtés
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                logger.info(f"🌐 Récupération des restrictions VigiEau pour département {department}")
                
                response = await client.get(self.csv_arretes_url)
                response.raise_for_status()
                csv_text = response.text
                
                # Parser le CSV et filtrer pour le département
                department_zones = self._parse_csv_arretes(csv_text, department)
                
                if not department_zones:
                    logger.warning(f"⚠️ Aucune restriction trouvée pour le département {department}")
                    return self._create_no_restriction_response(department, department_name)
                
                # Extraire les informations de restrictions
                regulation = self._parse_department_restrictions(
                    department_zones,
                    department,
                    department_name
                )
                
                # Créer le résumé et déterminer si irrigation autorisée
                summary = self._generate_summary(regulation)
                irrigation_allowed = self._check_irrigation_allowed(regulation)
                recommended_actions = self._generate_recommendations(regulation)
                
                result = RegulationResponse(
                    source="vigieau",
                    location={
                        "city": department_name or f"Département {department}",
                        "latitude": 0.0,
                        "longitude": 0.0,
                        "department": department,
                        "department_name": department_name
                    },
                    regulation=regulation,
                    summary=summary,
                    irrigation_allowed=irrigation_allowed,
                    recommended_actions=recommended_actions
                )
                
                # Mettre en cache
                self.cache[cache_key] = (result, datetime.now())
                
                logger.success(
                    f"✅ Réglementations récupérées : {department_name or department} - "
                    f"Niveau {regulation.current_level.value}"
                )
                
                return result
                
        except httpx.HTTPError as e:
            logger.error(f"❌ Erreur HTTP VigiEau: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Erreur récupération réglementations: {str(e)}")
            raise
    
    def _parse_csv_arretes(
        self,
        csv_text: str,
        department: str
    ) -> List[Dict[str, Any]]:
        """
        Parse le CSV des arrêtés et filtre pour un département
        
        Args:
            csv_text: Contenu du fichier CSV
            department: Numéro de département
            
        Returns:
            Liste des arrêtés concernant le département
        """
        import csv
        from io import StringIO
        
        arretes = []
        reader = csv.DictReader(StringIO(csv_text), delimiter=';')
        
        for row in reader:
            # Filtrer par département
            dept = row.get('numero_departement', '')
            if dept == department:
                arretes.append(row)
        
        return arretes
    
    def _parse_department_restrictions(
        self,
        arretes: List[Dict[str, Any]],
        department: str,
        department_name: Optional[str]
    ) -> DepartmentRegulation:
        """
        Parse les restrictions depuis les arrêtés CSV pour créer un DepartmentRegulation
        
        Args:
            arretes: Liste des arrêtés du département
            department: Numéro de département
            department_name: Nom du département
            
        Returns:
            DepartmentRegulation avec toutes les restrictions
        """
        # Déterminer le niveau maximum de restriction
        max_level = RestrictionLevel.NONE
        
        for arrete in arretes:
            # Récupérer le niveau d'alerte depuis le CSV
            # Colonnes possibles: 'niveau_gravite', 'gravite', 'alerte_niveau'
            niveau = arrete.get('niveau_gravite', arrete.get('gravite', '')).lower()
            
            # Mapper le niveau VigiEau vers notre enum
            level = self._map_alert_level(niveau)
            
            if level.value > max_level.value:
                max_level = level
        
        # Créer les restrictions détaillées par type d'usage selon le niveau max
        usage_restrictions = self._create_usage_restrictions(max_level, {})
        
        # Créer la source VigiEau
        sources = [
            RegulationSource(
                name="VigiEau",
                url=self.csv_arretes_url,
                last_updated=datetime.now(),
                reliability="official"
            )
        ]
        
        cache_expires = datetime.now() + self.cache_duration
        
        return DepartmentRegulation(
            department=department,
            department_name=department_name or f"Département {department}",
            current_level=max_level,
            restrictions=usage_restrictions,
            sources=sources,
            cache_expires_at=cache_expires
        )
    
    def _map_alert_level(self, niveau: str) -> RestrictionLevel:
        """
        Mappe le niveau d'alerte VigiEau vers notre enum
        
        VigiEau utilise : vigilance, alerte, alerte renforcée, crise
        """
        niveau_lower = niveau.lower().strip()
        
        mapping = {
            "vigilance": RestrictionLevel.VIGILANCE,
            "alerte": RestrictionLevel.ALERTE,
            "alerte renforcée": RestrictionLevel.ALERTE_RENFORCEE,
            "alerte_renforcee": RestrictionLevel.ALERTE_RENFORCEE,
            "crise": RestrictionLevel.CRISE,
            "": RestrictionLevel.NONE
        }
        
        return mapping.get(niveau_lower, RestrictionLevel.NONE)
    
    def _create_usage_restrictions(
        self,
        level: RestrictionLevel,
        restrictions_data: Dict[str, Any]
    ) -> List[RestrictionDetail]:
        """
        Crée les restrictions par type d'usage selon le niveau d'alerte
        
        Basé sur les préconisations du Guide Sécheresse national
        """
        restrictions = []
        
        if level == RestrictionLevel.NONE:
            # Pas de restrictions
            return []
        
        # ARROSAGE JARDINS
        if level == RestrictionLevel.VIGILANCE:
            restrictions.append(RestrictionDetail(
                level=level,
                type=RestrictionType.ARROSAGE_JARDINS,
                description="Arrosage autorisé de 20h à 8h uniquement",
                time_slots="20:00-08:00"
            ))
        elif level == RestrictionLevel.ALERTE:
            restrictions.append(RestrictionDetail(
                level=level,
                type=RestrictionType.ARROSAGE_JARDINS,
                description="Arrosage limité : 2 jours/semaine de 20h à 8h",
                time_slots="20:00-08:00",
                days_allowed="Mercredi, Samedi"
            ))
        elif level in [RestrictionLevel.ALERTE_RENFORCEE, RestrictionLevel.CRISE]:
            restrictions.append(RestrictionDetail(
                level=level,
                type=RestrictionType.ARROSAGE_JARDINS,
                description="Arrosage interdit sauf potagers et jeunes plantations avec arrosoir"
            ))
        
        # LAVAGE VÉHICULES
        if level in [RestrictionLevel.VIGILANCE, RestrictionLevel.ALERTE]:
            restrictions.append(RestrictionDetail(
                level=level,
                type=RestrictionType.LAVAGE_VEHICULES,
                description="Lavage en station avec système haute pression recommandé"
            ))
        elif level in [RestrictionLevel.ALERTE_RENFORCEE, RestrictionLevel.CRISE]:
            restrictions.append(RestrictionDetail(
                level=level,
                type=RestrictionType.LAVAGE_VEHICULES,
                description="Lavage véhicules interdit sauf stations professionnelles avec recyclage"
            ))
        
        # REMPLISSAGE PISCINES
        if level in [RestrictionLevel.ALERTE, RestrictionLevel.ALERTE_RENFORCEE, RestrictionLevel.CRISE]:
            restrictions.append(RestrictionDetail(
                level=level,
                type=RestrictionType.REMPLISSAGE_PISCINES,
                description="Remplissage piscines privées interdit (remise à niveau max 5cm autorisée)"
            ))
        
        return restrictions
    
    def _create_no_restriction_response(
        self,
        department: str,
        department_name: Optional[str]
    ) -> RegulationResponse:
        """Crée une réponse pour un département sans restriction"""
        sources = [
            RegulationSource(
                name="VigiEau",
                url=self.csv_arretes_url,
                last_updated=datetime.now(),
                reliability="official"
            )
        ]
        
        cache_expires = datetime.now() + self.cache_duration
        
        regulation = DepartmentRegulation(
            department=department,
            department_name=department_name or f"Département {department}",
            current_level=RestrictionLevel.NONE,
            restrictions=[],
            sources=sources,
            cache_expires_at=cache_expires
        )
        
        return RegulationResponse(
            source="vigieau",
            location={
                "city": department_name or f"Département {department}",
                "latitude": 0.0,
                "longitude": 0.0,
                "department": department,
                "department_name": department_name
            },
            regulation=regulation,
            summary=f"Aucune restriction d'eau en vigueur pour le département {department}",
            irrigation_allowed=True,
            recommended_actions=["Usage normal de l'eau autorisé", "Continuer à surveiller les bulletins VigiEau"]
        )


    def _generate_summary(self, regulation: DepartmentRegulation) -> str:
        """Génère un résumé textuel de la situation"""
        level_names = {
            RestrictionLevel.NONE: "aucune restriction",
            RestrictionLevel.VIGILANCE: "vigilance",
            RestrictionLevel.ALERTE: "alerte",
            RestrictionLevel.ALERTE_RENFORCEE: "alerte renforcée",
            RestrictionLevel.CRISE: "crise"
        }
        
        level_name = level_names.get(regulation.current_level, "inconnu")
        num_restrictions = len(regulation.restrictions)
        
        if regulation.current_level == RestrictionLevel.NONE:
            return f"Aucune restriction d'eau en vigueur pour {regulation.department_name}"
        
        return f"Niveau {level_name} pour {regulation.department_name} avec {num_restrictions} restriction(s) active(s)"
    
    def _check_irrigation_allowed(self, regulation: DepartmentRegulation) -> bool:
        """Vérifie si l'irrigation est autorisée (même avec restrictions)"""
        if regulation.current_level == RestrictionLevel.NONE:
            return True
        
        # Vérifier s'il y a des restrictions d'irrigation
        for restriction in regulation.restrictions:
            if restriction.type == RestrictionType.ARROSAGE_JARDINS:
                # Si time_slots défini, irrigation autorisée dans ces créneaux
                if restriction.time_slots:
                    return True
                # Sinon c'est probablement interdit
                return False
        
        # Pas de restriction spécifique = autorisé
        return True
    
    def _generate_recommendations(self, regulation: DepartmentRegulation) -> List[str]:
        """Génère des recommandations selon le niveau d'alerte"""
        if regulation.current_level == RestrictionLevel.NONE:
            return [
                "Usage normal de l'eau autorisé",
                "Continuer à surveiller les bulletins VigiEau"
            ]
        
        recommendations = [
            "Consulter régulièrement les arrêtés préfectoraux",
            "Privilégier les usages essentiels",
            "Optimiser l'irrigation avec des systèmes goutte-à-goutte"
        ]
        
        if regulation.current_level in [RestrictionLevel.ALERTE_RENFORCEE, RestrictionLevel.CRISE]:
            recommendations.extend([
                "Réduire drastiquement votre consommation d'eau",
                "Reporter les activités non essentielles",
                "Signaler tout gaspillage d'eau aux autorités"
            ])
        
        return recommendations


# Instance globale
regulation_collector = RegulationCollector()
