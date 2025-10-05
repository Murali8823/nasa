# 🚀 NASA Earth Dashboard Backend Architecture

This document provides a comprehensive overview of the backend architecture, logic, and implementation details for the NASA Earth Dashboard application.

## 📋 Table of Contents

- [Architecture Overview](#architecture-overview)
- [Project Structure](#project-structure)
- [Core Components](#core-components)
- [NASA API Integration](#nasa-api-integration)
- [Data Flow](#data-flow)
- [API Endpoints](#api-endpoints)
- [Services Layer](#services-layer)
- [Data Models](#data-models)
- [Error Handling](#error-handling)
- [Caching Strategy](#caching-strategy)
- [Authentication & Security](#authentication--security)
- [Configuration Management](#configuration-management)

## 🏗️ Architecture Overview

The backend follows a **layered architecture** pattern with clear separation of concerns:

```
┌─────────────────┐
│   API Layer     │  ← FastAPI endpoints
├─────────────────┤
│ Services Layer  │  ← Business logic & external API integration
├─────────────────┤
│  Models Layer   │  ← Data models & validation
├─────────────────┤
│ Utils & Config  │  ← Utilities, caching, logging
└─────────────────┘
```

### Technology Stack
- **Framework**: FastAPI (Python 3.11+)
- **HTTP Client**: httpx for async requests
- **Validation**: Pydantic models
- **AI Integration**: Google Gemini API
- **NASA Data**: NASA POWER API & NASA Earthdata
- **Caching**: Custom in-memory + file-based caching
- **Logging**: Structured JSON logging
- **Testing**: pytest with async support

## 📁 Project Structure

```
backend/
├── app/
│   ├── api/                    # API endpoints
│   │   ├── weather_endpoints.py
│   │   ├── gemini_chat_endpoints.py
│   │   ├── analytics_endpoints.py
│   │   └── data_export_endpoints.py
│   ├── services/               # Business logic services
│   │   ├── nasa_auth.py
│   │   ├── nasa_power_api.py
│   │   ├── nasa_ges_disc.py
│   │   ├── nasa_data_aggregator.py
│   │   ├── gemini_ai_service.py
│   │   └── data_processor.py
│   ├── models/                 # Data models
│   │   ├── core.py
│   │   └── api_models.py
│   ├── utils/                  # Utilities
│   │   ├── validation.py
│   │   ├── logger.py
│   │   └── cache.py
│   ├── middleware/             # Custom middleware
│   │   └── error_handler.py
│   └── config.py              # Configuration management
├── tests/                     # Test suite
└── main.py                   # Application entry point
```

## 🔧 Core Components

### 1. FastAPI Application (`main.py`)
The main application entry point that:
- Initializes the FastAPI app with metadata
- Configures CORS middleware
- Adds custom error handling middleware
- Registers API routers
- Provides health check endpoints

```python
app = FastAPI(
    title="NASA Earth Observation AI Dashboard",
    description="API for NASA Earth science data analysis with AI-powered insights",
    version="1.0.0"
)
```

### 2. Configuration Management (`app/config.py`)
Centralized configuration using Pydantic Settings:
- Environment variable management
- API key validation
- Default value handling
- Type safety

```python
class Settings(BaseSettings):
    nasa_api_key: str
    gemini_api_key: str
    firebase_project_id: Optional[str] = None
    environment: str = "development"
    log_level: str = "INFO"
```

## 🛰️ NASA API Integration

### NASA API Keys Usage

The backend integrates with multiple NASA services using API keys:

#### 1. **NASA POWER API** (`app/services/nasa_power_api.py`)
- **Purpose**: Retrieves meteorological and solar data
- **API Key Usage**: 
  ```python
  # API key is used in headers for authentication
  headers = {
      "X-API-Key": self.api_key,
      "User-Agent": "NASA-Earth-Dashboard/1.0"
  }
  ```
- **Base URL**: `https://power.larc.nasa.gov/api`
- **Data Retrieved**: Temperature, precipitation, wind speed, solar irradiance

#### 2. **NASA Earthdata Login** (`app/services/nasa_auth.py`)
- **Purpose**: Authentication for NASA Earthdata services
- **API Key Usage**: OAuth2 flow with client credentials
- **Services**: GES DISC, Giovanni, other NASA data portals

#### 3. **NASA GES DISC API** (`app/services/nasa_ges_disc.py`)
- **Purpose**: Access to NASA's Goddard Earth Sciences Data and Information Services Center
- **API Key Usage**: Bearer token authentication
- **Data Retrieved**: Satellite imagery, atmospheric data, climate datasets

### API Integration Logic

```python
class NASAPowerAPIService:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://power.larc.nasa.gov/api"
    
    async def get_weather_data(self, lat: float, lon: float, 
                              start_date: date, end_date: date):
        """Fetch weather data from NASA POWER API"""
        params = {
            "latitude": lat,
            "longitude": lon,
            "start": start_date.strftime("%Y%m%d"),
            "end": end_date.strftime("%Y%m%d"),
            "community": "RE",  # Renewable Energy community
            "parameters": "T2M,PRECTOTCORR,WS10M,QV2M",
            "format": "JSON"
        }
        
        headers = {
            "X-API-Key": self.api_key,
            "Accept": "application/json"
        }
        
        response = await self.client.get(
            f"{self.base_url}/temporal/daily/point",
            params=params,
            headers=headers
        )
        
        return self._process_response(response)
```

## 🔄 Data Flow

### 1. Request Processing Flow
```
Frontend Request → FastAPI Endpoint → Service Layer → NASA API → Data Processing → Response
```

### 2. Weather Data Flow
1. **Frontend** sends coordinates and date range
2. **API Endpoint** validates input parameters
3. **NASA Service** fetches raw data from NASA POWER API
4. **Data Processor** transforms and aggregates data
5. **Cache Layer** stores processed results
6. **Response** returns formatted weather data

### 3. AI Chat Flow
1. **Frontend** sends user query with weather context
2. **Chat Endpoint** validates and formats request
3. **Gemini Service** processes query with context
4. **Response** returns AI-generated insights

## 🌐 API Endpoints

### Weather Data Endpoints (`app/api/weather_endpoints.py`)

#### `GET /api/weather-data`
Retrieves comprehensive weather data for a location.

**Parameters:**
- `lat`: Latitude (-90 to 90)
- `lon`: Longitude (-180 to 180)
- `start_date`: Start date (YYYY-MM-DD)
- `end_date`: End date (YYYY-MM-DD)
- `parameters`: Comma-separated parameter list

**Response:**
```json
{
  "success": true,
  "location": {
    "latitude": 40.7128,
    "longitude": -74.0060,
    "name": "New York City, NY"
  },
  "weatherData": {
    "temperature": {
      "data": [...],
      "unit": "°C",
      "parameter": "temperature"
    },
    "probabilities": {
      "highTemperatureProb": 0.35
    }
  }
}
```

### AI Chat Endpoints (`app/api/gemini_chat_endpoints.py`)

#### `POST /api/gemini-chat`
Processes natural language queries about weather data.

**Request Body:**
```json
{
  "query": "What's the weather trend?",
  "context": { /* weather data */ },
  "location": { /* location info */ }
}
```

### Analytics Endpoints (`app/api/analytics_endpoints.py`)

#### `GET /api/analytics/trends`
Provides weather trend analysis and predictions.

#### `GET /api/analytics/statistics`
Returns statistical summaries of weather data.

### Data Export Endpoints (`app/api/data_export_endpoints.py`)

#### `POST /api/export/weather-data`
Initiates weather data export in various formats (CSV, JSON, Excel).

## 🔧 Services Layer

### 1. NASA Authentication Service (`app/services/nasa_auth.py`)
Handles authentication with NASA services:
- OAuth2 token management
- API key validation
- Session management
- Rate limiting compliance

### 2. NASA POWER API Service (`app/services/nasa_power_api.py`)
Core service for weather data retrieval:
- **Caching**: 1-hour cache for identical requests
- **Rate Limiting**: Respects NASA API limits
- **Error Handling**: Comprehensive error recovery
- **Data Validation**: Ensures data quality

### 3. Data Processor Service (`app/services/data_processor.py`)
Processes and analyzes raw NASA data:
- **Probability Calculations**: Extreme weather event probabilities
- **Trend Analysis**: Statistical trend detection
- **Data Aggregation**: Time series processing
- **Quality Control**: Data validation and cleaning

### 4. Gemini AI Service (`app/services/gemini_ai_service.py`)
Integrates with Google's Gemini AI:
- **Context Formatting**: Structures weather data for AI
- **Query Processing**: Natural language understanding
- **Response Generation**: Contextual climate insights

## 📊 Data Models

### Core Models (`app/models/core.py`)

```python
class LocationInfo(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    name: Optional[str] = None

class WeatherDataPoint(BaseModel):
    timestamp: datetime
    temperature: Optional[float] = None
    precipitation: Optional[float] = None
    windSpeed: Optional[float] = None
    airQualityIndex: Optional[int] = None

class TimeSeriesData(BaseModel):
    data: List[WeatherDataPoint]
    unit: str
    parameter: str

class ProbabilityMetrics(BaseModel):
    highTemperatureProb: float = Field(..., ge=0, le=1)
    heavyRainProb: float = Field(..., ge=0, le=1)
    poorAirQualityProb: float = Field(..., ge=0, le=1)
    highWindProb: float = Field(..., ge=0, le=1)
```

## ⚠️ Error Handling

### Custom Error Classes (`app/middleware/error_handler.py`)

```python
class NASAAPIError(APIError):
    """Raised when NASA API calls fail"""
    def __init__(self, message: str, api_endpoint: str = None):
        super().__init__(
            message=message,
            status_code=503,
            error_code="NASA_API_ERROR"
        )

class GeminiAPIError(APIError):
    """Raised when Gemini API calls fail"""
    
class DataProcessingError(APIError):
    """Raised when data processing fails"""
```

### Error Handling Middleware
- **Global Exception Handling**: Catches all unhandled exceptions
- **Request Tracking**: Assigns unique request IDs
- **Structured Logging**: JSON-formatted error logs
- **User-Friendly Responses**: Sanitized error messages

## 🗄️ Caching Strategy

### Multi-Level Caching (`app/utils/cache.py`)

#### 1. In-Memory Cache
- **TTL**: 5 minutes for frequently accessed data
- **Size Limit**: 100 entries with LRU eviction
- **Use Case**: API responses, processed data

#### 2. File-Based Cache
- **TTL**: 1 hour for NASA API responses
- **Storage**: JSON files with metadata
- **Use Case**: Raw NASA data, expensive computations

#### 3. Cache Decorators
```python
@cached(ttl=3600, key_prefix="nasa_weather:")
async def get_weather_data(self, lat: float, lon: float, ...):
    # Expensive NASA API call
    return processed_data
```

## 🔐 Authentication & Security

### API Key Management
- **Environment Variables**: Secure storage of API keys
- **Validation**: Startup validation of required keys
- **Rotation**: Support for key rotation without downtime

### Security Headers
- **CORS**: Configurable cross-origin resource sharing
- **Rate Limiting**: Per-IP request limiting
- **Input Validation**: Pydantic model validation
- **Error Sanitization**: No sensitive data in error responses

## ⚙️ Configuration Management

### Environment Variables
```bash
# NASA API Configuration
NASA_API_KEY=your_nasa_api_key_here
NASA_BASE_URL=https://power.larc.nasa.gov/api

# Google Gemini AI Configuration
GEMINI_API_KEY=your_gemini_api_key_here

# Application Configuration
ENVIRONMENT=development
LOG_LEVEL=INFO
CORS_ORIGINS=["http://localhost:3000"]
```

### Configuration Loading
```python
@lru_cache()
def get_settings():
    return Settings()

# Usage throughout the application
settings = get_settings()
nasa_service = NASAPowerAPIService(settings.nasa_api_key)
```

## 📝 Logging & Monitoring

### Structured Logging (`app/utils/logger.py`)
- **JSON Format**: Machine-readable logs
- **Request Tracking**: Unique request IDs
- **Performance Metrics**: API call timing
- **Error Context**: Detailed error information

### Log Categories
- **Application Logs**: General application events
- **API Call Logs**: External API interactions
- **Performance Logs**: Timing and metrics
- **Error Logs**: Exception details and stack traces

## 🧪 Testing Strategy

### Test Structure
```
tests/
├── test_nasa_power_api.py      # NASA API integration tests
├── test_gemini_ai_service.py   # AI service tests
├── test_data_processor.py      # Data processing tests
├── test_weather_endpoints.py   # API endpoint tests
└── test_integration_full.py    # End-to-end tests
```

### Test Types
- **Unit Tests**: Individual component testing
- **Integration Tests**: Service interaction testing
- **API Tests**: Endpoint behavior testing
- **Mock Tests**: External API simulation

## 🚀 Performance Optimizations

### 1. Async Processing
- **httpx**: Async HTTP client for external APIs
- **FastAPI**: Async endpoint handlers
- **Concurrent Requests**: Parallel NASA API calls

### 2. Caching Strategy
- **Multi-level caching**: Memory + file-based
- **Smart invalidation**: TTL-based cache expiry
- **Cache warming**: Preload frequently accessed data

### 3. Data Processing
- **Batch Processing**: Efficient data aggregation
- **Lazy Loading**: On-demand data processing
- **Memory Management**: Efficient data structures

## 🔧 Development & Deployment

### Local Development
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Production Deployment
- **Docker**: Containerized deployment
- **Gunicorn**: Production WSGI server
- **Health Checks**: Endpoint monitoring
- **Logging**: Structured production logs

## 📚 API Documentation

The backend automatically generates interactive API documentation:
- **Swagger UI**: Available at `/docs`
- **ReDoc**: Available at `/redoc`
- **OpenAPI Schema**: Available at `/openapi.json`

## 🔍 Monitoring & Health Checks

### Health Check Endpoint (`GET /health`)
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "services": {
    "nasa_api": {"status": "healthy", "response_time": 0.1},
    "gemini_api": {"status": "healthy", "response_time": 0.2}
  },
  "errors": {
    "total_error_occurrences": 0,
    "most_common_errors": []
  }
}
```

This comprehensive backend architecture provides a robust, scalable, and maintainable foundation for the NASA Earth Dashboard application, with proper integration of NASA APIs and modern Python development practices.