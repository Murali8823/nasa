from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime
import uvicorn
import logging

from app.config import get_settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="NASA Earth Observation AI Dashboard",
    description="API for NASA Earth science data analysis with AI-powered insights",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "NASA Earth Observation AI Dashboard API",
        "version": "1.0.0",
        "status": "operational",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "nasa_api": "configured" if settings.nasa_api_configured else "not_configured",
            "gemini_api": "configured" if settings.gemini_configured else "not_configured",
        },
        "endpoints": {
            "weather_data": "/api/weather-data",
            "gemini_chat": "/api/gemini-chat",
            "analytics": "/api/analytics",
            "export": "/api/export",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Simple health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "nasa_api": {"status": "configured" if settings.nasa_api_configured else "not_configured"},
            "gemini_api": {"status": "configured" if settings.gemini_configured else "not_configured"}
        }
    }

# Simple weather data endpoint for testing
@app.get("/api/weather-data")
async def get_weather_data(lat: float, lon: float, start_date: str, end_date: str, parameters: str = "temperature,precipitation"):
    """Simple weather data endpoint that returns mock data"""
    
    # Mock weather data for testing
    mock_data = {
        "success": True,
        "location": {
            "latitude": lat,
            "longitude": lon,
            "name": f"Location {lat:.4f}, {lon:.4f}"
        },
        "weatherData": {
            "temperature": {
                "data": [
                    {"timestamp": "2024-01-01T00:00:00Z", "temperature": 20.5},
                    {"timestamp": "2024-01-02T00:00:00Z", "temperature": 22.1},
                    {"timestamp": "2024-01-03T00:00:00Z", "temperature": 18.7},
                    {"timestamp": "2024-01-04T00:00:00Z", "temperature": 25.3},
                    {"timestamp": "2024-01-05T00:00:00Z", "temperature": 23.8},
                ],
                "unit": "°C",
                "parameter": "temperature"
            },
            "precipitation": {
                "data": [
                    {"timestamp": "2024-01-01T00:00:00Z", "precipitation": 2.5},
                    {"timestamp": "2024-01-02T00:00:00Z", "precipitation": 0.0},
                    {"timestamp": "2024-01-03T00:00:00Z", "precipitation": 15.2},
                    {"timestamp": "2024-01-04T00:00:00Z", "precipitation": 3.1},
                    {"timestamp": "2024-01-05T00:00:00Z", "precipitation": 0.5},
                ],
                "unit": "mm",
                "parameter": "precipitation"
            },
            "windSpeed": {
                "data": [
                    {"timestamp": "2024-01-01T00:00:00Z", "windSpeed": 12.3},
                    {"timestamp": "2024-01-02T00:00:00Z", "windSpeed": 8.7},
                    {"timestamp": "2024-01-03T00:00:00Z", "windSpeed": 15.6},
                    {"timestamp": "2024-01-04T00:00:00Z", "windSpeed": 10.2},
                    {"timestamp": "2024-01-05T00:00:00Z", "windSpeed": 6.8},
                ],
                "unit": "m/s",
                "parameter": "windSpeed"
            },
            "airQuality": {
                "data": [
                    {"timestamp": "2024-01-01T00:00:00Z", "airQualityIndex": 45},
                    {"timestamp": "2024-01-02T00:00:00Z", "airQualityIndex": 52},
                    {"timestamp": "2024-01-03T00:00:00Z", "airQualityIndex": 78},
                    {"timestamp": "2024-01-04T00:00:00Z", "airQualityIndex": 38},
                    {"timestamp": "2024-01-05T00:00:00Z", "airQualityIndex": 65},
                ],
                "unit": "AQI",
                "parameter": "airQuality"
            },
            "probabilities": {
                "highTemperatureProb": 0.35,
                "heavyRainProb": 0.22,
                "poorAirQualityProb": 0.18,
                "highWindProb": 0.41
            }
        }
    }
    
    return mock_data

# Include statistical forecasting router
from app.api.statistical_forecast_endpoints import router as statistical_router
app.include_router(statistical_router)

# Gemini AI chat endpoint
@app.post("/api/gemini-chat")
async def gemini_chat(request: dict):
    """Chat endpoint using real Gemini AI"""
    
    try:
        import google.generativeai as genai
        
        # Configure Gemini
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel('gemini-pro')
        
        query = request.get("query", "")
        context = request.get("context", {})
        location = request.get("location", {})
        
        # Create context-aware prompt
        prompt = f"""
        You are an AI assistant specializing in climate and weather data analysis. 
        
        User Query: {query}
        
        Location Context: {location.get('name', 'Unknown location')} at coordinates {location.get('latitude', 'N/A')}, {location.get('longitude', 'N/A')}
        
        Weather Data Context: {context if context else 'No weather data provided'}
        
        Please provide a helpful, informative response about the weather/climate data or question. 
        Keep responses concise but informative, focusing on the scientific aspects of the data.
        """
        
        # Generate response
        response = model.generate_content(prompt)
        
        return {
            "success": True,
            "message": response.text,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Gemini API error: {str(e)}")
        
        # Fallback response
        fallback_responses = [
            f"I understand you're asking about: '{query}'. Based on typical climate patterns, I can provide some general insights about weather data analysis.",
            f"Your question about '{query}' is interesting! Weather data typically shows patterns related to seasonal variations and geographic factors.",
            f"Regarding '{query}', climate data analysis often reveals important trends in temperature, precipitation, and atmospheric conditions."
        ]
        
        import random
        response = random.choice(fallback_responses)
        
        return {
            "success": True,
            "message": response,
            "timestamp": datetime.utcnow().isoformat()
        }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )