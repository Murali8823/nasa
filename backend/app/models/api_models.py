from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from .core import WeatherData, LocationInfo, ProbabilityMetrics


class WeatherDataRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude in decimal degrees")
    start_date: datetime = Field(..., description="Start date for data query")
    end_date: datetime = Field(..., description="End date for data query")
    parameters: List[str] = Field(
        default=['temperature', 'precipitation', 'wind_speed', 'air_quality'],
        description="Weather parameters to retrieve"
    )


class WeatherAPIResponse(BaseModel):
    location: LocationInfo = Field(..., description="Location information")
    weather_data: WeatherData = Field(..., description="Weather data and probabilities")
    metadata: Dict[str, Any] = Field(..., description="Response metadata")
    success: bool = Field(True, description="Request success status")


class DateRange(BaseModel):
    start_date: datetime = Field(..., description="Start date for data query")
    end_date: datetime = Field(..., description="End date for data query")


class GeminiChatRequest(BaseModel):
    message: str = Field(..., max_length=1000, description="User message or query")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for context")
    location: Optional[LocationInfo] = Field(None, description="Location for weather context")
    date_range: Optional[DateRange] = Field(None, description="Date range for weather data")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "What's the weather like today?",
                "conversation_id": "conv_123",
                "location": {
                    "latitude": 40.7128,
                    "longitude": -74.0060
                },
                "date_range": {
                    "start_date": "2023-01-01T00:00:00Z",
                    "end_date": "2023-01-07T23:59:59Z"
                }
            }
        }


class GeminiChatResponse(BaseModel):
    conversation_id: str = Field(..., description="Conversation ID")
    response: str = Field(..., description="AI assistant response")
    confidence: float = Field(..., ge=0, le=1, description="Response confidence score")
    sources: List[str] = Field(default_factory=list, description="Data sources used")
    suggestions: List[str] = Field(default_factory=list, description="Follow-up suggestions")
    model_used: str = Field(..., description="AI model used for response")
    tokens_used: int = Field(..., description="Number of tokens used")
    timestamp: datetime = Field(..., description="Response timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "conversation_id": "conv_123",
                "response": "Based on the weather data, you can expect temperatures around 25°C with light precipitation...",
                "confidence": 0.85,
                "sources": ["NASA POWER API", "NASA GPM"],
                "suggestions": ["Ask about specific weather risks", "Get recommendations for outdoor activities"],
                "model_used": "gemini-pro",
                "tokens_used": 150,
                "timestamp": "2023-01-01T12:00:00Z"
            }
        }


class ErrorResponse(BaseModel):
    error_code: str = Field(..., description="Error code identifier")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    retry_after: Optional[int] = Field(None, description="Retry delay in seconds")
    suggestions: List[str] = Field(default_factory=list, description="Suggested actions")


class HealthCheckResponse(BaseModel):
    status: str = Field(..., description="Service health status")
    timestamp: datetime = Field(..., description="Health check timestamp")
    services: Dict[str, str] = Field(..., description="Individual service statuses")


class DataExportRequest(BaseModel):
    location: LocationInfo = Field(..., description="Location for data export")
    date_range: Dict[str, datetime] = Field(..., description="Date range for export")
    parameters: List[str] = Field(..., description="Parameters to include in export")
    format: str = Field(..., pattern="^(csv|json)$", description="Export format")


class DataExportResponse(BaseModel):
    download_url: str = Field(..., description="URL to download exported data")
    file_size: int = Field(..., description="File size in bytes")
    expires_at: datetime = Field(..., description="Download link expiration")
    format: str = Field(..., description="File format")


class ValidationErrorDetail(BaseModel):
    field: str = Field(..., description="Field name with validation error")
    message: str = Field(..., description="Validation error message")
    value: Any = Field(..., description="Invalid value")


class ValidationErrorResponse(BaseModel):
    error_code: str = Field(default="validation_error", description="Error code")
    message: str = Field(default="Validation failed", description="Error message")
    details: List[ValidationErrorDetail] = Field(..., description="Validation error details")