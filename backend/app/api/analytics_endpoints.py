from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timedelta
import logging
import numpy as np

from ..services.nasa_data_aggregator import NASADataAggregator
from ..services.data_processor import WeatherDataProcessor, ThresholdConfig
from ..models.core import LocationInfo

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analytics", tags=["analytics"])

# Global services
nasa_data_aggregator: Optional[NASADataAggregator] = None
data_processor: Optional[WeatherDataProcessor] = None


def get_nasa_aggregator():
    """Dependency to get NASA data aggregator"""
    if nasa_data_aggregator is None:
        raise HTTPException(status_code=503, detail="NASA data services not available")
    return nasa_data_aggregator


def get_data_processor():
    """Dependency to get data processor"""
    global data_processor
    if data_processor is None:
        data_processor = WeatherDataProcessor()
    return data_processor


@router.get("/climate-summary")
async def get_climate_summary(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    years: int = Query(default=5, ge=1, le=10, description="Number of years to analyze"),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Get comprehensive climate summary for a location over multiple years
    """
    try:
        end_date = date.today()
        start_date = date(end_date.year - years, end_date.month, end_date.day)
        
        # Get historical weather data
        async with aggregator:
            weather_data = await aggregator.get_comprehensive_weather_data(
                lat, lon, start_date, end_date, 
                ["temperature", "precipitation", "wind_speed", "air_quality"]
            )
        
        # Calculate comprehensive statistics
        climate_summary = {}
        
        for param_name in ["temperature", "precipitation", "wind_speed", "air_quality"]:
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
            
            if time_series.data:
                # Basic statistics
                summary = processor.calculate_statistical_summary(time_series, field_name)
                
                # Trend analysis
                trend = processor.analyze_trends(time_series, field_name)
                
                # Extreme events
                if param_name == "temperature":
                    events = processor.detect_extreme_events(time_series, field_name, "heatwave")
                elif param_name == "precipitation":
                    events = processor.detect_extreme_events(time_series, field_name, "drought")
                else:
                    events = []
                
                # Seasonal analysis
                seasonal_stats = calculate_seasonal_statistics(time_series, field_name)
                
                climate_summary[param_name] = {
                    "statistics": {
                        "mean": summary.mean,
                        "median": summary.median,
                        "std": summary.std,
                        "min": summary.min,
                        "max": summary.max,
                        "range": summary.max - summary.min,
                        "coefficient_of_variation": summary.std / summary.mean if summary.mean != 0 else 0
                    },
                    "trend": {
                        "direction": trend.trend_direction,
                        "slope": trend.slope,
                        "confidence": trend.confidence_level,
                        "annual_change": trend.slope * 365 if trend.slope else 0
                    },
                    "extreme_events": {
                        "count": len(events),
                        "events": [
                            {
                                "type": event.event_type,
                                "start": event.start_date.isoformat(),
                                "end": event.end_date.isoformat(),
                                "duration": event.duration_days,
                                "severity": event.severity,
                                "peak_value": event.peak_value
                            }
                            for event in events[:10]  # Limit to 10 most recent
                        ]
                    },
                    "seasonal": seasonal_stats,
                    "unit": time_series.unit
                }
        
        # Calculate climate indices
        climate_indices = calculate_climate_indices(weather_data, processor)
        
        return {
            "location": {"latitude": lat, "longitude": lon},
            "analysis_period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
                "years": years
            },
            "climate_summary": climate_summary,
            "climate_indices": climate_indices,
            "data_quality": processor.validate_data_quality(weather_data),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating climate summary: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate climate summary: {str(e)}")


@router.get("/compare-locations")
async def compare_locations(
    locations: str = Query(..., description="Comma-separated lat,lon pairs (e.g., '40.7,-74.0;51.5,-0.1')"),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    parameters: str = Query(default="temperature,precipitation"),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Compare weather patterns between multiple locations
    """
    try:
        # Parse locations
        location_pairs = []
        location_names = []
        for i, loc_str in enumerate(locations.split(";")):
            lat_str, lon_str = loc_str.split(",")
            lat, lon = float(lat_str.strip()), float(lon_str.strip())
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError(f"Invalid coordinates: {lat}, {lon}")
            location_pairs.append((lat, lon))
            location_names.append(f"Location_{i+1}")
        
        if len(location_pairs) > 5:  # Limit comparison
            raise HTTPException(status_code=400, detail="Maximum 5 locations for comparison")
        
        # Parse dates and parameters
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        param_list = [p.strip() for p in parameters.split(",")]
        
        # Get data for all locations
        location_data = {}
        async with aggregator:
            for i, (lat, lon) in enumerate(location_pairs):
                try:
                    weather_data = await aggregator.get_comprehensive_weather_data(
                        lat, lon, start, end, param_list
                    )
                    
                    # Calculate statistics for each parameter
                    stats = {}
                    for param in param_list:
                        if param == "temperature":
                            time_series = weather_data.temperature
                            field_name = "temperature"
                        elif param == "precipitation":
                            time_series = weather_data.precipitation
                            field_name = "precipitation"
                        elif param == "wind_speed":
                            time_series = weather_data.wind_speed
                            field_name = "wind_speed"
                        else:
                            continue
                        
                        if time_series.data:
                            summary = processor.calculate_statistical_summary(time_series, field_name)
                            stats[param] = {
                                "mean": summary.mean,
                                "median": summary.median,
                                "std": summary.std,
                                "min": summary.min,
                                "max": summary.max,
                                "unit": time_series.unit
                            }
                    
                    location_data[location_names[i]] = {
                        "coordinates": {"latitude": lat, "longitude": lon},
                        "statistics": stats,
                        "probabilities": {
                            "high_temperature": weather_data.probabilities.high_temperature_prob,
                            "heavy_rain": weather_data.probabilities.heavy_rain_prob,
                            "poor_air_quality": weather_data.probabilities.poor_air_quality_prob,
                            "high_wind": weather_data.probabilities.high_wind_prob
                        }
                    }
                    
                except Exception as e:
                    logger.error(f"Error processing location {lat}, {lon}: {e}")
                    location_data[location_names[i]] = {"error": str(e)}
        
        # Generate comparison insights
        comparison_insights = generate_comparison_insights(location_data, param_list)
        
        return {
            "comparison_period": {"start": start_date, "end": end_date},
            "parameters": param_list,
            "locations": location_data,
            "insights": comparison_insights,
            "timestamp": datetime.now().isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Error comparing locations: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to compare locations: {str(e)}")


@router.get("/risk-assessment")
async def assess_weather_risks(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    risk_types: str = Query(default="heat,flood,drought,air_quality", description="Comma-separated risk types"),
    aggregator: NASADataAggregator = Depends(get_nasa_aggregator),
    processor: WeatherDataProcessor = Depends(get_data_processor)
):
    """
    Assess weather-related risks for a location
    """
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        risk_type_list = [r.strip() for r in risk_types.split(",")]
        
        # Get weather data
        async with aggregator:
            weather_data = await aggregator.get_comprehensive_weather_data(
                lat, lon, start, end, 
                ["temperature", "precipitation", "wind_speed", "air_quality"]
            )
        
        # Assess risks
        risk_assessment = {}
        
        for risk_type in risk_type_list:
            if risk_type == "heat":
                risk_assessment["heat"] = assess_heat_risk(weather_data, processor)
            elif risk_type == "flood":
                risk_assessment["flood"] = assess_flood_risk(weather_data, processor)
            elif risk_type == "drought":
                risk_assessment["drought"] = assess_drought_risk(weather_data, processor)
            elif risk_type == "air_quality":
                risk_assessment["air_quality"] = assess_air_quality_risk(weather_data, processor)
        
        # Calculate overall risk score
        overall_risk = calculate_overall_risk_score(risk_assessment)
        
        return {
            "location": {"latitude": lat, "longitude": lon},
            "assessment_period": {"start": start_date, "end": end_date},
            "risk_assessment": risk_assessment,
            "overall_risk": overall_risk,
            "recommendations": generate_risk_recommendations(risk_assessment),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error assessing weather risks: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to assess risks: {str(e)}")


def calculate_seasonal_statistics(time_series, field_name):
    """Calculate seasonal statistics"""
    seasonal_data = {"spring": [], "summer": [], "autumn": [], "winter": []}
    
    for point in time_series.data:
        value = getattr(point, field_name, None)
        if value is not None:
            month = point.timestamp.month
            if month in [3, 4, 5]:
                seasonal_data["spring"].append(value)
            elif month in [6, 7, 8]:
                seasonal_data["summer"].append(value)
            elif month in [9, 10, 11]:
                seasonal_data["autumn"].append(value)
            else:
                seasonal_data["winter"].append(value)
    
    seasonal_stats = {}
    for season, values in seasonal_data.items():
        if values:
            seasonal_stats[season] = {
                "mean": np.mean(values),
                "std": np.std(values),
                "min": np.min(values),
                "max": np.max(values),
                "count": len(values)
            }
        else:
            seasonal_stats[season] = {"count": 0}
    
    return seasonal_stats


def calculate_climate_indices(weather_data, processor):
    """Calculate various climate indices"""
    indices = {}
    
    # Temperature-based indices
    temp_values = processor._extract_values(weather_data.temperature, "temperature")
    if temp_values:
        indices["growing_degree_days"] = sum(max(0, t - 10) for t in temp_values)  # Base 10°C
        indices["cooling_degree_days"] = sum(max(0, t - 18) for t in temp_values)  # Base 18°C
        indices["heating_degree_days"] = sum(max(0, 18 - t) for t in temp_values)  # Base 18°C
    
    # Precipitation-based indices
    precip_values = processor._extract_values(weather_data.precipitation, "precipitation")
    if precip_values:
        indices["total_precipitation"] = sum(precip_values)
        indices["wet_days"] = len([p for p in precip_values if p > 1.0])
        indices["dry_days"] = len([p for p in precip_values if p <= 1.0])
        indices["max_consecutive_dry_days"] = calculate_max_consecutive_dry_days(precip_values)
    
    return indices


def calculate_max_consecutive_dry_days(precip_values):
    """Calculate maximum consecutive dry days"""
    max_consecutive = 0
    current_consecutive = 0
    
    for precip in precip_values:
        if precip <= 1.0:  # Dry day threshold
            current_consecutive += 1
            max_consecutive = max(max_consecutive, current_consecutive)
        else:
            current_consecutive = 0
    
    return max_consecutive


def generate_comparison_insights(location_data, parameters):
    """Generate insights from location comparison"""
    insights = []
    
    # Find extremes for each parameter
    for param in parameters:
        values = {}
        for loc_name, data in location_data.items():
            if "error" not in data and param in data["statistics"]:
                values[loc_name] = data["statistics"][param]["mean"]
        
        if values:
            hottest = max(values, key=values.get)
            coldest = min(values, key=values.get)
            
            if param == "temperature":
                insights.append(f"{hottest} has the highest average temperature ({values[hottest]:.1f}°C)")
                insights.append(f"{coldest} has the lowest average temperature ({values[coldest]:.1f}°C)")
            elif param == "precipitation":
                wettest = max(values, key=values.get)
                driest = min(values, key=values.get)
                insights.append(f"{wettest} has the highest average precipitation ({values[wettest]:.1f}mm)")
                insights.append(f"{driest} has the lowest average precipitation ({values[driest]:.1f}mm)")
    
    return insights


def assess_heat_risk(weather_data, processor):
    """Assess heat-related risks"""
    temp_values = processor._extract_values(weather_data.temperature, "temperature")
    
    if not temp_values:
        return {"risk_level": "unknown", "reason": "No temperature data available"}
    
    extreme_heat_days = len([t for t in temp_values if t > 35])  # >35°C
    high_heat_days = len([t for t in temp_values if t > 30])     # >30°C
    
    heat_events = processor.detect_extreme_events(weather_data.temperature, "temperature", "heatwave")
    
    if extreme_heat_days > 10 or len(heat_events) > 3:
        risk_level = "high"
    elif high_heat_days > 20 or len(heat_events) > 1:
        risk_level = "moderate"
    else:
        risk_level = "low"
    
    return {
        "risk_level": risk_level,
        "extreme_heat_days": extreme_heat_days,
        "high_heat_days": high_heat_days,
        "heatwave_events": len(heat_events),
        "max_temperature": max(temp_values),
        "avg_temperature": np.mean(temp_values)
    }


def assess_flood_risk(weather_data, processor):
    """Assess flood-related risks"""
    precip_values = processor._extract_values(weather_data.precipitation, "precipitation")
    
    if not precip_values:
        return {"risk_level": "unknown", "reason": "No precipitation data available"}
    
    heavy_rain_days = len([p for p in precip_values if p > 50])    # >50mm/day
    extreme_rain_days = len([p for p in precip_values if p > 100]) # >100mm/day
    
    if extreme_rain_days > 2 or heavy_rain_days > 10:
        risk_level = "high"
    elif heavy_rain_days > 5:
        risk_level = "moderate"
    else:
        risk_level = "low"
    
    return {
        "risk_level": risk_level,
        "heavy_rain_days": heavy_rain_days,
        "extreme_rain_days": extreme_rain_days,
        "max_daily_precipitation": max(precip_values),
        "total_precipitation": sum(precip_values)
    }


def assess_drought_risk(weather_data, processor):
    """Assess drought-related risks"""
    precip_values = processor._extract_values(weather_data.precipitation, "precipitation")
    
    if not precip_values:
        return {"risk_level": "unknown", "reason": "No precipitation data available"}
    
    drought_events = processor.detect_extreme_events(weather_data.precipitation, "precipitation", "drought")
    dry_days = len([p for p in precip_values if p < 1.0])
    
    if len(drought_events) > 1 or dry_days > len(precip_values) * 0.8:
        risk_level = "high"
    elif len(drought_events) > 0 or dry_days > len(precip_values) * 0.6:
        risk_level = "moderate"
    else:
        risk_level = "low"
    
    return {
        "risk_level": risk_level,
        "drought_events": len(drought_events),
        "dry_days": dry_days,
        "dry_day_percentage": (dry_days / len(precip_values)) * 100,
        "avg_precipitation": np.mean(precip_values)
    }


def assess_air_quality_risk(weather_data, processor):
    """Assess air quality risks"""
    aqi_values = processor._extract_values(weather_data.air_quality, "air_quality_index")
    
    if not aqi_values:
        return {"risk_level": "unknown", "reason": "No air quality data available"}
    
    unhealthy_days = len([a for a in aqi_values if a > 150])      # Unhealthy
    moderate_days = len([a for a in aqi_values if a > 100])       # Unhealthy for sensitive groups
    
    if unhealthy_days > 10:
        risk_level = "high"
    elif moderate_days > 20:
        risk_level = "moderate"
    else:
        risk_level = "low"
    
    return {
        "risk_level": risk_level,
        "unhealthy_days": unhealthy_days,
        "moderate_pollution_days": moderate_days,
        "max_aqi": max(aqi_values),
        "avg_aqi": np.mean(aqi_values)
    }


def calculate_overall_risk_score(risk_assessment):
    """Calculate overall risk score"""
    risk_weights = {"heat": 0.3, "flood": 0.3, "drought": 0.2, "air_quality": 0.2}
    risk_scores = {"low": 1, "moderate": 2, "high": 3, "unknown": 0}
    
    total_score = 0
    total_weight = 0
    
    for risk_type, assessment in risk_assessment.items():
        if risk_type in risk_weights:
            weight = risk_weights[risk_type]
            score = risk_scores.get(assessment.get("risk_level", "unknown"), 0)
            total_score += score * weight
            total_weight += weight
    
    if total_weight == 0:
        return {"level": "unknown", "score": 0}
    
    avg_score = total_score / total_weight
    
    if avg_score >= 2.5:
        level = "high"
    elif avg_score >= 1.5:
        level = "moderate"
    else:
        level = "low"
    
    return {"level": level, "score": avg_score}


def generate_risk_recommendations(risk_assessment):
    """Generate recommendations based on risk assessment"""
    recommendations = []
    
    for risk_type, assessment in risk_assessment.items():
        risk_level = assessment.get("risk_level", "unknown")
        
        if risk_type == "heat" and risk_level in ["moderate", "high"]:
            recommendations.append("Consider heat mitigation strategies such as cooling systems and heat warnings")
        elif risk_type == "flood" and risk_level in ["moderate", "high"]:
            recommendations.append("Implement flood preparedness measures and drainage improvements")
        elif risk_type == "drought" and risk_level in ["moderate", "high"]:
            recommendations.append("Develop water conservation strategies and drought-resistant practices")
        elif risk_type == "air_quality" and risk_level in ["moderate", "high"]:
            recommendations.append("Monitor air quality regularly and consider air filtration systems")
    
    if not recommendations:
        recommendations.append("Weather risks appear to be manageable with standard precautions")
    
    return recommendations


# Initialize services function
def initialize_analytics_services(aggregator: NASADataAggregator):
    """Initialize analytics services"""
    global nasa_data_aggregator
    nasa_data_aggregator = aggregator