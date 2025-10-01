"""
Collecteur de données de type de sol via SoilGrids ISRIC
API gratuite et open source
"""

import httpx
from loguru import logger
from typing import Optional

from app.config import settings
from app.models.soil_data import (
    SoilTypeResponse,
    SoilTypeData,
    SoilDepthLayer,
    SoilTextureClass,
    SoilChemistry,
    LocationModel
)
from app.utils.logger import log_execution_time, log_api_call


class SoilTypeCollector:
    """Collecteur de type de sol SoilGrids"""
    
    def __init__(self):
        self.base_url = "https://rest.isric.org/soilgrids/v2.0"
        self.timeout = 30.0
        self.cache = {}  # Cache simple (le type de sol ne change pas)
    
    @log_execution_time
    @log_api_call("SoilGrids ISRIC", "Soil Properties")
    async def get_soil_type(
        self,
        latitude: float,
        longitude: float,
        city_name: str = "Unknown",
        department: Optional[str] = None,
        region: Optional[str] = None
    ) -> SoilTypeResponse:
        """
        Récupère le type de sol pour une localisation
        
        Args:
            latitude: Latitude
            longitude: Longitude
            city_name: Nom de la ville
            department: Département
            region: Région
            
        Returns:
            SoilTypeResponse avec les données pédologiques
        """
        # Vérifier le cache
        cache_key = f"{latitude:.4f}_{longitude:.4f}"
        if cache_key in self.cache:
            logger.info(f"📦 Données sol servies depuis le cache pour {city_name}")
            return self.cache[cache_key]
        
        url = f"{self.base_url}/properties/query"
        
        # Propriétés à récupérer
        params = {
            "lon": longitude,
            "lat": latitude,
            "property": ["clay", "sand", "silt", "phh2o", "soc"],  # argile, sable, limon, pH, carbone
            "depth": ["0-5cm", "0-30cm"],  # Surface et zone racinaire
            "value": ["mean", "Q0.05", "Q0.95"]  # Moyenne et quantiles
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                
                # Extraction des données
                soil_data = self._parse_soilgrids_response(data)
                
                location = LocationModel(
                    city=city_name,
                    latitude=latitude,
                    longitude=longitude,
                    department=department,
                    region=region
                )
                
                # Interprétation
                interpretation = self._interpret_soil(soil_data)
                
                result = SoilTypeResponse(
                    location=location,
                    soil_data=soil_data,
                    metadata={
                        "resolution_m": 250,
                        "source_dataset": "SoilGrids 2.0",
                        "reference": "https://soilgrids.org"
                    }
                )
                
                # Mettre en cache (données statiques)
                self.cache[cache_key] = result
                
                logger.success(
                    f"✅ Type de sol collecté : {city_name} - "
                    f"{soil_data.surface_layer.texture.name}"
                )
                
                return result
                
            except httpx.HTTPStatusError as e:
                logger.error(f"❌ Erreur HTTP SoilGrids: {e.response.status_code}")
                raise
            except Exception as e:
                logger.error(f"❌ Erreur collecte type de sol: {str(e)}")
                raise
    
    def _parse_soilgrids_response(self, data: dict) -> SoilTypeData:
        """Parse la réponse SoilGrids"""
        
        # Extraction des propriétés pour chaque profondeur
        properties = data.get("properties", {})
        
        # Couche de surface (0-5cm)
        surface_layer = self._extract_layer_data(properties, "0-5cm")
        
        # Zone racinaire (0-30cm)
        root_zone_layer = self._extract_layer_data(properties, "0-30cm")
        
        return SoilTypeData(
            surface_layer=surface_layer,
            root_zone_layer=root_zone_layer,
            interpretation=""  # Sera rempli après
        )
    
    def _extract_layer_data(self, properties: dict, depth: str) -> SoilDepthLayer:
        """Extrait les données pour une profondeur donnée"""
        
        # Récupérer les valeurs moyennes pour cette profondeur
        clay = self._get_property_value(properties, "clay", depth) or 0
        sand = self._get_property_value(properties, "sand", depth) or 0
        silt = self._get_property_value(properties, "silt", depth) or 0
        ph_raw = self._get_property_value(properties, "phh2o", depth) or 70  # Valeur par défaut pH 7.0
        organic_carbon_raw = self._get_property_value(properties, "soc", depth) or 0
        
        ph = ph_raw / 10  # SoilGrids donne pH*10
        organic_carbon = organic_carbon_raw / 10  # g/kg -> %
        
        # Déterminer la classe texturale
        texture_name = self._determine_texture_class(clay, sand, silt)
        
        texture = SoilTextureClass(
            name=texture_name,
            clay_percent=clay / 10,  # g/kg -> %
            sand_percent=sand / 10,
            silt_percent=silt / 10
        )
        
        chemistry = SoilChemistry(
            ph=ph,
            organic_carbon_percent=organic_carbon
        )
        
        return SoilDepthLayer(
            depth_range=depth,
            texture=texture,
            chemistry=chemistry
        )
    
    def _get_property_value(self, properties: dict, prop_name: str, depth: str) -> float:
        """Récupère la valeur moyenne d'une propriété"""
        prop_data = properties.get("layers", [])
        
        for layer in prop_data:
            if layer.get("name") == prop_name:
                for depth_data in layer.get("depths", []):
                    if depth_data.get("label") == depth:
                        values = depth_data.get("values", {})
                        return values.get("mean", 0)
        
        return 0
    
    def _determine_texture_class(self, clay: float, sand: float, silt: float) -> str:
        """
        Détermine la classe texturale selon le triangle USDA
        
        Values are in g/kg, need to convert to %
        """
        clay_p = (clay or 0) / 10
        sand_p = (sand or 0) / 10
        silt_p = (silt or 0) / 10
        
        # Classification simplifiée USDA
        if clay_p >= 40:
            return "Clay" if sand_p < 45 else "Sandy Clay"
        elif clay_p >= 27:
            if sand_p > 45:
                return "Sandy Clay Loam"
            elif silt_p > 40:
                return "Silty Clay Loam"
            else:
                return "Clay Loam"
        elif clay_p >= 20:
            return "Loam" if sand_p < 52 else "Sandy Loam"
        elif silt_p >= 50:
            return "Silt" if clay_p < 12 else "Silt Loam"
        elif sand_p >= 85:
            return "Sand"
        elif sand_p >= 70:
            return "Loamy Sand"
        else:
            return "Loam"
    
    def _interpret_soil(self, soil_data: SoilTypeData) -> str:
        """Génère une interprétation agronomique"""
        texture = soil_data.surface_layer.texture
        chemistry = soil_data.surface_layer.chemistry
        
        # Interprétation texture
        if texture.clay_percent > 40:
            texture_interp = "Sol argileux, bonne rétention d'eau mais drainage lent"
        elif texture.sand_percent > 70:
            texture_interp = "Sol sableux, drainage rapide mais faible rétention d'eau"
        else:
            texture_interp = "Sol équilibré, bonnes propriétés physiques"
        
        # Interprétation pH
        if chemistry.ph < 6:
            ph_interp = "Sol acide, peut nécessiter un chaulage"
        elif chemistry.ph > 8:
            ph_interp = "Sol basique, peut limiter l'absorption de certains nutriments"
        else:
            ph_interp = "pH optimal pour la plupart des cultures"
        
        # Interprétation matière organique
        if chemistry.organic_carbon_percent < 1:
            organic_interp = "Faible en matière organique"
        elif chemistry.organic_carbon_percent > 3:
            organic_interp = "Riche en matière organique"
        else:
            organic_interp = "Teneur correcte en matière organique"
        
        soil_data.interpretation = f"{texture_interp}. {ph_interp}. {organic_interp}."
        
        return soil_data.interpretation


# Instance globale
soil_type_collector = SoilTypeCollector()
