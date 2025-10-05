"""
Comprehensive integration tests for the NASA Earth Dashboard API
Tests the full integration of all services and endpoints
"""

import pytest
import asyncio
from datetime import date, datetime
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock

from main import app
from app.models.core import WeatherDataPoint, TimeSeriesData, ProbabilityMetrics, WeatherData
from app.services.nasa_data_aggregator import NASADataAggregator
from app.services.data_processor import WeatherDataProcessor


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


@pytest.fixture
def mock_weather_data():
    """Mock weather data for testing"""
    return WeatherData(
        temperature=TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=20.5),
                WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=22.1),
                WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=18.7),
            ],
            unit="°C",
            parameter="temperature"
        ),
        precipitation=TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 1), precipitation=2.5),
                WeatherDataPoint(timestamp=datetime(2023, 1, 2), precipitation=0.0),
                WeatherDataPoint(timestamp=datetime(2023, 1, 3), precipitation=15.2),
            ],
            unit="mm",
            parameter="precipitation"
        ),
        wind_speed=TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 1), wind_speed=12.3),
                WeatherDataPoint(timestamp=datetime(2023, 1, 2), wind_speed=8.7),
                WeatherDataPoint(timestamp=datetime(2023, 1, 3), wind_speed=15.6),
            ],
            unit="m/s",
            parameter="wind_speed"
        ),
        air_quality=TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 1), air_quality_index=45),
                WeatherDataPoint(timestamp=datetime(2023, 1, 2), air_quality_index=52),
                WeatherDataPoint(timestamp=datetime(2023, 1, 3), air_quality_index=78),
            ],
            unit="AQI",
            parameter="air_quality"
        ),
        probabilities=ProbabilityMetrics(
            high_temperature_prob=0.35,
            heavy_rain_prob=0.22,
            poor_air_quality_prob=0.18,
            high_wind_prob=0.41
        )
    )


