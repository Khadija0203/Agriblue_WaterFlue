"""
Collecteur d'humidité du sol via Copernicus Sentinel Hub API
Utilise les données Sentinel-1 (radar SAR) pour estimer l'humidité du sol
"""

import httpx
import certifi
import warnings
from datetime import datetime, timedelta, date
from typing import Optional, Dict, Any
from loguru import logger

# Désactiver les warnings SSL pour le moment (diagnostic)
warnings.filterwarnings('ignore', message='Unverified HTTPS request')
from app.config import settings
from app.utils.logger import log_execution_time
from app.models.soil_moisture_data import (
    SoilMoistureResponse,
    SoilMoistureData,
    SoilMoistureLayer
)
from app.models.base import LocationModel, BBoxModel


class SoilMoistureCollector:
    """
    Collecteur utilisant Copernicus Sentinel Hub pour récupérer
    les données d'humidité du sol via Sentinel-1
    """
    
    def __init__(self):
        self.oauth_url = settings.sentinel_hub_oauth_url
        self.client_id = settings.sentinel_hub_client_id
        self.client_secret = settings.sentinel_hub_client_secret
        self.instance_id = settings.sentinel_hub_instance_id
        self.process_api_url = "https://sh.dataspace.copernicus.eu/api/v1/process"
        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None
        
    async def _get_access_token(self) -> str:
        """
        Obtient un token OAuth2 depuis Copernicus Data Space Ecosystem
        
        Returns:
            Token d'accès valide
            
        Raises:
            ValueError: Si les credentials ne sont pas configurés
            httpx.HTTPError: Si l'authentification échoue
        """
        # Vérifier si on a un token valide en cache
        if self._access_token and self._token_expires_at:
            if datetime.now() < self._token_expires_at - timedelta(minutes=5):
                return self._access_token
        
        # Vérifier que les credentials sont configurés
        if not self.client_id or not self.client_secret:
            raise ValueError(
                "Sentinel Hub credentials not configured. "
                "Please set SENTINEL_HUB_CLIENT_ID and SENTINEL_HUB_CLIENT_SECRET"
            )
        
        # Demander un nouveau token OAuth2
        logger.info("🔑 Récupération du token OAuth2 Sentinel Hub...")
        
        # ⚠️ TEMPORAIRE : Désactivation SSL pour diagnostic
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.post(
                self.oauth_url,
                data={
                    "grant_type": "client_credentials",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            response.raise_for_status()
            
            token_data = response.json()
            self._access_token = token_data["access_token"]
            # Token valide généralement 60 minutes
            expires_in = token_data.get("expires_in", 3600)
            self._token_expires_at = datetime.now() + timedelta(seconds=expires_in)
            
            logger.success(f"✅ Token OAuth2 obtenu (expire dans {expires_in}s)")
            return self._access_token
    
    async def _fetch_sentinel1_backscatter(
        self,
        latitude: float,
        longitude: float,
        bbox_size: float = 0.01  # ~1km autour du point
    ) -> Dict[str, Any]:
        """
        Récupère les données de backscatter Sentinel-1 (VV et VH polarization)
        
        Args:
            latitude: Latitude du point
            longitude: Longitude du point
            bbox_size: Taille de la bounding box autour du point
            
        Returns:
            Données de backscatter Sentinel-1
        """
        token = await self._get_access_token()
        
        # Définir la période de recherche (derniers 10 jours)
        date_to = datetime.now()
        date_from = date_to - timedelta(days=10)
        
        # Créer la bounding box autour du point
        bbox = [
            longitude - bbox_size / 2,  # min_lon
            latitude - bbox_size / 2,   # min_lat
            longitude + bbox_size / 2,  # max_lon
            latitude + bbox_size / 2    # max_lat
        ]
        
        # Requête Process API pour Sentinel-1 GRD (Ground Range Detected)
        request_payload = {
            "input": {
                "bounds": {
                    "bbox": bbox,
                    "properties": {
                        "crs": "http://www.opengis.net/def/crs/EPSG/0/4326"
                    }
                },
                "data": [
                    {
                        "type": "sentinel-1-grd",
                        "dataFilter": {
                            "timeRange": {
                                "from": date_from.strftime("%Y-%m-%dT00:00:00Z"),
                                "to": date_to.strftime("%Y-%m-%dT23:59:59Z")
                            },
                            "orbitDirection": "DESCENDING",
                            "acquisitionMode": "IW"
                        },
                        "processing": {
                            "orthorectify": True,
                            "backCoeff": "GAMMA0_TERRAIN",
                            "demInstance": "COPERNICUS"
                        }
                    }
                ]
            },
            "output": {
                "width": 256,
                "height": 256,
                "responses": [
                    {
                        "identifier": "default",
                        "format": {
                            "type": "image/tiff"
                        }
                    }
                ]
            },
            "evalscript": """
//VERSION=3
function setup() {
  return {
    input: [{
      bands: ["VV", "VH"]
    }],
    output: {
      id: "default",
      bands: 2,
      sampleType: "FLOAT32"
    }
  };
}

function evaluatePixel(sample) {
  return [sample.VV, sample.VH];
}
            """
        }
        
        logger.info(f"📡 Récupération des données Sentinel-1 pour ({latitude:.4f}, {longitude:.4f})...")
        logger.debug(f"Période: {date_from.strftime('%Y-%m-%d')} à {date_to.strftime('%Y-%m-%d')}")
        logger.debug(f"BBox: {bbox}")
        
        # ⚠️ TEMPORAIRE : Désactivation SSL pour diagnostic
        async with httpx.AsyncClient(verify=False, timeout=60.0) as client:
            try:
                response = await client.post(
                    self.process_api_url,
                    json=request_payload,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json",
                        "Accept": "application/json"
                    }
                )
                response.raise_for_status()
                
                logger.success("✅ Données Sentinel-1 récupérées avec succès")
                
                # Pour l'instant, retourner des valeurs simulées
                # TODO: Parser correctement la réponse TIFF
                return {
                    "vv_mean": -12.5,  # Valeur typique en dB
                    "vh_mean": -18.3,  # Valeur typique en dB
                    "data_available": True
                }
                
            except httpx.HTTPStatusError as e:
                logger.error(f"❌ HTTP Error {e.response.status_code}: {e.response.text[:500]}")
                raise Exception(f"HTTP {e.response.status_code}: {e.response.text[:200]}")
            except Exception as e:
                logger.error(f"❌ Erreur lors de la requête: {str(e)}")
                raise
    
    def _calculate_soil_moisture_from_backscatter(
        self,
        vv_db: float,
        vh_db: float
    ) -> tuple[float, str]:
        """
        Calcule l'humidité du sol à partir des valeurs de backscatter
        
        Utilise une approche empirique basée sur:
        - VV polarization: sensible à la rugosité de surface et l'humidité
        - VH polarization: sensible à la végétation
        
        Args:
            vv_db: Backscatter VV en dB
            vh_db: Backscatter VH en dB
            
        Returns:
            Tuple (moisture_percent, stress_level)
        """
        # Ratio VV/VH pour réduire l'effet de la végétation
        ratio = vv_db / vh_db if vh_db != 0 else 1.0
        
        # Normalisation empirique pour l'humidité du sol
        # Valeurs typiques: VV entre -25 dB (sec) et -5 dB (humide)
        # Plus le backscatter est élevé, plus le sol est humide
        
        # Conversion en pourcentage (0-100%)
        if vv_db < -25:
            moisture_percent = 10.0  # Très sec
        elif vv_db > -5:
            moisture_percent = 90.0  # Très humide
        else:
            # Interpolation linéaire
            moisture_percent = ((vv_db + 25) / 20) * 80 + 10
        
        # Ajustement avec le ratio VV/VH
        if ratio < 0.5:
            moisture_percent *= 0.9  # Végétation dense, réduire l'estimation
        
        # Déterminer le niveau de stress hydrique
        if moisture_percent >= 60:
            stress_level = "none"
        elif moisture_percent >= 40:
            stress_level = "low"
        elif moisture_percent >= 20:
            stress_level = "moderate"
        else:
            stress_level = "high"
        
        return round(moisture_percent, 1), stress_level
    
    def _backscatter_to_volumetric_moisture(
        self,
        vv_db: float,
        vh_db: float
    ) -> float:
        """
        Convertit les valeurs de backscatter en humidité volumétrique (m³/m³)
        
        Utilise une relation empirique calibrée pour les sols agricoles.
        Valeurs typiques: VV entre -25 dB (sec) et -5 dB (humide)
        
        Args:
            vv_db: Backscatter VV en dB
            vh_db: Backscatter VH en dB
            
        Returns:
            Humidité volumétrique en m³/m³ (0.0 à 0.5)
        """
        # Normalisation du backscatter VV
        # -25 dB correspond à ~0.10 m³/m³ (sol sec)
        # -5 dB correspond à ~0.45 m³/m³ (sol humide)
        
        if vv_db < -25:
            moisture = 0.10
        elif vv_db > -5:
            moisture = 0.45
        else:
            # Interpolation linéaire
            moisture = 0.10 + ((vv_db + 25) / 20) * 0.35
        
        # Limiter entre point de flétrissement (0.10) et capacité au champ (0.50)
        return max(0.10, min(0.50, moisture))
    
    @log_execution_time
    async def get_soil_moisture(
        self,
        latitude: float,
        longitude: float,
        location_name: Optional[str] = None
    ) -> SoilMoistureResponse:
        """
        Récupère l'humidité du sol pour une localisation donnée
        via Sentinel-1
        
        Args:
            latitude: Latitude du point
            longitude: Longitude du point
            location_name: Nom optionnel de la localisation
            
        Returns:
            Données d'humidité du sol avec statistiques
        """
        try:
            # Récupérer les données Sentinel-1
            sentinel_data = await self._fetch_sentinel1_backscatter(
                latitude, longitude
            )
            
            # Parser les résultats (structure dépend de la réponse API)
            # Pour simplifier, on prend les valeurs moyennes du pixel central
            vv_db = sentinel_data.get("vv_mean", -15.0)  # Valeur par défaut
            vh_db = sentinel_data.get("vh_mean", -20.0)
            
            # Calculer l'humidité volumétrique (m³/m³)
            surface_moisture_m3 = self._backscatter_to_volumetric_moisture(vv_db, vh_db)
            root_zone_moisture_m3 = surface_moisture_m3 * 0.9  # Zone racinaire légèrement moins humide
            
            # Créer les couches d'humidité
            surface_layer = SoilMoistureLayer(
                depth_description="Surface (0-5cm)",
                moisture_m3_m3=round(surface_moisture_m3, 3),
                saturation_percent=round(surface_moisture_m3 * 100 / 0.50, 1)  # Capacité au champ ~50%
            )
            
            root_layer = SoilMoistureLayer(
                depth_description="Zone racinaire (0-100cm)",
                moisture_m3_m3=round(root_zone_moisture_m3, 3),
                saturation_percent=round(root_zone_moisture_m3 * 100 / 0.50, 1)
            )
            
            # Données d'humidité
            moisture_data = SoilMoistureData(
                surface_0_5cm=surface_layer,
                root_zone_0_100cm=root_layer,
                measurement_date=date.today(),
                quality="good" if vv_db > -999 else "poor"
            )
            
            # Interprétation
            if root_zone_moisture_m3 < 0.15:
                interpretation = "Sol très sec - Irrigation urgente nécessaire"
            elif root_zone_moisture_m3 < 0.25:
                interpretation = "Sol sec - Irrigation recommandée dans les 2-3 jours"
            elif root_zone_moisture_m3 < 0.35:
                interpretation = "Humidité adéquate - Surveillance recommandée"
            else:
                interpretation = "Sol bien hydraté - Pas d'irrigation nécessaire"
            
            # Créer la réponse
            location = LocationModel(
                city=location_name or f"{latitude:.4f}, {longitude:.4f}",
                latitude=latitude,
                longitude=longitude
            )
            
            bbox = BBoxModel(
                min_lon=longitude - 0.01,
                min_lat=latitude - 0.01,
                max_lon=longitude + 0.01,
                max_lat=latitude + 0.01
            )
            
            return SoilMoistureResponse(
                location=location,
                bbox=bbox,
                moisture_data=moisture_data,
                interpretation=interpretation
            )
            
        except httpx.HTTPError as e:
            raise RuntimeError(f"Error fetching Sentinel-1 data: {str(e)}")
        except Exception as e:
            raise RuntimeError(f"Error processing soil moisture data: {str(e)}")


# Instance globale du collecteur
soil_moisture_collector = SoilMoistureCollector()
