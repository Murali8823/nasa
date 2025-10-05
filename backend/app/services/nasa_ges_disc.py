import httpx
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, date
import logging
from urllib.parse import urlencode

from .nasa_auth import NASAAPIBase, NASAEarthdataAuth
from ..models.core import LocationInfo, WeatherDataPoint, TimeSeriesData

logger = logging.getLogger(__name__)


class NASAGESDiscService(NASAAPIBase):
    """NASA GES DISC (Goddard Earth Sciences Data and Information Services Center) API service"""
    
    def __init__(self, auth_service: Optional[NASAEarthdataAuth] = None):
        super().__init__(auth_service)
        self.base_url = "https://disc.gsfc.nasa.gov/api"
        
        # Available datasets in GES DISC
        self.available_datasets = {
            "gpm_precipitation": {
                "name": "GPM_3IMERGDF",
                "description": "GPM IMERG Final Precipitation L3 Daily",
                "parameters": ["precipitation"],
                "temporal_resolution": "daily",
                "spatial_resolution": "0.1 degree"
            },
            "modis_aerosol": {
                "name": "MOD08_D3",
                "description": "MODIS/Terra Aerosol Cloud Water Vapor Ozone Daily L3 Global",
                "parameters": ["aerosol_optical_depth", "cloud_fraction"],
                "temporal_resolution": "daily",
                "spatial_resolution": "1 degree"
            },
            "airs_temperature": {
                "name": "AIRS3STD",
                "description": "AIRS/Aqua L3 Daily Standard Physical Retrieval",
                "parameters": ["temperature_profile", "humidity_profile"],
                "temporal_resolution": "daily",
                "spatial_resolution": "1 degree"
            }
        }

    async def get_precipitation_data(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date
    ) -> TimeSeriesData:
        """
        Get precipitation data from GPM IMERG dataset
        
        Args:
            latitude: Latitude in decimal degrees
            longitude: Longitude in decimal degrees
            start_date: Start date for data retrieval
            end_date: End date for data retrieval
            
        Returns:
            TimeSeriesData object with precipitation data
        """
        try:
            dataset = self.available_datasets["gpm_precipitation"]
            
            # Build query parameters for GES DISC API
            query_params = {
                "dataset": dataset["name"],
                "variables": "precipitationCal",
                "startTime": start_date.strftime("%Y-%m-%d"),
                "endTime": end_date.strftime("%Y-%m-%d"),
                "bbox": f"{longitude-0.05},{latitude-0.05},{longitude+0.05},{latitude+0.05}",
                "format": "json"
            }
            
            url = f"{self.base_url}/data/subset"
            
            logger.info(f"Requesting GPM precipitation data for {latitude}, {longitude}")
            
            response = await self.get(url, params=query_params)
            data = self.validate_response(response)
            
            return self._parse_precipitation_response(data)
            
        except Exception as e:
            logger.error(f"Error retrieving GPM precipitation data: {e}")
            raise Exception(f"Failed to retrieve precipitation data from GES DISC: {e}")

    async def get_aerosol_data(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date
    ) -> Dict[str, TimeSeriesData]:
        """
        Get aerosol and air quality data from MODIS
        
        Args:
            latitude: Latitude in decimal degrees
            longitude: Longitude in decimal degrees
            start_date: Start date for data retrieval
            end_date: End date for data retrieval
            
        Returns:
            Dictionary with aerosol optical depth and cloud fraction data
        """
        try:
            dataset = self.available_datasets["modis_aerosol"]
            
            query_params = {
                "dataset": dataset["name"],
                "variables": "Aerosol_Optical_Depth_Land_Ocean_Mean,Cloud_Fraction_Mean",
                "startTime": start_date.strftime("%Y-%m-%d"),
                "endTime": end_date.strftime("%Y-%m-%d"),
                "bbox": f"{longitude-0.5},{latitude-0.5},{longitude+0.5},{latitude+0.5}",
                "format": "json"
            }
            
            url = f"{self.base_url}/data/subset"
            
            logger.info(f"Requesting MODIS aerosol data for {latitude}, {longitude}")
            
            response = await self.get(url, params=query_params)
            data = self.validate_response(response)
            
            return self._parse_aerosol_response(data)
            
        except Exception as e:
            logger.error(f"Error retrieving MODIS aerosol data: {e}")
            raise Exception(f"Failed to retrieve aerosol data from GES DISC: {e}")

    async def get_atmospheric_profile(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date
    ) -> Dict[str, TimeSeriesData]:
        """
        Get atmospheric temperature and humidity profiles from AIRS
        
        Args:
            latitude: Latitude in decimal degrees
            longitude: Longitude in decimal degrees
            start_date: Start date for data retrieval
            end_date: End date for data retrieval
            
        Returns:
            Dictionary with temperature and humidity profile data
        """
        try:
            dataset = self.available_datasets["airs_temperature"]
            
            query_params = {
                "dataset": dataset["name"],
                "variables": "Temperature_A,RelHumid_A",
                "startTime": start_date.strftime("%Y-%m-%d"),
                "endTime": end_date.strftime("%Y-%m-%d"),
                "bbox": f"{longitude-0.5},{latitude-0.5},{longitude+0.5},{latitude+0.5}",
                "format": "json"
            }
            
            url = f"{self.base_url}/data/subset"
            
            logger.info(f"Requesting AIRS atmospheric profile for {latitude}, {longitude}")
            
            response = await self.get(url, params=query_params)
            data = self.validate_response(response)
            
            return self._parse_atmospheric_profile_response(data)
            
        except Exception as e:
            logger.error(f"Error retrieving AIRS atmospheric profile: {e}")
            raise Exception(f"Failed to retrieve atmospheric profile from GES DISC: {e}")

    def _parse_precipitation_response(self, response_data: Dict[str, Any]) -> TimeSeriesData:
        """Parse GPM precipitation response"""
        try:
            data_points = []
            
            # Extract precipitation data from response
            if "data" in response_data:
                for record in response_data["data"]:
                    try:
                        timestamp = datetime.fromisoformat(record["time"])
                        precip_value = record.get("precipitationCal")
                        
                        if precip_value is not None and precip_value >= 0:
                            data_points.append(WeatherDataPoint(
                                timestamp=timestamp,
                                precipitation=float(precip_value)
                            ))
                    except (ValueError, KeyError) as e:
                        logger.warning(f"Error parsing precipitation data point: {e}")
                        continue
            
            return TimeSeriesData(
                data=data_points,
                unit="mm/day",
                parameter="precipitation"
            )
            
        except Exception as e:
            logger.error(f"Error parsing GPM precipitation response: {e}")
            raise Exception(f"Failed to parse precipitation data: {e}")

    def _parse_aerosol_response(self, response_data: Dict[str, Any]) -> Dict[str, TimeSeriesData]:
        """Parse MODIS aerosol response"""
        try:
            aod_points = []
            cloud_points = []
            
            if "data" in response_data:
                for record in response_data["data"]:
                    try:
                        timestamp = datetime.fromisoformat(record["time"])
                        
                        # Aerosol Optical Depth
                        aod_value = record.get("Aerosol_Optical_Depth_Land_Ocean_Mean")
                        if aod_value is not None and aod_value >= 0:
                            # Convert AOD to approximate AQI (simplified conversion)
                            aqi_estimate = min(int(aod_value * 200), 500)
                            aod_points.append(WeatherDataPoint(
                                timestamp=timestamp,
                                air_quality_index=aqi_estimate
                            ))
                        
                        # Cloud Fraction
                        cloud_value = record.get("Cloud_Fraction_Mean")
                        if cloud_value is not None and 0 <= cloud_value <= 1:
                            cloud_points.append(WeatherDataPoint(
                                timestamp=timestamp
                                # Note: We don't have a cloud_cover field in WeatherDataPoint
                                # This would need to be added to the model
                            ))
                            
                    except (ValueError, KeyError) as e:
                        logger.warning(f"Error parsing aerosol data point: {e}")
                        continue
            
            result = {}
            
            if aod_points:
                result["air_quality"] = TimeSeriesData(
                    data=aod_points,
                    unit="AQI (estimated)",
                    parameter="air_quality"
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Error parsing MODIS aerosol response: {e}")
            raise Exception(f"Failed to parse aerosol data: {e}")

    def _parse_atmospheric_profile_response(self, response_data: Dict[str, Any]) -> Dict[str, TimeSeriesData]:
        """Parse AIRS atmospheric profile response"""
        try:
            temp_points = []
            humidity_points = []
            
            if "data" in response_data:
                for record in response_data["data"]:
                    try:
                        timestamp = datetime.fromisoformat(record["time"])
                        
                        # Surface temperature (first level)
                        temp_profile = record.get("Temperature_A")
                        if temp_profile and len(temp_profile) > 0:
                            surface_temp = temp_profile[0] - 273.15  # Convert K to C
                            temp_points.append(WeatherDataPoint(
                                timestamp=timestamp,
                                temperature=float(surface_temp)
                            ))
                        
                        # Surface humidity (first level)
                        humidity_profile = record.get("RelHumid_A")
                        if humidity_profile and len(humidity_profile) > 0:
                            surface_humidity = humidity_profile[0]
                            # Note: We don't have humidity field in WeatherDataPoint
                            # This would need to be added to the model
                            
                    except (ValueError, KeyError) as e:
                        logger.warning(f"Error parsing atmospheric profile data point: {e}")
                        continue
            
            result = {}
            
            if temp_points:
                result["temperature"] = TimeSeriesData(
                    data=temp_points,
                    unit="°C",
                    parameter="temperature"
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Error parsing AIRS atmospheric profile response: {e}")
            raise Exception(f"Failed to parse atmospheric profile data: {e}")

    async def get_available_datasets(self) -> List[Dict[str, Any]]:
        """Get list of available datasets"""
        return [
            {
                "id": dataset_id,
                "name": dataset_info["name"],
                "description": dataset_info["description"],
                "parameters": dataset_info["parameters"],
                "temporal_resolution": dataset_info["temporal_resolution"],
                "spatial_resolution": dataset_info["spatial_resolution"]
            }
            for dataset_id, dataset_info in self.available_datasets.items()
        ]

    async def validate_dataset_availability(
        self,
        dataset_id: str,
        latitude: float,
        longitude: float,
        date_range: Tuple[date, date]
    ) -> bool:
        """Validate if a dataset has data available for the specified parameters"""
        try:
            if dataset_id not in self.available_datasets:
                return False
            
            # Test query with minimal parameters
            start_date, end_date = date_range
            dataset = self.available_datasets[dataset_id]
            
            query_params = {
                "dataset": dataset["name"],
                "startTime": start_date.strftime("%Y-%m-%d"),
                "endTime": start_date.strftime("%Y-%m-%d"),  # Single day test
                "bbox": f"{longitude-0.1},{latitude-0.1},{longitude+0.1},{latitude+0.1}",
                "format": "json",
                "limit": 1  # Just check if any data exists
            }
            
            url = f"{self.base_url}/data/subset"
            response = await self.get(url, params=query_params)
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Error validating dataset availability: {e}")
            return False