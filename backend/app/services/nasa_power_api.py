import httpx
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, date
import logging
from urllib.parse import urlencode

from .nasa_auth import NASAAPIBase, NASAEarthdataAuth
from ..models.core import LocationInfo, WeatherDataPoint, TimeSeriesData
from ..utils.cache import cached, cache_manager
from ..utils.logger import log_api_call, log_execution_time
from ..config import get_settings

logger = logging.getLogger(__name__)


class NASAPowerAPIService(NASAAPIBase):
    """NASA POWER API service for meteorological and solar data"""
    
    def __init__(self, api_key: Optional[str] = None, auth_service: Optional[NASAEarthdataAuth] = None):
        super().__init__(auth_service)
        self.settings = get_settings()
        self.api_key = api_key or self.settings.nasa_api_key
        self.base_url = self.settings.nasa_power_api_url
        self.version = "temporal"
        
        # Initialize HTTP client with proper headers
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.settings.api_timeout),
            headers=self._get_default_headers()
        )
        
        # Available parameters in NASA POWER API
        self.available_parameters = {
            "temperature": "T2M",  # Temperature at 2 Meters
            "temperature_max": "T2M_MAX",  # Maximum Temperature at 2 Meters
            "temperature_min": "T2M_MIN",  # Minimum Temperature at 2 Meters
            "precipitation": "PRECTOTCORR",  # Precipitation Corrected
            "wind_speed": "WS2M",  # Wind Speed at 2 Meters
            "humidity": "RH2M",  # Relative Humidity at 2 Meters
            "pressure": "PS",  # Surface Pressure
            "solar_radiation": "ALLSKY_SFC_SW_DWN",  # All Sky Surface Shortwave Downward Irradiance
            "cloud_cover": "CLOUD_AMT",  # Cloud Amount
        }

    def _get_default_headers(self) -> Dict[str, str]:
        """Get default headers for NASA POWER API requests"""
        headers = {
            "User-Agent": "NASA-Earth-Dashboard/1.0",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        
        # Add API key if available
        if self.api_key:
            headers["X-API-Key"] = self.api_key
            
        return headers

    async def test_connection(self) -> bool:
        """Test connection to NASA POWER API"""
        try:
            # Test with a simple request
            response = await self.client.get(
                f"{self.base_url}/temporal/daily/point",
                params={
                    "latitude": 0,
                    "longitude": 0,
                    "start": "20240101",
                    "end": "20240102",
                    "community": "RE",  # Renewable Energy community
                    "parameters": "T2M",
                    "format": "JSON"
                }
            )
            
            log_api_call(
                service="NASA_POWER",
                endpoint="test_connection",
                params={},
                response_status=response.status_code,
                execution_time=0.0
            )
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"NASA POWER API connection test failed: {e}")
            return False

    @cached(ttl=3600, key_prefix="nasa_weather:")
    async def get_weather_data(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
        parameters: List[str]
    ) -> Dict[str, TimeSeriesData]:
        """
        Retrieve weather data from NASA POWER API
        
        Args:
            latitude: Latitude in decimal degrees
            longitude: Longitude in decimal degrees
            start_date: Start date for data retrieval
            end_date: End date for data retrieval
            parameters: List of parameters to retrieve
            
        Returns:
            Dictionary of time series data for each parameter
        """
        try:
            # Map parameter names to NASA POWER API parameters
            nasa_params = []
            for param in parameters:
                if param in self.available_parameters:
                    nasa_params.append(self.available_parameters[param])
                else:
                    logger.warning(f"Unknown parameter: {param}")
            
            if not nasa_params:
                raise ValueError("No valid parameters specified")
            
            # Build API request parameters
            api_params = {
                "latitude": latitude,
                "longitude": longitude,
                "start": start_date.strftime("%Y%m%d"),
                "end": end_date.strftime("%Y%m%d"),
                "community": "RE",  # Renewable Energy community
                "parameters": ",".join(nasa_params),
                "format": "JSON",
                "header": "true",
                "time-standard": "LST"  # Local Solar Time
            }
            
            # Make API request
            start_time = datetime.now()
            response = await self.client.get(
                f"{self.base_url}/temporal/daily/point",
                params=api_params
            )
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Log API call
            log_api_call(
                service="NASA_POWER",
                endpoint="get_weather_data",
                params=api_params,
                response_status=response.status_code,
                execution_time=execution_time
            )
            
            if response.status_code != 200:
                raise Exception(f"NASA POWER API error: {response.status_code} - {response.text}")
            
            # Parse response
            data = response.json()
            return self._process_weather_data(data, parameters)
            
        except Exception as e:
            logger.error(f"Error fetching weather data from NASA POWER API: {e}")
            raise

    def _process_weather_data(self, raw_data: Dict[str, Any], requested_params: List[str]) -> Dict[str, TimeSeriesData]:
        """Process raw NASA POWER API response into TimeSeriesData objects"""
        result = {}
        
        try:
            properties = raw_data.get("properties", {})
            parameter_data = properties.get("parameter", {})
            
            # Parameter units mapping
            units = {
                "temperature": "°C",
                "temperature_max": "°C", 
                "temperature_min": "°C",
                "precipitation": "mm",
                "wind_speed": "m/s",
                "humidity": "%",
                "pressure": "kPa",
                "solar_radiation": "kWh/m²/day",
                "cloud_cover": "%"
            }
            
            for param in requested_params:
                if param not in self.available_parameters:
                    continue
                    
                nasa_param = self.available_parameters[param]
                if nasa_param not in parameter_data:
                    continue
                
                param_values = parameter_data[nasa_param]
                data_points = []
                
                # Convert data points
                for date_str, value in param_values.items():
                    if value is not None and value != -999:  # NASA uses -999 for missing data
                        try:
                            timestamp = datetime.strptime(date_str, "%Y%m%d")
                            
                            # Create appropriate data point based on parameter
                            if param == "temperature":
                                data_point = WeatherDataPoint(timestamp=timestamp, temperature=float(value))
                            elif param == "precipitation":
                                data_point = WeatherDataPoint(timestamp=timestamp, precipitation=float(value))
                            elif param == "wind_speed":
                                data_point = WeatherDataPoint(timestamp=timestamp, windSpeed=float(value))
                            else:
                                # Generic data point
                                data_point = WeatherDataPoint(timestamp=timestamp, temperature=float(value))
                            
                            data_points.append(data_point)
                        except (ValueError, TypeError) as e:
                            logger.warning(f"Error processing data point for {param}: {e}")
                            continue
                
                if data_points:
                    result[param] = TimeSeriesData(
                        data=data_points,
                        unit=units.get(param, ""),
                        parameter=param
                    )
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing weather data: {e}")
            raise

    async def close(self):
        """Close the HTTP client"""
        if hasattr(self, 'client'):
            await self.client.aclose()