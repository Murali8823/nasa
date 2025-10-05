import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, date

from app.main import app
from app.models.core import WeatherData, TimeSeriesData, WeatherDataPoint, ProbabilityMetrics
from app.services.data_processor import StatisticalSummary, TrendAnalysis, ExtremeEvent


class TestAnalyticsEndpoints:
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
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), precipitation=0.5),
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
                heavy_rain_prob=0.0,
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
        processor = MagicMock()
        
        # Mock statistical summary
        processor.calculate_statistical_summary.return_value = StatisticalSummary(
            mean=29.33, median=28.0, std=5.03, min=25.0, max=35.0,
            q25=26.5, q75=31.5, count=3, skewness=0.5, kurtosis=-1.0
        )
        
        # Mock trend analysis
        processor.analyze_trends.return_value = TrendAnalysis(
            slope=1.5, intercept=25.0, r_value=0.8, p_value=0.05,
            trend_direction="increasing", confidence_level=95.0
        )
        
        # Mock extreme events
        processor.detect_extreme_events.return_value = [
            ExtremeEvent(
                event_type="heatwave",
                start_date=date(2023, 1, 2),
                end_date=date(2023, 1, 2),
                duration_days=1,
                peak_value=35.0,
                severity="moderate"
            )
        ]
        
        # Mock data quality
        processor.validate_data_quality.return_value = {
            "overall_quality": "good",
            "issues": [],
            "statistics": {},
            "recommendations": []
        }
        
        # Mock extract values
        processor._extract_values.return_value = [25.0, 35.0, 28.0]
        
        return processor

    def test_get_climate_summary_success(self, client, mock_aggregator, mock_processor):
        with patch('app.api.analytics_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.analytics_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/analytics/climate-summary",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "years": 3
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "location" in data
            assert "analysis_period" in data
            assert "climate_summary" in data
            assert "climate_indices" in data
            assert data["location"]["latitude"] == 40.7128
            assert data["analysis_period"]["years"] == 3

    def test_get_climate_summary_invalid_years(self, client, mock_aggregator, mock_processor):
        with patch('app.api.analytics_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.analytics_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/analytics/climate-summary",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "years": 15  # Exceeds maximum of 10
                }
            )
            
            assert response.status_code == 422  # Validation error

    def test_compare_locations_success(self, client, mock_aggregator, mock_processor):
        with patch('app.api.analytics_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.analytics_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/analytics/compare-locations",
                params={
                    "locations": "40.7,-74.0;51.5,-0.1",
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03",
                    "parameters": "temperature,precipitation"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "comparison_period" in data
            assert "locations" in data
            assert "insights" in data
            assert len(data["locations"]) == 2
            assert "Location_1" in data["locations"]
            assert "Location_2" in data["locations"]

    def test_compare_locations_too_many(self, client, mock_aggregator, mock_processor):
        # Create 6 locations (exceeds limit of 5)
        locations = ";".join([f"{i},{i}" for i in range(6)])
        
        with patch('app.api.analytics_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.analytics_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/analytics/compare-locations",
                params={
                    "locations": locations,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03"
                }
            )
            
            assert response.status_code == 400
            assert "Maximum 5 locations" in response.json()["detail"]

    def test_compare_locations_invalid_coordinates(self, client, mock_aggregator, mock_processor):
        with patch('app.api.analytics_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.analytics_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/analytics/compare-locations",
                params={
                    "locations": "91.0,-74.0",  # Invalid latitude
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03"
                }
            )
            
            assert response.status_code == 400
            assert "Invalid coordinates" in response.json()["detail"]

    def test_assess_weather_risks_success(self, client, mock_aggregator, mock_processor):
        with patch('app.api.analytics_endpoints.get_nasa_aggregator', return_value=mock_aggregator), \
             patch('app.api.analytics_endpoints.get_data_processor', return_value=mock_processor):
            
            response = client.get(
                "/api/analytics/risk-assessment",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060,
                    "start_date": "2023-01-01",
                    "end_date": "2023-01-03",
                    "risk_types": "heat,flood,drought"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "location" in data
            assert "assessment_period" in data
            assert "risk_assessment" in data
            assert "overall_risk" in data
            assert "recommendations" in data
            
            # Check that requested risk types are present
            assert "heat" in data["risk_assessment"]
            assert "flood" in data["risk_assessment"]
            assert "drought" in data["risk_assessment"]

    def test_calculate_seasonal_statistics(self):
        from app.api.analytics_endpoints import calculate_seasonal_statistics
        from app.models.core import TimeSeriesData, WeatherDataPoint
        
        # Create test data with different seasons
        data_points = [
            WeatherDataPoint(timestamp=datetime(2023, 3, 15), temperature=15.0),  # Spring
            WeatherDataPoint(timestamp=datetime(2023, 6, 15), temperature=25.0),  # Summer
            WeatherDataPoint(timestamp=datetime(2023, 9, 15), temperature=20.0),  # Autumn
            WeatherDataPoint(timestamp=datetime(2023, 12, 15), temperature=5.0),  # Winter
        ]
        time_series = TimeSeriesData(data=data_points, unit="°C", parameter="temperature")
        
        seasonal_stats = calculate_seasonal_statistics(time_series, "temperature")
        
        assert "spring" in seasonal_stats
        assert "summer" in seasonal_stats
        assert "autumn" in seasonal_stats
        assert "winter" in seasonal_stats
        
        assert seasonal_stats["spring"]["mean"] == 15.0
        assert seasonal_stats["summer"]["mean"] == 25.0
        assert seasonal_stats["autumn"]["mean"] == 20.0
        assert seasonal_stats["winter"]["mean"] == 5.0

    def test_calculate_climate_indices(self, mock_weather_data):
        from app.api.analytics_endpoints import calculate_climate_indices
        from app.services.data_processor import WeatherDataProcessor
        
        processor = WeatherDataProcessor()
        indices = calculate_climate_indices(mock_weather_data, processor)
        
        assert "growing_degree_days" in indices
        assert "cooling_degree_days" in indices
        assert "heating_degree_days" in indices
        assert "total_precipitation" in indices
        assert "wet_days" in indices
        assert "dry_days" in indices

    def test_assess_heat_risk(self, mock_weather_data):
        from app.api.analytics_endpoints import assess_heat_risk
        from app.services.data_processor import WeatherDataProcessor
        
        processor = WeatherDataProcessor()
        risk_assessment = assess_heat_risk(mock_weather_data, processor)
        
        assert "risk_level" in risk_assessment
        assert "extreme_heat_days" in risk_assessment
        assert "high_heat_days" in risk_assessment
        assert "max_temperature" in risk_assessment
        assert risk_assessment["risk_level"] in ["low", "moderate", "high"]

    def test_assess_flood_risk(self, mock_weather_data):
        from app.api.analytics_endpoints import assess_flood_risk
        from app.services.data_processor import WeatherDataProcessor
        
        processor = WeatherDataProcessor()
        risk_assessment = assess_flood_risk(mock_weather_data, processor)
        
        assert "risk_level" in risk_assessment
        assert "heavy_rain_days" in risk_assessment
        assert "extreme_rain_days" in risk_assessment
        assert "total_precipitation" in risk_assessment
        assert risk_assessment["risk_level"] in ["low", "moderate", "high"]

    def test_assess_drought_risk(self, mock_weather_data):
        from app.api.analytics_endpoints import assess_drought_risk
        from app.services.data_processor import WeatherDataProcessor
        
        processor = WeatherDataProcessor()
        risk_assessment = assess_drought_risk(mock_weather_data, processor)
        
        assert "risk_level" in risk_assessment
        assert "drought_events" in risk_assessment
        assert "dry_days" in risk_assessment
        assert "dry_day_percentage" in risk_assessment
        assert risk_assessment["risk_level"] in ["low", "moderate", "high"]

    def test_assess_air_quality_risk(self, mock_weather_data):
        from app.api.analytics_endpoints import assess_air_quality_risk
        from app.services.data_processor import WeatherDataProcessor
        
        processor = WeatherDataProcessor()
        risk_assessment = assess_air_quality_risk(mock_weather_data, processor)
        
        assert "risk_level" in risk_assessment
        assert "unhealthy_days" in risk_assessment
        assert "moderate_pollution_days" in risk_assessment
        assert "max_aqi" in risk_assessment
        assert risk_assessment["risk_level"] in ["low", "moderate", "high"]

    def test_calculate_overall_risk_score(self):
        from app.api.analytics_endpoints import calculate_overall_risk_score
        
        risk_assessment = {
            "heat": {"risk_level": "high"},
            "flood": {"risk_level": "moderate"},
            "drought": {"risk_level": "low"},
            "air_quality": {"risk_level": "moderate"}
        }
        
        overall_risk = calculate_overall_risk_score(risk_assessment)
        
        assert "level" in overall_risk
        assert "score" in overall_risk
        assert overall_risk["level"] in ["low", "moderate", "high"]
        assert 0 <= overall_risk["score"] <= 3

    def test_generate_risk_recommendations(self):
        from app.api.analytics_endpoints import generate_risk_recommendations
        
        risk_assessment = {
            "heat": {"risk_level": "high"},
            "flood": {"risk_level": "moderate"},
            "drought": {"risk_level": "low"},
            "air_quality": {"risk_level": "high"}
        }
        
        recommendations = generate_risk_recommendations(risk_assessment)
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        
        # Check that high-risk items generate recommendations
        heat_rec = any("heat" in rec.lower() for rec in recommendations)
        air_rec = any("air" in rec.lower() for rec in recommendations)
        assert heat_rec or air_rec  # At least one should be present

    def test_generate_comparison_insights(self):
        from app.api.analytics_endpoints import generate_comparison_insights
        
        location_data = {
            "Location_1": {
                "statistics": {
                    "temperature": {"mean": 25.0},
                    "precipitation": {"mean": 100.0}
                }
            },
            "Location_2": {
                "statistics": {
                    "temperature": {"mean": 15.0},
                    "precipitation": {"mean": 200.0}
                }
            }
        }
        
        insights = generate_comparison_insights(location_data, ["temperature", "precipitation"])
        
        assert isinstance(insights, list)
        assert len(insights) > 0
        
        # Should identify extremes
        temp_insights = [i for i in insights if "temperature" in i]
        precip_insights = [i for i in insights if "precipitation" in i]
        assert len(temp_insights) >= 2  # Highest and lowest
        assert len(precip_insights) >= 2  # Wettest and driest

    def test_service_unavailable_error(self, client):
        with patch('app.api.analytics_endpoints.get_nasa_aggregator', side_effect=HTTPException(status_code=503)):
            response = client.get(
                "/api/analytics/climate-summary",
                params={
                    "lat": 40.7128,
                    "lon": -74.0060
                }
            )
            
            assert response.status_code == 503

    def test_coordinate_validation(self, client):
        # Test coordinate validation in analytics endpoints
        
        # Invalid latitude
        response = client.get(
            "/api/analytics/climate-summary",
            params={
                "lat": 95.0,  # Too high
                "lon": -74.0060
            }
        )
        assert response.status_code == 422

        # Invalid longitude
        response = client.get(
            "/api/analytics/risk-assessment",
            params={
                "lat": 40.7128,
                "lon": -185.0,  # Too low
                "start_date": "2023-01-01",
                "end_date": "2023-01-03"
            }
        )
        assert response.status_code == 422