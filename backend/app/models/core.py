from pydantic import BaseModel, Field, validator
from typing import Optional, List, Tuple
from datetime import datetime
from enum import Enum


class TemperatureUnit(str, Enum):
    CELSIUS = "celsius"
    FAHRENHEIT = "fahrenheit"


class Theme(str, Enum):
    LIGHT = "light"
    DARK = "dark"


class LocationInfo(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude in decimal degrees")
    name: Optional[str] = Field(None, max_length=200, description="Location name")
    country: Optional[str] = Field(None, max_length=100, description="Country name")
    region_polygon: Optional[List[Tuple[float, float]]] = Field(
        None, description="Polygon coordinates for region selection"
    )

    @validator('region_polygon')
    def validate_polygon(cls, v):
        if v is not None:
            if len(v) < 3:
                raise ValueError('Polygon must have at least 3 points')
            for point in v:
                if len(point) != 2:
                    raise ValueError('Each polygon point must have exactly 2 coordinates')
                lat, lon = point
                if not (-90 <= lat <= 90):
                    raise ValueError(f'Invalid latitude: {lat}')
                if not (-180 <= lon <= 180):
                    raise ValueError(f'Invalid longitude: {lon}')
        return v


class WeatherDataPoint(BaseModel):
    timestamp: datetime = Field(..., description="Data point timestamp")
    temperature: Optional[float] = Field(None, description="Temperature value")
    precipitation: Optional[float] = Field(None, ge=0, description="Precipitation in mm")
    wind_speed: Optional[float] = Field(None, ge=0, description="Wind speed in m/s")
    air_quality_index: Optional[int] = Field(None, ge=0, le=500, description="Air Quality Index")

    @validator('temperature')
    def validate_temperature(cls, v):
        if v is not None and not (-100 <= v <= 60):  # Reasonable temperature range in Celsius
            raise ValueError(f'Temperature {v}°C is outside reasonable range (-100 to 60°C)')
        return v

    @validator('wind_speed')
    def validate_wind_speed(cls, v):
        if v is not None and v > 200:  # Maximum recorded wind speed
            raise ValueError(f'Wind speed {v} m/s exceeds maximum possible value')
        return v


class TimeSeriesData(BaseModel):
    data: List[WeatherDataPoint] = Field(..., description="List of weather data points")
    unit: str = Field(..., max_length=20, description="Unit of measurement")
    parameter: str = Field(..., max_length=50, description="Parameter name")

    @validator('data')
    def validate_data_not_empty(cls, v):
        if not v:
            raise ValueError('Time series data cannot be empty')
        return v


class ProbabilityMetrics(BaseModel):
    high_temperature_prob: float = Field(
        ..., ge=0, le=1, description="Probability of temperature >90°F (0-1)"
    )
    heavy_rain_prob: float = Field(
        ..., ge=0, le=1, description="Probability of rainfall >50mm/day (0-1)"
    )
    poor_air_quality_prob: float = Field(
        ..., ge=0, le=1, description="Probability of AQI >100 (0-1)"
    )
    high_wind_prob: float = Field(
        ..., ge=0, le=1, description="Probability of wind >25mph (0-1)"
    )


class WeatherData(BaseModel):
    temperature: TimeSeriesData = Field(..., description="Temperature time series")
    precipitation: TimeSeriesData = Field(..., description="Precipitation time series")
    wind_speed: TimeSeriesData = Field(..., description="Wind speed time series")
    air_quality: TimeSeriesData = Field(..., description="Air quality time series")
    probabilities: ProbabilityMetrics = Field(..., description="Probability metrics")


class DateRange(BaseModel):
    start_date: datetime = Field(..., description="Start date for data query")
    end_date: datetime = Field(..., description="End date for data query")

    @validator('end_date')
    def validate_date_range(cls, v, values):
        if 'start_date' in values and v <= values['start_date']:
            raise ValueError('End date must be after start date')
        return v

    @validator('start_date')
    def validate_start_date_not_future(cls, v):
        if v > datetime.now():
            raise ValueError('Start date cannot be in the future')
        return v


class ChatMessage(BaseModel):
    id: str = Field(..., description="Unique message identifier")
    content: str = Field(..., max_length=2000, description="Message content")
    sender: str = Field(..., pattern="^(user|assistant)$", description="Message sender")
    timestamp: datetime = Field(..., description="Message timestamp")
    context: Optional[WeatherData] = Field(None, description="Weather data context")


class UserPreferences(BaseModel):
    temperature_unit: TemperatureUnit = Field(
        TemperatureUnit.CELSIUS, description="Preferred temperature unit"
    )
    theme: Theme = Field(Theme.LIGHT, description="UI theme preference")
    default_map_view: Tuple[float, float] = Field(
        (0.0, 0.0), description="Default map center coordinates"
    )

    @validator('default_map_view')
    def validate_map_view(cls, v):
        lat, lon = v
        if not (-90 <= lat <= 90):
            raise ValueError(f'Invalid default map latitude: {lat}')
        if not (-180 <= lon <= 180):
            raise ValueError(f'Invalid default map longitude: {lon}')
        return v


class QueryRecord(BaseModel):
    id: str = Field(..., description="Unique query identifier")
    location: LocationInfo = Field(..., description="Query location")
    date_range: DateRange = Field(..., description="Query date range")
    timestamp: datetime = Field(..., description="Query timestamp")
    parameters: List[str] = Field(..., description="Requested parameters")

    @validator('parameters')
    def validate_parameters(cls, v):
        valid_params = {'temperature', 'precipitation', 'wind_speed', 'air_quality'}
        for param in v:
            if param not in valid_params:
                raise ValueError(f'Invalid parameter: {param}')
        return v


class UserProfile(BaseModel):
    user_id: str = Field(..., description="Unique user identifier")
    saved_locations: List[LocationInfo] = Field(
        default_factory=list, description="User's saved locations"
    )
    query_history: List[QueryRecord] = Field(
        default_factory=list, description="User's query history"
    )
    preferences: UserPreferences = Field(
        default_factory=UserPreferences, description="User preferences"
    )

    @validator('saved_locations')
    def validate_saved_locations_limit(cls, v):
        if len(v) > 50:  # Reasonable limit
            raise ValueError('Cannot save more than 50 locations')
        return v