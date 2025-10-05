from typing import List, Tuple, Optional, Any, Dict
from datetime import datetime, timedelta
import re


def validate_coordinates(latitude: float, longitude: float) -> bool:
    """Validate latitude and longitude coordinates."""
    return -90 <= latitude <= 90 and -180 <= longitude <= 180


def validate_date_range(start_date: datetime, end_date: datetime) -> Tuple[bool, Optional[str]]:
    """Validate date range for weather data queries."""
    if start_date >= end_date:
        return False, "Start date must be before end date"
    
    if start_date > datetime.now():
        return False, "Start date cannot be in the future"
    
    # Check if date range is too large (more than 10 years)
    if (end_date - start_date).days > 3650:
        return False, "Date range cannot exceed 10 years"
    
    return True, None


def validate_weather_parameters(parameters: List[str]) -> Tuple[bool, Optional[str]]:
    """Validate weather parameter names."""
    valid_parameters = {
        'temperature', 'precipitation', 'wind_speed', 'air_quality',
        'humidity', 'pressure', 'solar_radiation', 'cloud_cover'
    }
    
    invalid_params = [p for p in parameters if p not in valid_parameters]
    if invalid_params:
        return False, f"Invalid parameters: {', '.join(invalid_params)}"
    
    return True, None


def validate_polygon_coordinates(polygon: List[Tuple[float, float]]) -> Tuple[bool, Optional[str]]:
    """Validate polygon coordinates for region selection."""
    if len(polygon) < 3:
        return False, "Polygon must have at least 3 points"
    
    for i, (lat, lon) in enumerate(polygon):
        if not validate_coordinates(lat, lon):
            return False, f"Invalid coordinates at point {i}: ({lat}, {lon})"
    
    # Check if polygon is closed (first and last points are the same)
    if polygon[0] != polygon[-1]:
        return False, "Polygon must be closed (first and last points must be the same)"
    
    return True, None


def validate_temperature_value(temperature: float, unit: str = "celsius") -> Tuple[bool, Optional[str]]:
    """Validate temperature value based on unit."""
    if unit.lower() == "celsius":
        if not -100 <= temperature <= 60:
            return False, f"Temperature {temperature}°C is outside reasonable range (-100 to 60°C)"
    elif unit.lower() == "fahrenheit":
        if not -148 <= temperature <= 140:
            return False, f"Temperature {temperature}°F is outside reasonable range (-148 to 140°F)"
    else:
        return False, f"Invalid temperature unit: {unit}"
    
    return True, None


def validate_precipitation_value(precipitation: float) -> Tuple[bool, Optional[str]]:
    """Validate precipitation value."""
    if precipitation < 0:
        return False, "Precipitation cannot be negative"
    
    if precipitation > 1000:  # Extreme rainfall threshold
        return False, f"Precipitation {precipitation}mm exceeds maximum reasonable value"
    
    return True, None


def validate_wind_speed_value(wind_speed: float) -> Tuple[bool, Optional[str]]:
    """Validate wind speed value."""
    if wind_speed < 0:
        return False, "Wind speed cannot be negative"
    
    if wind_speed > 200:  # Maximum recorded wind speed
        return False, f"Wind speed {wind_speed} m/s exceeds maximum possible value"
    
    return True, None


def validate_air_quality_index(aqi: int) -> Tuple[bool, Optional[str]]:
    """Validate Air Quality Index value."""
    if not 0 <= aqi <= 500:
        return False, f"AQI {aqi} is outside valid range (0-500)"
    
    return True, None


def validate_probability_value(probability: float) -> Tuple[bool, Optional[str]]:
    """Validate probability value (0-1 range)."""
    if not 0 <= probability <= 1:
        return False, f"Probability {probability} must be between 0 and 1"
    
    return True, None


def validate_user_query(query: str) -> Tuple[bool, Optional[str]]:
    """Validate user query for chat interface."""
    if not query or not query.strip():
        return False, "Query cannot be empty"
    
    if len(query) > 1000:
        return False, "Query exceeds maximum length of 1000 characters"
    
    # Check for potentially harmful content (basic filtering)
    harmful_patterns = [
        r'<script.*?>.*?</script>',
        r'javascript:',
        r'on\w+\s*=',
    ]
    
    for pattern in harmful_patterns:
        if re.search(pattern, query, re.IGNORECASE):
            return False, "Query contains potentially harmful content"
    
    return True, None


def validate_location_name(name: str) -> Tuple[bool, Optional[str]]:
    """Validate location name."""
    if not name or not name.strip():
        return False, "Location name cannot be empty"
    
    if len(name) > 200:
        return False, "Location name exceeds maximum length of 200 characters"
    
    # Allow letters, numbers, spaces, and common punctuation
    if not re.match(r'^[a-zA-Z0-9\s\-\.,\']+$', name):
        return False, "Location name contains invalid characters"
    
    return True, None


def sanitize_input(input_str: str) -> str:
    """Sanitize user input by removing potentially harmful content."""
    if not input_str:
        return ""
    
    # Remove HTML tags
    input_str = re.sub(r'<[^>]+>', '', input_str)
    
    # Remove script tags and javascript
    input_str = re.sub(r'<script.*?>.*?</script>', '', input_str, flags=re.IGNORECASE | re.DOTALL)
    input_str = re.sub(r'javascript:', '', input_str, flags=re.IGNORECASE)
    
    # Remove event handlers
    input_str = re.sub(r'on\w+\s*=\s*["\'][^"\']*["\']', '', input_str, flags=re.IGNORECASE)
    
    return input_str.strip()


def validate_data_quality(data_points: List[Dict[str, Any]]) -> Tuple[bool, Optional[str], List[str]]:
    """Validate data quality and return warnings for missing or suspicious values."""
    if not data_points:
        return False, "No data points provided", []
    
    warnings = []
    missing_count = 0
    
    for i, point in enumerate(data_points):
        if 'timestamp' not in point:
            return False, f"Missing timestamp in data point {i}", warnings
        
        # Count missing values
        missing_fields = []
        for field in ['temperature', 'precipitation', 'wind_speed', 'air_quality_index']:
            if field not in point or point[field] is None:
                missing_fields.append(field)
        
        if missing_fields:
            missing_count += 1
            if missing_count == 1:  # Only warn once
                warnings.append(f"Missing data detected in fields: {', '.join(set(missing_fields))}")
    
    # Warn if too much data is missing
    missing_percentage = (missing_count / len(data_points)) * 100
    if missing_percentage > 50:
        warnings.append(f"High percentage of missing data: {missing_percentage:.1f}%")
    
    return True, None, warnings