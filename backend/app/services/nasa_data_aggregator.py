import asyncio
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, date
import logging

from .nasa_auth import NASAEarthdataAuth
from .nasa_power_api import NASAPowerAPIService
from .nasa_ges_disc import NASAGESDiscService
from ..models.core import LocationInfo, WeatherData, TimeSeriesData, WeatherDataPoint

logger = logging.getLogger(__name__)


class NASADataAggregator:
    """
    Aggregates data from multiple NASA APIs to provide comprehensive weather information
    """
    
    def __init__(self, auth_service: Optional[NASAEarthdataAuth] = None):
        self.auth_service = auth_service or NASAEarthdataAuth()
        self.power_service = NASAPowerAPIService(self.auth_service)
        self.ges_disc_service = NASAGESDiscService(self.auth_service)

    async def __aenter__(self):
        """Async context manager entry"""
        await self.auth_service.__aenter__()
        await self.power_service.__aenter__()
        await self.ges_disc_service.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.ges_disc_service.__aexit__(exc_type, exc_val, exc_tb)
        await self.power_service.__aexit__(exc_type, exc_val, exc_tb)
        await self.auth_service.__aexit__(exc_type, exc_val, exc_tb)

    async def get_comprehensive_weather_data(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
        parameters: List[str]
    ) -> WeatherData:
        """
        Get comprehensive weather data by combining multiple NASA data sources
        
        Args:
            latitude: Latitude in decimal degrees
            longitude: Longitude in decimal degrees
            start_date: Start date for data retrieval
            end_date: End date for data retrieval
            parameters: List of weather parameters to retrieve
            
        Returns:
            WeatherData object with combined data from multiple sources
        """
        try:
            logger.info(f"Aggregating comprehensive weather data for {latitude}, {longitude}")
            
            # Create tasks for parallel data retrieval
            tasks = []
            
            # NASA POWER API data (primary source)
            power_params = [p for p in parameters if p in ["temperature", "precipitation", "wind_speed", "humidity", "pressure"]]
            if power_params:
                tasks.append(self._get_power_data(latitude, longitude, start_date, end_date, power_params))
            
            # GES DISC precipitation data (higher resolution)
            if "precipitation" in parameters:
                tasks.append(self._get_ges_disc_precipitation(latitude, longitude, start_date, end_date))
            
            # GES DISC air quality data
            if "air_quality" in parameters:
                tasks.append(self._get_ges_disc_air_quality(latitude, longitude, start_date, end_date))
            
            # Execute all tasks concurrently
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Combine results
            combined_data = self._combine_data_sources(results, parameters)
            
            # Calculate probability metrics
            probabilities = self._calculate_probabilities(combined_data)
            
            # Create WeatherData object
            weather_data = WeatherData(
                temperature=combined_data.get("temperature", self._create_empty_time_series("temperature", "°C")),
                precipitation=combined_data.get("precipitation", self._create_empty_time_series("precipitation", "mm/day")),
                wind_speed=combined_data.get("wind_speed", self._create_empty_time_series("wind_speed", "m/s")),
                air_quality=combined_data.get("air_quality", self._create_empty_time_series("air_quality", "AQI")),
                probabilities=probabilities
            )
            
            return weather_data
            
        except Exception as e:
            logger.error(f"Error aggregating comprehensive weather data: {e}")
            raise Exception(f"Failed to aggregate weather data: {e}")

    async def _get_power_data(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
        parameters: List[str]
    ) -> Dict[str, TimeSeriesData]:
        """Get data from NASA POWER API"""
        try:
            return await self.power_service.get_weather_data(
                latitude, longitude, start_date, end_date, parameters
            )
        except Exception as e:
            logger.warning(f"Failed to get POWER API data: {e}")
            return {}

    async def _get_ges_disc_precipitation(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date
    ) -> Dict[str, TimeSeriesData]:
        """Get precipitation data from GES DISC"""
        try:
            precip_data = await self.ges_disc_service.get_precipitation_data(
                latitude, longitude, start_date, end_date
            )
            return {"precipitation_hires": precip_data}
        except Exception as e:
            logger.warning(f"Failed to get GES DISC precipitation data: {e}")
            return {}

    async def _get_ges_disc_air_quality(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date
    ) -> Dict[str, TimeSeriesData]:
        """Get air quality data from GES DISC"""
        try:
            return await self.ges_disc_service.get_aerosol_data(
                latitude, longitude, start_date, end_date
            )
        except Exception as e:
            logger.warning(f"Failed to get GES DISC air quality data: {e}")
            return {}

    def _combine_data_sources(
        self,
        results: List[Any],
        requested_parameters: List[str]
    ) -> Dict[str, TimeSeriesData]:
        """Combine data from multiple sources, prioritizing higher quality sources"""
        combined = {}
        
        for result in results:
            if isinstance(result, Exception):
                logger.warning(f"Skipping failed data source: {result}")
                continue
            
            if not isinstance(result, dict):
                continue
            
            for param_name, time_series in result.items():
                if not isinstance(time_series, TimeSeriesData):
                    continue
                
                # Handle special cases for combining data
                if param_name == "precipitation_hires" and "precipitation" in requested_parameters:
                    # Use high-resolution precipitation if available
                    if "precipitation" not in combined or len(time_series.data) > len(combined["precipitation"].data):
                        combined["precipitation"] = TimeSeriesData(
                            data=time_series.data,
                            unit=time_series.unit,
                            parameter="precipitation"
                        )
                elif param_name in requested_parameters:
                    # Use first available data for each parameter
                    if param_name not in combined:
                        combined[param_name] = time_series
                    else:
                        # Merge data if both sources have data
                        combined[param_name] = self._merge_time_series(combined[param_name], time_series)
        
        return combined

    def _merge_time_series(self, ts1: TimeSeriesData, ts2: TimeSeriesData) -> TimeSeriesData:
        """Merge two time series, filling gaps where possible"""
        try:
            # Create a dictionary for quick lookup
            ts1_dict = {point.timestamp.date(): point for point in ts1.data}
            ts2_dict = {point.timestamp.date(): point for point in ts2.data}
            
            # Combine data points
            merged_points = []
            all_dates = set(ts1_dict.keys()) | set(ts2_dict.keys())
            
            for date_key in sorted(all_dates):
                point1 = ts1_dict.get(date_key)
                point2 = ts2_dict.get(date_key)
                
                if point1 and point2:
                    # Both sources have data - use ts1 (primary source)
                    merged_points.append(point1)
                elif point1:
                    merged_points.append(point1)
                elif point2:
                    merged_points.append(point2)
            
            return TimeSeriesData(
                data=merged_points,
                unit=ts1.unit,
                parameter=ts1.parameter
            )
            
        except Exception as e:
            logger.warning(f"Error merging time series: {e}")
            return ts1  # Return original if merge fails

    def _calculate_probabilities(self, data: Dict[str, TimeSeriesData]) -> Any:
        """Calculate probability metrics from the combined data"""
        from ..models.core import ProbabilityMetrics
        
        try:
            # Extract values for probability calculations
            temperatures = []
            precipitation_values = []
            wind_speeds = []
            aqi_values = []
            
            if "temperature" in data:
                temperatures = [p.temperature for p in data["temperature"].data if p.temperature is not None]
            
            if "precipitation" in data:
                precipitation_values = [p.precipitation for p in data["precipitation"].data if p.precipitation is not None]
            
            if "wind_speed" in data:
                wind_speeds = [p.wind_speed for p in data["wind_speed"].data if p.wind_speed is not None]
            
            if "air_quality" in data:
                aqi_values = [p.air_quality_index for p in data["air_quality"].data if p.air_quality_index is not None]
            
            # Calculate probabilities
            high_temp_prob = len([t for t in temperatures if t > 32.2]) / max(len(temperatures), 1)  # >90°F
            heavy_rain_prob = len([p for p in precipitation_values if p > 50]) / max(len(precipitation_values), 1)  # >50mm/day
            poor_air_quality_prob = len([a for a in aqi_values if a > 100]) / max(len(aqi_values), 1)  # AQI >100
            high_wind_prob = len([w for w in wind_speeds if w > 11.18]) / max(len(wind_speeds), 1)  # >25mph (11.18 m/s)
            
            return ProbabilityMetrics(
                high_temperature_prob=min(high_temp_prob, 1.0),
                heavy_rain_prob=min(heavy_rain_prob, 1.0),
                poor_air_quality_prob=min(poor_air_quality_prob, 1.0),
                high_wind_prob=min(high_wind_prob, 1.0)
            )
            
        except Exception as e:
            logger.error(f"Error calculating probabilities: {e}")
            # Return default probabilities if calculation fails
            return ProbabilityMetrics(
                high_temperature_prob=0.0,
                heavy_rain_prob=0.0,
                poor_air_quality_prob=0.0,
                high_wind_prob=0.0
            )

    def _create_empty_time_series(self, parameter: str, unit: str) -> TimeSeriesData:
        """Create an empty time series for missing parameters"""
        return TimeSeriesData(
            data=[],
            unit=unit,
            parameter=parameter
        )

    async def get_data_source_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all data sources"""
        status = {}
        
        try:
            # Check NASA POWER API
            power_healthy = await self.power_service.health_check()
            power_params = await self.power_service.get_available_parameters()
            
            status["nasa_power"] = {
                "healthy": power_healthy,
                "available_parameters": power_params,
                "description": "NASA POWER API - Meteorological and Solar Data"
            }
        except Exception as e:
            status["nasa_power"] = {
                "healthy": False,
                "error": str(e),
                "description": "NASA POWER API - Meteorological and Solar Data"
            }
        
        try:
            # Check GES DISC
            ges_disc_datasets = await self.ges_disc_service.get_available_datasets()
            
            status["nasa_ges_disc"] = {
                "healthy": True,
                "available_datasets": ges_disc_datasets,
                "description": "NASA GES DISC - Satellite Earth Science Data"
            }
        except Exception as e:
            status["nasa_ges_disc"] = {
                "healthy": False,
                "error": str(e),
                "description": "NASA GES DISC - Satellite Earth Science Data"
            }
        
        return status

    async def validate_location_coverage(
        self,
        latitude: float,
        longitude: float
    ) -> Dict[str, bool]:
        """Validate data coverage for a location across all sources"""
        coverage = {}
        
        try:
            # Check NASA POWER coverage
            power_valid = await self.power_service.validate_location(latitude, longitude)
            coverage["nasa_power"] = power_valid
        except Exception:
            coverage["nasa_power"] = False
        
        try:
            # Check GES DISC coverage (test with GPM dataset)
            test_date = date(2023, 1, 1)
            ges_disc_valid = await self.ges_disc_service.validate_dataset_availability(
                "gpm_precipitation", latitude, longitude, (test_date, test_date)
            )
            coverage["nasa_ges_disc"] = ges_disc_valid
        except Exception:
            coverage["nasa_ges_disc"] = False
        
        return coverage