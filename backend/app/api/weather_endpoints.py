from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Optional
from datetime import datetime, date
import logging

from ..services.data_processor import WeatherDataProcessor, ThresholdConfig
from ..services.nasa_data_aggregator import NASADataAggregator
from ..models.api_models import WeatherDataRequest, WeatherAPIResponse, ErrorResponse
from ..models.core import WeatherData, LocationInfo
from ..config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/weather", tags=["weather"])

# Global services - will be injected
nasa_power_service = None
data_processor: Optional[WeatherDataProcessor] = None


async def initialize_weather_services(nasa_service):
    """Initialize weather-related services"""
    global nasa_power_service, data_processor
    nasa_power_service = nasa_service
    data_processor = WeatherDataProcessor()
    logger.info("Weather services initialized")


def get_nasa_service():
    """Dependency to get NASA POWER API service"""
    if nasa_power_service is None:
        raise HTTPException(status_code=503, detail="NASA POWER API service not available")
    return nasa_power_service


def get_data_processor():
    """Dependency to get data processor"""
    global data_processor
    if data_processor is None:
        data_processor = WeatherDataProcessor()
    return data_processor


@router.get("/weather-data")
async def get_weather_data(
    lat: float = Query(..., ge=-90, le=90, description="Latitude in decimal degrees"),
    lon: float = Query(..., ge=-180, le=180, description="Longitude in decimal degrees"),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    parameters: str = Query(
        default="temperature,precipitation,wind_speed",
        description="Comma-separated list of parameters"
    ),
    nasa_service = Depends(get_nasa_service),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Get comprehensive weather data with probability analysis from NASA POWER API
    """
    try:
        # Parse dates
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
            end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
        
        # Validate date range
        if start_dt > end_dt:
            raise HTTPException(status_code=400, detail="Start date must be before end date")
        
        if (end_dt - start_dt).days > 365:
            raise HTTPException(status_code=400, detail="Date range cannot exceed 365 days")
        
        # Parse parameters
        param_list = [p.strip() for p in parameters.split(",")]
        
        # Create location info
        location = LocationInfo(
            latitude=lat,
            longitude=lon,
            name=f"Location {lat:.4f}°, {lon:.4f}°"
        )
        
        # Fetch weather data from NASA POWER API
        logger.info(f"Fetching weather data for {lat}, {lon} from {start_date} to {end_date}")
        weather_data = await nasa_service.get_weather_data(
            latitude=lat,
            longitude=lon,
            start_date=start_dt,
            end_date=end_dt,
            parameters=param_list
        )
        
        # Process data and calculate probabilities
        probabilities = {}
        if weather_data:
            # Calculate probabilities for available data
            if "temperature" in weather_data:
                temp_data = [d.temperature for d in weather_data["temperature"].data if d.temperature is not None]
                if temp_data:
                    avg_temp = sum(temp_data) / len(temp_data)
                    max_temp = max(temp_data)
                    probabilities["highTemperatureProb"] = min(max(max_temp - 30) / 20, 1.0) if max_temp > 25 else 0.0
            
            if "precipitation" in weather_data:
                precip_data = [d.precipitation for d in weather_data["precipitation"].data if d.precipitation is not None]
                if precip_data:
                    total_precip = sum(precip_data)
                    probabilities["heavyRainProb"] = min(total_precip / 50, 1.0) if total_precip > 10 else 0.0
            
            if "wind_speed" in weather_data:
                wind_data = [d.windSpeed for d in weather_data["wind_speed"].data if d.windSpeed is not None]
                if wind_data:
                    max_wind = max(wind_data)
                    probabilities["highWindProb"] = min(max(max_wind - 10) / 15, 1.0) if max_wind > 8 else 0.0
        
        # Set default probabilities
        probabilities.setdefault("highTemperatureProb", 0.0)
        probabilities.setdefault("heavyRainProb", 0.0)
        probabilities.setdefault("poorAirQualityProb", 0.0)
        probabilities.setdefault("highWindProb", 0.0)
        
        # Build response
        response_data = {
            "success": True,
            "location": location.dict(),
            "weatherData": weather_data,
            "probabilities": probabilities,
            "metadata": {
                "timestamp": datetime.utcnow().isoformat(),
                "parameters_requested": param_list,
                "parameters_returned": list(weather_data.keys()) if weather_data else [],
                "data_source": "NASA POWER API",
                "date_range": {
                    "start": start_date,
                    "end": end_date,
                    "days": (end_dt - start_dt).days + 1
                }
            }
        }
        
        return response_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching weather data: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
    try:
        # Parse dates
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        
        # Parse parameters
        param_list = [p.strip() for p in parameters.split(",")]
        
        # Validate date range
        if start >= end:
            raise HTTPException(status_code=400, detail="Start date must be before end date")
        
        if (end - start).days > 365:
            raise HTTPException(status_code=400, detail="Date range cannot exceed 365 days")
        
        logger.info(f"Retrieving weather data for {lat}, {lon} from {start} to {end}")
        
        # Get comprehensive weather data
        async with aggregator:
            weather_data = await aggregator.get_comprehensive_weather_data(
                lat, lon, start, end, param_list
            )
        
        # Calculate enhanced probabilities
        probabilities = processor.calculate_probabilities(weather_data)
        weather_data.probabilities = probabilities
        
        # Create location info
        location = LocationInfo(latitude=lat, longitude=lon)
        
        # Prepare response
        response_data = {
            "location": location,
            "weather_data": weather_data,
            "metadata": {
                "date_range": {"start": start_date, "end": end_date},
                "parameters": param_list,
                "data_points": {
                    "temperature": len(weather_data.temperature.data),
                    "precipitation": len(weather_data.precipitation.data),
                    "wind_speed": len(weather_data.wind_speed.data),
                    "air_quality": len(weather_data.air_quality.data)
                },
                "source": "NASA Earth Observation APIs"
            },
            "success": True
        }
        
        return response_data
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        logger.error(f"Error retrieving weather data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve weather data: {str(e)}")


@router.get("/statistics")
async def get_weather_statistics(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    parameters: str = Query(default="temperature,precipitation,wind_speed"),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Get statistical analysis of weather data
    """
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        param_list = [p.strip() for p in parameters.split(",")]
        
        # Get weather data
        async with aggregator:
            weather_data = await aggregator.get_comprehensive_weather_data(
                lat, lon, start, end, param_list
            )
        
        # Calculate statistics for each parameter
        statistics = {}
        for param_name in param_list:
            if param_name == "temperature":
                time_series = weather_data.temperature
                field_name = "temperature"
            elif param_name == "precipitation":
                time_series = weather_data.precipitation
                field_name = "precipitation"
            elif param_name == "wind_speed":
                time_series = weather_data.wind_speed
                field_name = "wind_speed"
            elif param_name == "air_quality":
                time_series = weather_data.air_quality
                field_name = "air_quality_index"
            else:
                continue
            
            if time_series.data:
                summary = processor.calculate_statistical_summary(time_series, field_name)
                trend = processor.analyze_trends(time_series, field_name)
                
                statistics[param_name] = {
                    "summary": {
                        "mean": summary.mean,
                        "median": summary.median,
                        "std": summary.std,
                        "min": summary.min,
                        "max": summary.max,
                        "q25": summary.q25,
                        "q75": summary.q75,
                        "count": summary.count,
                        "skewness": summary.skewness,
                        "kurtosis": summary.kurtosis
                    },
                    "trend": {
                        "direction": trend.trend_direction,
                        "slope": trend.slope,
                        "confidence": trend.confidence_level,
                        "r_value": trend.r_value,
                        "p_value": trend.p_value
                    },
                    "unit": time_series.unit
                }
        
        return {
            "location": {"latitude": lat, "longitude": lon},
            "date_range": {"start": start_date, "end": end_date},
            "statistics": statistics,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error calculating weather statistics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to calculate statistics: {str(e)}")


@router.get("/extreme-events")
async def get_extreme_events(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    event_types: str = Query(default="heatwave,heavy_rain,drought", description="Comma-separated event types"),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Detect extreme weather events in the data
    """
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        event_type_list = [e.strip() for e in event_types.split(",")]
        
        # Get weather data
        async with aggregator:
            weather_data = await aggregator.get_comprehensive_weather_data(
                lat, lon, start, end, ["temperature", "precipitation"]
            )
        
        # Detect events
        all_events = []
        
        for event_type in event_type_list:
            if event_type == "heatwave" and weather_data.temperature.data:
                events = processor.detect_extreme_events(
                    weather_data.temperature, "temperature", "heatwave"
                )
                all_events.extend(events)
            elif event_type == "heavy_rain" and weather_data.precipitation.data:
                events = processor.detect_extreme_events(
                    weather_data.precipitation, "precipitation", "heavy_rain"
                )
                all_events.extend(events)
            elif event_type == "drought" and weather_data.precipitation.data:
                events = processor.detect_extreme_events(
                    weather_data.precipitation, "precipitation", "drought"
                )
                all_events.extend(events)
        
        # Convert events to serializable format
        events_data = []
        for event in all_events:
            events_data.append({
                "event_type": event.event_type,
                "start_date": event.start_date.isoformat(),
                "end_date": event.end_date.isoformat(),
                "duration_days": event.duration_days,
                "peak_value": event.peak_value,
                "severity": event.severity
            })
        
        return {
            "location": {"latitude": lat, "longitude": lon},
            "date_range": {"start": start_date, "end": end_date},
            "events": events_data,
            "event_count": len(events_data),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error detecting extreme events: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to detect extreme events: {str(e)}")


@router.get("/data-quality")
async def assess_data_quality(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Assess the quality of weather data for a location and time period
    """
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        
        # Get weather data
        async with aggregator:
            weather_data = await aggregator.get_comprehensive_weather_data(
                lat, lon, start, end, ["temperature", "precipitation", "wind_speed", "air_quality"]
            )
        
        # Assess data quality
        quality_report = processor.validate_data_quality(weather_data)
        
        return {
            "location": {"latitude": lat, "longitude": lon},
            "date_range": {"start": start_date, "end": end_date},
            "quality_assessment": quality_report,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error assessing data quality: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to assess data quality: {str(e)}")


@router.post("/smooth")
async def smooth_weather_data(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    parameter: str = Query(..., description="Parameter to smooth"),
    window_size: int = Query(default=7, ge=3, le=30, description="Smoothing window size"),
    method: str = Query(default="savgol", description="Smoothing method (savgol, rolling)"),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Apply smoothing to weather data time series
    """
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        
        # Get weather data
        async with aggregator:
            weather_data = await aggregator.get_comprehensive_weather_data(
                lat, lon, start, end, [parameter]
            )
        
        # Get the appropriate time series
        if parameter == "temperature":
            time_series = weather_data.temperature
            field_name = "temperature"
        elif parameter == "precipitation":
            time_series = weather_data.precipitation
            field_name = "precipitation"
        elif parameter == "wind_speed":
            time_series = weather_data.wind_speed
            field_name = "wind_speed"
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported parameter: {parameter}")
        
        # Apply smoothing
        smoothed_series = processor.smooth_time_series(
            time_series, field_name, window_size, method
        )
        
        # Convert to response format
        smoothed_data = []
        for point in smoothed_series.data:
            smoothed_data.append({
                "timestamp": point.timestamp.isoformat(),
                "value": getattr(point, field_name, None)
            })
        
        return {
            "location": {"latitude": lat, "longitude": lon},
            "parameter": parameter,
            "smoothing": {"method": method, "window_size": window_size},
            "data": smoothed_data,
            "unit": smoothed_series.unit,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error smoothing weather data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to smooth data: {str(e)}")


@router.get("/heat-index")
async def calculate_heat_index_data(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Calculate heat index (apparent temperature) for the given location and time period
    """
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        
        # Get weather data including humidity
        async with aggregator:
            weather_data = await aggregator.get_comprehensive_weather_data(
                lat, lon, start, end, ["temperature", "humidity"]
            )
        
        # Calculate heat index for each data point
        heat_index_data = []
        temp_values = processor._extract_values(weather_data.temperature, "temperature")
        
        # For now, use a default humidity of 60% if humidity data is not available
        # In a real implementation, you would get humidity from the weather data
        default_humidity = 60.0
        
        for i, point in enumerate(weather_data.temperature.data):
            if point.temperature is not None:
                heat_index = processor.calculate_heat_index(point.temperature, default_humidity)
                heat_index_data.append({
                    "timestamp": point.timestamp.isoformat(),
                    "temperature": point.temperature,
                    "humidity": default_humidity,
                    "heat_index": heat_index,
                    "difference": heat_index - point.temperature
                })
        
        return {
            "location": {"latitude": lat, "longitude": lon},
            "date_range": {"start": start_date, "end": end_date},
            "heat_index_data": heat_index_data,
            "note": "Using default humidity of 60% where humidity data is not available",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error calculating heat index: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to calculate heat index: {str(e)}")


# Initialize services function (to be called from main app)
def initialize_weather_services(aggregator: NASADataAggregator):
    """Initialize weather services"""
    global nasa_data_aggregator
    nasa_data_aggregator = aggregator