class TestFullIntegration:
    """Test full system integration"""

    def test_root_endpoint(self, client):
        """Test root endpoint returns system information"""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "NASA Earth Observation AI Dashboard API"
        assert data["version"] == "1.0.0"
        assert "services" in data
        assert "nasa_api" in data["services"]
        assert "gemini_api" in data["services"]
        assert "firebase" in data["services"]

    def test_health_check_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert "timestamp" in data
        assert "services" in data
        assert data["status"] in ["healthy", "degraded", "unknown"]

    @patch('main.nasa_data_aggregator')
    def test_weather_data_endpoint_integration(self, mock_aggregator, client, mock_weather_data):
        """Test weather data endpoint with full integration"""
        # Mock the aggregator
        mock_aggregator.get_comprehensive_weather_data = AsyncMock(return_value=mock_weather_data)
        mock_aggregator.__aenter__ = AsyncMock(return_value=mock_aggregator)
        mock_aggregator.__aexit__ = AsyncMock(return_value=None)
        
        response = client.get("/api/weather-data", params={
            "lat": 40.7128,
            "lon": -74.0060,
            "start_date": "2023-01-01",
            "end_date": "2023-01-03",
            "parameters": "temperature,precipitation,wind_speed,air_quality"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "location" in data
        assert "weatherData" in data
        assert "metadata" in data
        assert data["success"] is True
        
        # Verify weather data structure
        weather_data = data["weatherData"]
        assert "temperature" in weather_data
        assert "precipitation" in weather_data
        assert "windSpeed" in weather_data
        assert "airQuality" in weather_data
        assert "probabilities" in weather_data
        
        # Verify data content
        assert len(weather_data["temperature"]["data"]) == 3
        assert weather_data["temperature"]["unit"] == "°C"
        assert weather_data["probabilities"]["highTemperatureProb"] == 0.35

    @patch('main.nasa_data_aggregator')
    def test_export_endpoint_integration(self, mock_aggregator, client, mock_weather_data):
        """Test data export endpoint integration"""
        # Mock the aggregator
        mock_aggregator.get_comprehensive_weather_data = AsyncMock(return_value=mock_weather_data)
        mock_aggregator.__aenter__ = AsyncMock(return_value=mock_aggregator)
        mock_aggregator.__aexit__ = AsyncMock(return_value=None)
        
        response = client.post("/api/export/weather-data", params={
            "lat": 40.7128,
            "lon": -74.0060,
            "start_date": "2023-01-01",
            "end_date": "2023-01-03",
            "format": "json",
            "include_probabilities": True
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify export job response
        assert "job_id" in data
        assert "status" in data
        assert data["status"] == "processing"
        assert "check_status_url" in data

    def test_gemini_chat_endpoint_integration(self, client):
        """Test Gemini chat endpoint integration"""
        with patch('app.api.gemini_chat_endpoints.gemini_service') as mock_service:
            mock_service.generate_response = AsyncMock(return_value={
                "message": "Test response",
                "confidence": 0.95,
                "sources": ["NASA POWER API"],
                "suggestions": ["Try asking about temperature trends"]
            })
            
            response = client.post("/api/gemini-chat", json={
                "query": "What's the weather like?",
                "context": {
                    "temperature": {"data": [], "unit": "°C", "parameter": "temperature"},
                    "probabilities": {"highTemperatureProb": 0.3}
                }
            })
            
            assert response.status_code == 200
            data = response.json()
            
            assert "message" in data
            assert "confidence" in data
            assert "sources" in data
            assert "suggestions" in data
            assert data["success"] is True

    @patch('main.nasa_data_aggregator')
    def test_analytics_endpoint_integration(self, mock_aggregator, client, mock_weather_data):
        """Test analytics endpoint integration"""
        # Mock the aggregator
        mock_aggregator.get_comprehensive_weather_data = AsyncMock(return_value=mock_weather_data)
        mock_aggregator.__aenter__ = AsyncMock(return_value=mock_aggregator)
        mock_aggregator.__aexit__ = AsyncMock(return_value=None)
        
        response = client.get("/api/analytics/trends", params={
            "lat": 40.7128,
            "lon": -74.0060,
            "start_date": "2023-01-01",
            "end_date": "2023-01-03",
            "parameters": "temperature,precipitation"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify analytics response structure
        assert "location" in data
        assert "trends" in data
        assert "statistics" in data
        assert "insights" in data

    def test_error_handling_integration(self, client):
        """Test error handling across endpoints"""
        # Test invalid coordinates
        response = client.get("/api/weather-data", params={
            "lat": 200,  # Invalid latitude
            "lon": -74.0060,
            "start_date": "2023-01-01",
            "end_date": "2023-01-03"
        })
        assert response.status_code == 422  # Validation error
        
        # Test invalid date format
        response = client.get("/api/weather-data", params={
            "lat": 40.7128,
            "lon": -74.0060,
            "start_date": "invalid-date",
            "end_date": "2023-01-03"
        })
        assert response.status_code == 422  # Validation error
        
        # Test missing required parameters
        response = client.get("/api/weather-data")
        assert response.status_code == 422  # Missing required params

    @patch('main.nasa_data_aggregator')
    def test_cors_headers(self, mock_aggregator, client):
        """Test CORS headers are properly set"""
        response = client.options("/api/weather-data")
        
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers
        assert "access-control-allow-methods" in response.headers
        assert "access-control-allow-headers" in response.headers

    def test_api_documentation(self, client):
        """Test API documentation endpoints"""
        # Test OpenAPI schema
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        assert "openapi" in schema
        assert "info" in schema
        assert schema["info"]["title"] == "NASA Earth Observation AI Dashboard"

    @patch('main.nasa_data_aggregator')
    def test_concurrent_requests(self, mock_aggregator, client, mock_weather_data):
        """Test handling of concurrent requests"""
        import threading
        import time
        
        # Mock the aggregator
        mock_aggregator.get_comprehensive_weather_data = AsyncMock(return_value=mock_weather_data)
        mock_aggregator.__aenter__ = AsyncMock(return_value=mock_aggregator)
        mock_aggregator.__aexit__ = AsyncMock(return_value=None)
        
        results = []
        
        def make_request():
            response = client.get("/api/weather-data", params={
                "lat": 40.7128,
                "lon": -74.0060,
                "start_date": "2023-01-01",
                "end_date": "2023-01-03"
            })
            results.append(response.status_code)
        
        # Create multiple threads to make concurrent requests
        threads = []
        for _ in range(5):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # All requests should succeed
        assert all(status == 200 for status in results)
        assert len(results) == 5

    def test_rate_limiting_headers(self, client):
        """Test rate limiting headers (if implemented)"""
        response = client.get("/")
        
        # Check if rate limiting headers are present
        # This depends on whether rate limiting is implemented
        if "x-ratelimit-limit" in response.headers:
            assert "x-ratelimit-remaining" in response.headers
            assert "x-ratelimit-reset" in response.headers

    @patch('main.nasa_data_aggregator')
    def test_data_validation_integration(self, mock_aggregator, client):
        """Test data validation across the system"""
        # Test coordinate validation
        response = client.get("/api/weather-data", params={
            "lat": 40.7128,
            "lon": -74.0060,
            "start_date": "2023-01-01",
            "end_date": "2023-01-03"
        })
        
        # Should pass validation
        assert response.status_code in [200, 503]  # 503 if NASA service not configured
        
        # Test invalid coordinates
        response = client.get("/api/weather-data", params={
            "lat": 91,  # Invalid latitude
            "lon": -74.0060,
            "start_date": "2023-01-01",
            "end_date": "2023-01-03"
        })
        
        assert response.status_code == 422

    def test_service_dependencies(self, client):
        """Test service dependency handling"""
        # Test when NASA service is not configured
        response = client.get("/api/weather-data", params={
            "lat": 40.7128,
            "lon": -74.0060,
            "start_date": "2023-01-01",
            "end_date": "2023-01-03"
        })
        
        # Should either work (if configured) or return service unavailable
        assert response.status_code in [200, 503]
        
        if response.status_code == 503:
            data = response.json()
            assert "detail" in data
            assert "not configured" in data["detail"].lower()

    def test_logging_integration(self, client, caplog):
        """Test logging integration"""
        import logging
        
        with caplog.at_level(logging.INFO):
            response = client.get("/")
            
        # Should have some log entries
        assert len(caplog.records) > 0
        
        # Check for expected log messages
        log_messages = [record.message for record in caplog.records]
        assert any("NASA Earth Observation" in msg for msg in log_messages)

    @patch('main.nasa_data_aggregator')
    def test_response_format_consistency(self, mock_aggregator, client, mock_weather_data):
        """Test response format consistency across endpoints"""
        # Mock the aggregator
        mock_aggregator.get_comprehensive_weather_data = AsyncMock(return_value=mock_weather_data)
        mock_aggregator.__aenter__ = AsyncMock(return_value=mock_aggregator)
        mock_aggregator.__aexit__ = AsyncMock(return_value=None)
        
        # Test weather data endpoint
        response = client.get("/api/weather-data", params={
            "lat": 40.7128,
            "lon": -74.0060,
            "start_date": "2023-01-01",
            "end_date": "2023-01-03"
        })
        
        if response.status_code == 200:
            data = response.json()
            
            # Check consistent response structure
            assert "success" in data
            assert isinstance(data["success"], bool)
            
            if data["success"]:
                assert "weatherData" in data
                assert "location" in data
                assert "metadata" in data
            else:
                assert "error" in data

    def test_performance_monitoring(self, client):
        """Test performance monitoring capabilities"""
        import time
        
        start_time = time.time()
        response = client.get("/health")
        end_time = time.time()
        
        # Health check should be fast
        assert (end_time - start_time) < 1.0  # Less than 1 second
        assert response.status_code == 200
        
        # Response should include timing information if available
        data = response.json()
        if "response_time" in data:
            assert isinstance(data["response_time"], (int, float))
            assert data["response_time"] > 0