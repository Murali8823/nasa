import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, date
import json

from app.main import app
from app.models.core import WeatherData, TimeSeriesData, WeatherDataPoint, ProbabilityMetrics


class TestExportEndpoints:
    @pytest.fixture
    def client(self):
        return TestClient(app)

    @pytest.fixture
    def mock_weather_data(self):
        return WeatherData(
            temperature=TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=25.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=27.0),
                ],
                unit="°C",
                parameter="temperature"
            ),
            precipitation=TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), precipitation=5.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), precipitation=10.0),
                ],
                unit="mm/day",
                parameter="precipitation"
            ),
            wind_speed=TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), wind_speed=8.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), wind_speed=12.0),
                ],
                unit="m/s",
                parameter="wind_speed"
            ),
            air_quality=TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), air_quality_index=50),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), air_quality_index=75),
                ],
                unit="AQI",
                parameter="air_quality"
            ),
            probabilities=ProbabilityMetrics(
                high_temperature_prob=0.2,
                heavy_rain_prob=0.1,
                poor_air_quality_prob=0.0,
                high_wind_prob=0.0
            )
        )

    @pytest.fixture
    def mock_aggregator(self, mock_weather_data):
        aggregator = AsyncMock()
        aggregator.__aenter__.return_value = aggregator
        aggregator.__aexit__.return_value = None
        aggregator.get_comprehensive_weather_data.return_value = mock_weather_data
        return aggregator

    @pytest.fixture
    def mock_processor(self):
        processor = MagicMock()
        processor.calculate_probabilities.return_value = ProbabilityMetrics(
            high_temperature_prob=0.2,
            heavy_rain_prob=0.1,
            poor_air_quality_prob=0.0,
            high_wind_prob=0.0
        )
        return processor

    def test_export_weather_data_csv_success(self, client, mock_aggregator, mock_processor):
        with patch('app.api.data_export_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.data_export_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.post(
                "/api/export/weather-data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-02",
                    "format": "csv",
                    "include_probabilities": True
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "job_id" in data
            assert data["status"] == "processing"
            assert "check_status_url" in data

    def test_export_weather_data_json_success(self, client, mock_aggregator, mock_processor):
        with patch('app.api.data_export_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.data_export_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.post(
                "/api/export/weather-data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-02",
                    "format": "json"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "processing"

    def test_export_weather_data_invalid_format(self, client, mock_aggregator, mock_processor):
        with patch('app.api.data_export_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.data_export_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.post(
                "/api/export/weather-data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-02",
                    "format": "invalid_format"
                }
            )
            
            assert response.status_code == 422  # Validation error

    def test_export_weather_data_invalid_date_range(self, client, mock_aggregator, mock_processor):
        with patch('app.api.data_export_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.data_export_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.post(
                "/api/export/weather-data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-02",
                    "end_date": "2023-01-01",  # End before start
                    "format": "csv"
                }
            )
            
            assert response.status_code == 400
            assert "Start date must be before end date" in response.json()["detail"]

    def test_batch_export_success(self, client, mock_aggregator, mock_processor):
        with patch('app.api.data_export_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.data_export_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.post(
                "/api/export/batch",
                params={
                    "locations": "40.7,-74.0;51.5,-0.1",
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-02",
                    "format": "zip"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "job_id" in data
            assert data["status"] == "processing"
            assert data["locations_count"] == 2

    def test_batch_export_too_many_locations(self, client, mock_aggregator, mock_processor):
        # Create 11 locations (exceeds limit of 10)
        locations = ";".join([f"{i},{i}" for i in range(11)])
        
        with patch('app.api.data_export_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.data_export_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.post(
                "/api/export/batch",
                params={
                    "locations": locations,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-02"
                }
            )
            
            assert response.status_code == 400
            assert "Maximum 10 locations" in response.json()["detail"]

    def test_batch_export_invalid_coordinates(self, client, mock_aggregator, mock_processor):
        with patch('app.api.data_export_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.data_export_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.post(
                "/api/export/batch",
                params={
                    "locations": "91.0,-74.0",  # Invalid latitude
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-02"
                }
            )
            
            assert response.status_code == 400
            assert "Invalid coordinates" in response.json()["detail"]

    def test_get_export_status_not_found(self, client):
        response = client.get("/api/export/status/nonexistent_job_id")
        assert response.status_code == 404
        assert "Export job not found" in response.json()["detail"]

    def test_download_export_not_found(self, client):
        response = client.get("/api/export/download/nonexistent_job_id")
        assert response.status_code == 404
        assert "Export job not found" in response.json()["detail"]

    def test_generate_csv_export(self, mock_weather_data):
        from app.api.data_export_endpoints import generate_csv_export
        from app.services.data_processor import WeatherDataProcessor
        
        processor = WeatherDataProcessor()
        csv_data = generate_csv_export(mock_weather_data, False, True, processor)
        
        assert isinstance(csv_data, bytes)
        csv_str = csv_data.decode('utf-8')
        assert "timestamp,temperature,precipitation,wind_speed,air_quality_index" in csv_str
        assert "Probability Metrics" in csv_str

    def test_generate_json_export(self, mock_weather_data):
        from app.api.data_export_endpoints import generate_json_export
        from app.services.data_processor import WeatherDataProcessor
        
        processor = WeatherDataProcessor()
        json_data = generate_json_export(mock_weather_data, False, True, processor)
        
        assert isinstance(json_data, bytes)
        json_obj = json.loads(json_data.decode('utf-8'))
        assert "weather_data" in json_obj
        assert "probabilities" in json_obj
        assert "temperature" in json_obj["weather_data"]

    def test_service_unavailable_error(self, client):
        with patch('app.api.data_export_endpoints.get_nasa_aggregator', side_effect=HTTPException(status_code=503)):
            response = client.post(
                "/api/export/weather-data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-02"
                }
            )
            
            assert response.status_code == 503

    def test_coordinate_validation(self, client):
        # Test various coordinate validation scenarios
        
        # Invalid latitude (too high)
        response = client.post(
            "/api/export/weather-data",
            params={
                "lat": 91.0,
                "lon": -74.0060,
                "start_date": "2023-01-01",
                "end_date": "2023-01-02"
            }
        )
        assert response.status_code == 422

        # Invalid longitude (too low)
        response = client.post(
            "/api/export/weather-data",
            params={
                "lat": 40.7128,
                "lon": -181.0,
                "start_date": "2023-01-01",
                "end_date": "2023-01-02"
            }
        )
        assert response.status_code == 422

    def test_export_parameter_validation(self, client):
        # Test window size validation for smoothing
        response = client.post(
            "/api/export/weather-data",
            params={
                "lat": 40.7128,
                "lon": -74.0060,
                "start_date": "2023-01-01",
                "end_date": "2023-01-02",
                "format": "csv",
                "include_statistics": "invalid_boolean"  # Should be boolean
            }
        )
        assert response.status_code == 422