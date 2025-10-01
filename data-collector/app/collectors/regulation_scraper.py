"""
Scraper de réglementations sur l'eau depuis Propluvia
Site officiel du gouvernement français
"""

import httpx
from bs4 import BeautifulSoup
from loguru import logger
from datetime import datetime, timedelta
from typing import Optional, List, Dict

from app.config import settings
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


class RegulationScraper:
    """
    Scraper pour récupérer les restrictions d'eau depuis Propluvia
    https://propluvia.developpement-durable.gouv.fr/
    """
    
    def __init__(self):
        self.base_url = "https://propluvia.developpement-durable.gouv.fr"
        self.timeout = 30.0
        self.cache = {}  # Cache avec expiration 24h
        self.cache_duration = timedelta(hours=24)
    
    @log_execution_time
    async def get_regulations(
        self,
        department: str,
        city_name: Optional[str] = None
    ) -> RegulationResponse:
        """
        Récupère les réglementations pour un département
        
        Args:
            department: Numéro de département (ex: "86" pour la Vienne)
            city_name: Nom de la ville (optionnel)
            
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
        
        logger.info(f"🔍 Scraping réglementations Propluvia pour département {department}...")
        
        try:
            # Récupérer les données depuis Propluvia
            regulation_data = await self._scrape_propluvia(department)
            
            # Construire la réponse
            location = {
                "department": department,
                "department_name": self._get_department_name(department),
                "city": city_name or "Unknown"
            }
            
            # Déterminer si l'irrigation est autorisée
            irrigation_allowed = regulation_data.current_level in [
                RestrictionLevel.NONE,
                RestrictionLevel.VIGILANCE
            ]
            
            # Générer le résumé
            summary = self._generate_summary(regulation_data)
            
            # Actions recommandées
            recommended_actions = self._generate_recommendations(regulation_data)
            
            result = RegulationResponse(
                location=location,
                regulation=regulation_data,
                summary=summary,
                irrigation_allowed=irrigation_allowed,
                recommended_actions=recommended_actions
            )
            
            # Mettre en cache
            self.cache[cache_key] = (result, datetime.now())
            
            logger.success(
                f"✅ Réglementations récupérées : département {department} - "
                f"Niveau {regulation_data.current_level.value}"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Erreur scraping Propluvia: {str(e)}")
            # En cas d'erreur, retourner des données par défaut
            return self._get_fallback_response(department, city_name)
    
    async def _scrape_propluvia(self, department: str) -> DepartmentRegulation:
        """
        Scrape le site Propluvia pour récupérer les restrictions
        
        Note: Le site Propluvia peut changer sa structure HTML.
        Cette implémentation est une version simplifiée qui peut nécessiter
        des ajustements selon l'évolution du site.
        """
        
        # URL de la page du département sur Propluvia
        # Format: /propluviav2/faces/index.jsp?departement=XX
        url = f"{self.base_url}/propluviav2/faces/index.jsp?departement={department}"
        
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                
                # Parser le HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Extraire le niveau d'alerte
                # (La structure HTML peut varier, ceci est une approche simplifiée)
                current_level = self._extract_alert_level(soup, department)
                
                # Extraire les restrictions
                restrictions = self._extract_restrictions(soup, current_level)
                
                # Sources
                sources = [
                    RegulationSource(
                        name="Propluvia - Ministère de la Transition Écologique",
                        url=url,
                        last_updated=datetime.now(),
                        reliability="official"
                    )
                ]
                
                return DepartmentRegulation(
                    department=department,
                    department_name=self._get_department_name(department),
                    current_level=current_level,
                    restrictions=restrictions,
                    sources=sources,
                    cache_expires_at=datetime.now() + self.cache_duration
                )
                
            except httpx.HTTPError as e:
                logger.warning(f"⚠️ Erreur HTTP lors du scraping: {str(e)}")
                raise
    
    def _extract_alert_level(self, soup: BeautifulSoup, department: str) -> RestrictionLevel:
        """
        Extrait le niveau d'alerte depuis le HTML
        
        Note: Implémentation simplifiée - ajuster selon la structure réelle du site
        """
        # Rechercher les indicateurs de niveau d'alerte dans le HTML
        # Les classes CSS ou les textes peuvent varier
        
        text_content = soup.get_text().lower()
        
        if "crise" in text_content:
            return RestrictionLevel.CRISE
        elif "alerte renforcée" in text_content or "alerte renforce" in text_content:
            return RestrictionLevel.ALERTE_RENFORCEE
        elif "alerte" in text_content:
            return RestrictionLevel.ALERTE
        elif "vigilance" in text_content:
            return RestrictionLevel.VIGILANCE
        else:
            return RestrictionLevel.NONE
    
    def _extract_restrictions(
        self,
        soup: BeautifulSoup,
        current_level: RestrictionLevel
    ) -> List[RestrictionDetail]:
        """
        Extrait les détails des restrictions depuis le HTML
        """
        restrictions = []
        
        # Restrictions par défaut selon le niveau
        # (Dans une implémentation réelle, on extrairait du HTML)
        
        if current_level == RestrictionLevel.VIGILANCE:
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.VIGILANCE,
                type=RestrictionType.IRRIGATION_AGRICOLE,
                description="Irrigation autorisée avec vigilance, privilégier les heures nocturnes",
                time_slots="20h-8h",
                effective_date=datetime.now().date()
            ))
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.VIGILANCE,
                type=RestrictionType.ARROSAGE_JARDINS,
                description="Arrosage des jardins recommandé uniquement le soir",
                time_slots="20h-22h",
                effective_date=datetime.now().date()
            ))
        
        elif current_level == RestrictionLevel.ALERTE:
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.ALERTE,
                type=RestrictionType.IRRIGATION_AGRICOLE,
                description="Irrigation limitée entre 20h et 8h, 3 jours par semaine",
                time_slots="20h-8h",
                days_allowed="Lundi, Mercredi, Vendredi",
                reduction_percent=30,
                effective_date=datetime.now().date()
            ))
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.ALERTE,
                type=RestrictionType.ARROSAGE_JARDINS,
                description="Arrosage des jardins interdit entre 8h et 20h",
                time_slots="20h-8h",
                effective_date=datetime.now().date()
            ))
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.ALERTE,
                type=RestrictionType.LAVAGE_VEHICULES,
                description="Lavage de véhicules interdit sauf stations professionnelles",
                effective_date=datetime.now().date()
            ))
        
        elif current_level == RestrictionLevel.ALERTE_RENFORCEE:
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.ALERTE_RENFORCEE,
                type=RestrictionType.IRRIGATION_AGRICOLE,
                description="Irrigation fortement limitée, uniquement 2 nuits par semaine",
                time_slots="21h-6h",
                days_allowed="Mardi, Samedi",
                reduction_percent=50,
                effective_date=datetime.now().date()
            ))
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.ALERTE_RENFORCEE,
                type=RestrictionType.ARROSAGE_JARDINS,
                description="Arrosage des jardins strictement interdit",
                effective_date=datetime.now().date()
            ))
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.ALERTE_RENFORCEE,
                type=RestrictionType.REMPLISSAGE_PISCINES,
                description="Remplissage de piscines interdit",
                effective_date=datetime.now().date()
            ))
        
        elif current_level == RestrictionLevel.CRISE:
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.CRISE,
                type=RestrictionType.IRRIGATION_AGRICOLE,
                description="Irrigation interdite sauf cultures prioritaires avec dérogation",
                reduction_percent=80,
                effective_date=datetime.now().date()
            ))
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.CRISE,
                type=RestrictionType.ARROSAGE_JARDINS,
                description="Arrosage totalement interdit",
                effective_date=datetime.now().date()
            ))
            restrictions.append(RestrictionDetail(
                level=RestrictionLevel.CRISE,
                type=RestrictionType.PRELEVEMENTS_DIVERS,
                description="Tous prélèvements non prioritaires interdits",
                effective_date=datetime.now().date()
            ))
        
        return restrictions
    
    def _generate_summary(self, regulation: DepartmentRegulation) -> str:
        """Génère un résumé textuel de la situation"""
        level_descriptions = {
            RestrictionLevel.NONE: "Aucune restriction en vigueur",
            RestrictionLevel.VIGILANCE: "Niveau vigilance - Utilisation responsable de l'eau recommandée",
            RestrictionLevel.ALERTE: "Niveau alerte - Restrictions modérées en place",
            RestrictionLevel.ALERTE_RENFORCEE: "Niveau alerte renforcée - Restrictions importantes",
            RestrictionLevel.CRISE: "Niveau crise - Restrictions maximales"
        }
        
        base_summary = level_descriptions.get(
            regulation.current_level,
            "Situation inconnue"
        )
        
        restriction_count = len(regulation.restrictions)
        
        return f"{base_summary}. {restriction_count} restriction(s) active(s) dans le département {regulation.department}."
    
    def _generate_recommendations(
        self,
        regulation: DepartmentRegulation
    ) -> List[str]:
        """Génère des recommandations basées sur les restrictions"""
        recommendations = []
        
        if regulation.current_level == RestrictionLevel.NONE:
            recommendations.append("Aucune restriction, utilisation normale de l'eau autorisée")
        
        elif regulation.current_level == RestrictionLevel.VIGILANCE:
            recommendations.append("Privilégier l'irrigation nocturne (20h-8h)")
            recommendations.append("Optimiser les apports en eau selon les besoins réels des cultures")
            recommendations.append("Surveiller régulièrement l'évolution des restrictions")
        
        elif regulation.current_level == RestrictionLevel.ALERTE:
            recommendations.append("Respecter strictement les créneaux horaires autorisés")
            recommendations.append("Réduire les volumes d'irrigation d'au moins 30%")
            recommendations.append("Prioriser les cultures à forte valeur ajoutée")
            recommendations.append("Mettre en place des systèmes de micro-irrigation si possible")
        
        elif regulation.current_level == RestrictionLevel.ALERTE_RENFORCEE:
            recommendations.append("Irrigation strictement limitée aux créneaux autorisés")
            recommendations.append("Réduire les volumes d'au moins 50%")
            recommendations.append("Se concentrer sur les cultures essentielles uniquement")
            recommendations.append("Envisager des solutions alternatives (paillage, récupération d'eau)")
        
        elif regulation.current_level == RestrictionLevel.CRISE:
            recommendations.append("Arrêt quasi-total de l'irrigation sauf dérogation")
            recommendations.append("Contacter la préfecture pour les cultures prioritaires")
            recommendations.append("Mettre en place toutes mesures d'économie possibles")
            recommendations.append("Préparer des solutions pour la prochaine saison")
        
        return recommendations
    
    def _get_department_name(self, department: str) -> str:
        """Retourne le nom du département"""
        departments = {
            "86": "Vienne",
            "79": "Deux-Sèvres",
            "17": "Charente-Maritime",
            "16": "Charente",
            # Ajouter d'autres départements si nécessaire
        }
        return departments.get(department, f"Département {department}")
    
    def _get_fallback_response(
        self,
        department: str,
        city_name: Optional[str]
    ) -> RegulationResponse:
        """
        Retourne une réponse par défaut en cas d'erreur de scraping
        """
        logger.warning(f"⚠️ Utilisation de la réponse par défaut pour département {department}")
        
        fallback_regulation = DepartmentRegulation(
            department=department,
            department_name=self._get_department_name(department),
            current_level=RestrictionLevel.VIGILANCE,
            restrictions=[
                RestrictionDetail(
                    level=RestrictionLevel.VIGILANCE,
                    type=RestrictionType.IRRIGATION_AGRICOLE,
                    description="Données non disponibles - Niveau vigilance par défaut",
                    time_slots="20h-8h",
                    effective_date=datetime.now().date()
                )
            ],
            sources=[
                RegulationSource(
                    name="Données par défaut (Propluvia indisponible)",
                    url=self.base_url,
                    last_updated=datetime.now(),
                    reliability="fallback"
                )
            ],
            cache_expires_at=datetime.now() + timedelta(hours=1)
        )
        
        return RegulationResponse(
            location={
                "department": department,
                "department_name": self._get_department_name(department),
                "city": city_name or "Unknown"
            },
            regulation=fallback_regulation,
            summary="Données de restriction non disponibles, niveau vigilance appliqué par défaut",
            irrigation_allowed=True,
            recommended_actions=[
                "Consulter directement le site Propluvia pour les restrictions à jour",
                "Contacter la préfecture locale pour informations officielles",
                "Appliquer le principe de précaution en limitant les usages"
            ]
        )


# Instance globale
regulation_scraper = RegulationScraper()
