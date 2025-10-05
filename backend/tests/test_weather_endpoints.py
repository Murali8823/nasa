import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, date

from app.main import app
from app.models.core import WeatherData, TimeSeriesData, WeatherDataPoint, ProbabilityMetrics
from app.services.data_processor import WeatherDataProcessor, StatisticalSummary, TrendAnalysis, ExtremeEvent


class TestWeatherEndpoints:
    @pytest.fixture
    def client(self):
        return TestClient(app)

    @pytest.fixture
    def mock_weather_data(self):
        return WeatherData(
            temperature=TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=25.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=35.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=28.0),
                ],
                unit="°C",
                parameter="temperature"
            ),
            precipitation=TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), precipitation=5.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), precipitation=60.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), precipitation=10.0),
                ],
                unit="mm/day",
                parameter="precipitation"
            ),
            wind_speed=TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), wind_speed=8.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), wind_speed=12.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), wind_speed=6.0),
                ],
                unit="m/s",
                parameter="wind_speed"
            ),
            air_quality=TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), air_quality_index=50),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), air_quality_index=120),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), air_quality_index=80),
                ],
                unit="AQI",
                parameter="air_quality"
            ),
            probabilities=ProbabilityMetrics(
                high_temperature_prob=0.33,
                heavy_rain_prob=0.33,
                poor_air_quality_prob=0.33,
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
        processor = MagicMock(spec=WeatherDataProcessor)
        processor.calculate_probabilities.return_value = ProbabilityMetrics(
            high_temperature_prob=0.33,
            heavy_rain_prob=0.33,
            poor_air_quality_prob=0.33,
            high_wind_prob=0.0
        )
        return processor

    def test_get_weather_data_success(self, client, mock_aggregator, mock_processor):
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/weather/data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03",
                    "parameters": "temperature,precipitation"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["success"] is True
            assert "location" in data
            assert "weather_data" in data
            assert "metadata" in data
            assert data["location"]["latitude"] == 40.7128
            assert data["location"]["longitude"] == -74.0060

    def test_get_weather_data_invalid_coordinates(self, client):
        response = client.get(
            "/api/weather/data",
            params={
                "lat": 91.0,  # Invalid latitude
                "lon": -74.0060,
                "start_date": "2023-01-01",
                "end_date": "2023-01-03"
            }
        )
        
        assert response.status_code == 422  # Validation error

    def test_get_weather_data_invalid_date_format(self, client, mock_aggregator, mock_processor):
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/weather/data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "invalid-date",
                    "end_date": "2023-01-03"
                }
            )
            
            assert response.status_code == 400
            assert "Invalid date format" in response.json()["detail"]

    def test_get_weather_data_invalid_date_range(self, client, mock_aggregator, mock_processor):
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/weather/data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-03",
                    "end_date": "2023-01-01"  # End before start
                }
            )
            
            assert response.status_code == 400
            assert "Start date must be before end date" in response.json()["detail"]

    def test_get_weather_data_date_range_too_large(self, client, mock_aggregator, mock_processor):
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/weather/data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2022-01-01",
                    "end_date": "2024-01-01"  # More than 365 days
                }
            )
            
            assert response.status_code == 400
            assert "Date range cannot exceed 365 days" in response.json()["detail"]

    def test_get_weather_statistics_success(self, client, mock_aggregator, mock_processor):
        # Mock statistical summary
        mock_summary = StatisticalSummary(
            mean=29.33, median=28.0, std=5.03, min=25.0, max=35.0,
            q25=26.5, q75=31.5, count=3, skewness=0.5, kurtosis=-1.0
        )
        mock_trend = TrendAnalysis(
            slope=1.5, intercept=25.0, r_value=0.8, p_value=0.05,
            trend_direction="increasing", confidence_level=95.0
        )
        
        mock_processor.calculate_statistical_summary.return_value = mock_summary
        mock_processor.analyze_trends.return_value = mock_trend
        
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/weather/statistics",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03",
                    "parameters": "temperature"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "statistics" in data
            assert "temperature" in data["statistics"]
            assert data["statistics"]["temperature"]["summary"]["mean"] == 29.33
            assert data["statistics"]["temperature"]["trend"]["direction"] == "increasing"

    def test_get_extreme_events_success(self, client, mock_aggregator, mock_processor):
        # Mock extreme events
        mock_events = [
            ExtremeEvent(
                event_type="heatwave",
                start_date=date(2023, 1, 2),
                end_date=date(2023, 1, 2),
                duration_days=1,
                peak_value=35.0,
                severity="moderate"
            )
        ]
        
        mock_processor.detect_extreme_events.return_value = mock_events
        
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/weather/extreme-events",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03",
                    "event_types": "heatwave"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "events" in data
            assert data["event_count"] == 1
            assert data["events"][0]["event_type"] == "heatwave"
            assert data["events"][0]["severity"] == "moderate"

    def test_assess_data_quality_success(self, client, mock_aggregator, mock_processor):
        # Mock quality report
        mock_quality_report = {
            "overall_quality": "good",
            "issues": [],
            "statistics": {
                "temperature": {
                    "completeness": 1.0,
                    "total_points": 3,
                    "valid_points": 3,
                    "missing_points": 0
                }
            },
            "recommendations": []
        }
        
        mock_processor.validate_data_quality.return_value = mock_quality_report
        
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/weather/data-quality",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "quality_assessment" in data
            assert data["quality_assessment"]["overall_quality"] == "good"

    def test_smooth_weather_data_success(self, client, mock_aggregator, mock_processor):
        # Mock smoothed time series
        smoothed_data = TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=25.5),
                WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=29.0),
                WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=28.5),
            ],
            unit="°C",
            parameter="temperature"
        )
        
        mock_processor.smooth_time_series.return_value = smoothed_data
        
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.post(
                "/api/weather/smooth",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03",
                    "parameter": "temperature",
                    "window_size": 3,
                    "method": "savgol"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "data" in data
            assert len(data["data"]) == 3
            assert data["parameter"] == "temperature"
            assert data["smoothing"]["method"] == "savgol"
            assert data["smoothing"]["window_size"] == 3

    def test_smooth_weather_data_unsupported_parameter(self, client, mock_aggregator, mock_processor):
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.post(
                "/api/weather/smooth",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03",
                    "parameter": "unsupported_param"
                }
            )
            
            assert response.status_code == 400
            assert "Unsupported parameter" in response.json()["detail"]

    def test_calculate_heat_index_success(self, client, mock_aggregator, mock_processor):
        mock_processor.calculate_heat_index.return_value = 32.5
        
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/weather/heat-index",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "heat_index_data" in data
            assert len(data["heat_index_data"]) == 3
            assert "note" in data
            assert "default humidity" in data["note"]

    def test_service_unavailable_error(self, client):
        # Test when NASA services are not available
        with patch('app.api.weather_endpoints.get_nasa_aggregator', side_effect=HTTPException(status_code=503)):
            response = client.get(
                "/api/weather/data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03"
                }
            )
            
            assert response.status_code == 503

    def test_internal_server_error(self, client, mock_aggregator, mock_processor):
        # Mock aggregator to raise an exception
        mock_aggregator.get_comprehensive_weather_data.side_effect = Exception("API Error")
        
        with patch('app.api.weather_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.weather_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/weather/data",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03"
                }
            )
            
            assert response.status_code == 500
            assert "Failed to retrieve weather data" in response.json()["detail"]

    def test_query_parameter_validation(self, client):
        # Test various parameter validation scenarios
        
        # Invalid window size
        response = client.post(
            "/api/weather/smooth",
            params={
                "lat": 40.7128,
                "lon": -74.0060,
                "start_date": "2023-01-01",
                "end_date": "2023-01-03",
                "parameter": "temperature",
                "window_size": 50  # Too large
            }
        )
        assert response.status_code == 422

        # Invalid latitude range
        response = client.get(
            "/api/weather/data",
            params={
                "lat": -95.0,  # Below -90
                "lon": -74.0060,
                "start_date": "2023-01-01",
                "end_date": "2023-01-03"
            }
        )
        assert response.status_code == 422

        # Invalid longitude range
        response = client.get(
            "/api/weather/data",
            params={
                "lat": 40.7128,
                "lon": 185.0,  # Above 180
                "start_date": "2023-01-01",
                "end_date": "2023-01-03"
            }
        )
        assert response.status_code == 422