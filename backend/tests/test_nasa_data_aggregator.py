import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import date, datetime
from app.services.nasa_data_aggregator import NASADataAggregator
from app.models.core import WeatherData, TimeSeriesData, WeatherDataPoint, ProbabilityMetrics


class TestNASADataAggregator:
    @pytest.fixture
    def mock_auth_service(self):
        auth_service = AsyncMock()
        auth_service.__aenter__.return_value = auth_service
        auth_service.__aexit__.return_value = None
        return auth_service

    @pytest.fixture
    def aggregator(self, mock_auth_service):
        return NASADataAggregator(mock_auth_service)

    @pytest.fixture
    def mock_power_data(self):
        return {
            "temperature": TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=15.5),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=16.2),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=14.8)
                ],
                unit="°C",
                parameter="temperature"
            ),
            "wind_speed": TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), wind_speed=5.2),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), wind_speed=6.1),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), wind_speed=4.8)
                ],
                unit="m/s",
                parameter="wind_speed"
            )
        }

    @pytest.fixture
    def mock_ges_disc_precipitation(self):
        return {
            "precipitation_hires": TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), precipitation=2.1),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), precipitation=8.5),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), precipitation=0.0)
                ],
                unit="mm/day",
                parameter="precipitation"
            )
        }

    @pytest.fixture
    def mock_ges_disc_air_quality(self):
        return {
            "air_quality": TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), air_quality_index=45),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), air_quality_index=65),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), air_quality_index=38)
                ],
                unit="AQI",
                parameter="air_quality"
            )
        }

    @pytest.mark.asyncio
    async def test_get_comprehensive_weather_data_success(
        self, 
        aggregator, 
        mock_power_data, 
        mock_ges_disc_precipitation, 
        mock_ges_disc_air_quality
    ):
        # Mock the individual service calls
        with patch.object(aggregator, '_get_power_data', return_value=mock_power_data), \
             patch.object(aggregator, '_get_ges_disc_precipitation', return_value=mock_ges_disc_precipitation), \
             patch.object(aggregator, '_get_ges_disc_air_quality', return_value=mock_ges_disc_air_quality):
            
            async with aggregator:
                result = await aggregator.get_comprehensive_weather_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 3),
                    parameters=["temperature", "precipitation", "wind_speed", "air_quality"]
                )

                assert isinstance(result, WeatherData)
                
                # Check temperature data (from POWER API)
                assert len(result.temperature.data) == 3
                assert result.temperature.data[0].temperature == 15.5
                
                # Check precipitation data (should use high-res GES DISC data)
                assert len(result.precipitation.data) == 3
                assert result.precipitation.data[1].precipitation == 8.5
                
                # Check wind speed data (from POWER API)
                assert len(result.wind_speed.data) == 3
                assert result.wind_speed.data[0].wind_speed == 5.2
                
                # Check air quality data (from GES DISC)
                assert len(result.air_quality.data) == 3
                assert result.air_quality.data[0].air_quality_index == 45
                
                # Check probabilities are calculated
                assert isinstance(result.probabilities, ProbabilityMetrics)

    @pytest.mark.asyncio
    async def test_get_power_data_success(self, aggregator, mock_power_data):
        with patch.object(aggregator.power_service, 'get_weather_data', return_value=mock_power_data):
            async with aggregator:
                result = await aggregator._get_power_data(
                    40.7128, -74.0060, date(2023, 1, 1), date(2023, 1, 3), ["temperature", "wind_speed"]
                )
                
                assert result == mock_power_data

    @pytest.mark.asyncio
    async def test_get_power_data_failure(self, aggregator):
        with patch.object(aggregator.power_service, 'get_weather_data', side_effect=Exception("API Error")):
            async with aggregator:
                result = await aggregator._get_power_data(
                    40.7128, -74.0060, date(2023, 1, 1), date(2023, 1, 3), ["temperature"]
                )
                
                assert result == {}

    @pytest.mark.asyncio
    async def test_get_ges_disc_precipitation_success(self, aggregator):
        mock_precip_data = TimeSeriesData(
            data=[WeatherDataPoint(timestamp=datetime(2023, 1, 1), precipitation=5.2)],
            unit="mm/day",
            parameter="precipitation"
        )
        
        with patch.object(aggregator.ges_disc_service, 'get_precipitation_data', return_value=mock_precip_data):
            async with aggregator:
                result = await aggregator._get_ges_disc_precipitation(
                    40.7128, -74.0060, date(2023, 1, 1), date(2023, 1, 1)
                )
                
                assert "precipitation_hires" in result
                assert result["precipitation_hires"] == mock_precip_data

    @pytest.mark.asyncio
    async def test_get_ges_disc_air_quality_success(self, aggregator, mock_ges_disc_air_quality):
        with patch.object(aggregator.ges_disc_service, 'get_aerosol_data', return_value=mock_ges_disc_air_quality):
            async with aggregator:
                result = await aggregator._get_ges_disc_air_quality(
                    40.7128, -74.0060, date(2023, 1, 1), date(2023, 1, 3)
                )
                
                assert result == mock_ges_disc_air_quality

    def test_combine_data_sources_success(self, aggregator, mock_power_data, mock_ges_disc_precipitation):
        results = [mock_power_data, mock_ges_disc_precipitation]
        requested_parameters = ["temperature", "precipitation", "wind_speed"]
        
        combined = aggregator._combine_data_sources(results, requested_parameters)
        
        assert "temperature" in combined
        assert "precipitation" in combined  # Should use high-res data
        assert "wind_speed" in combined
        
        # Check that high-res precipitation data is used
        assert combined["precipitation"].data[1].precipitation == 8.5

    def test_combine_data_sources_with_exceptions(self, aggregator, mock_power_data):
        results = [mock_power_data, Exception("API Error"), {"invalid": "data"}]
        requested_parameters = ["temperature", "wind_speed"]
        
        combined = aggregator._combine_data_sources(results, requested_parameters)
        
        # Should still get valid data despite exceptions
        assert "temperature" in combined
        assert "wind_speed" in combined

    def test_merge_time_series_success(self, aggregator):
        ts1 = TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=15.0),
                WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=17.0)
            ],
            unit="°C",
            parameter="temperature"
        )
        
        ts2 = TimeSeriesData(
            data=[
                WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=16.0),
                WeatherDataPoint(timestamp=datetime(2023, 1, 4), temperature=18.0)
            ],
            unit="°C",
            parameter="temperature"
        )
        
        merged = aggregator._merge_time_series(ts1, ts2)
        
        # Should have all 4 data points
        assert len(merged.data) == 4
        
        # Check dates are properly merged
        dates = [point.timestamp.date() for point in merged.data]
        expected_dates = [date(2023, 1, 1), date(2023, 1, 2), date(2023, 1, 3), date(2023, 1, 4)]
        assert sorted(dates) == sorted(expected_dates)

    def test_calculate_probabilities_success(self, aggregator):
        data = {
            "temperature": TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), temperature=35.0),  # >32.2°C (90°F)
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), temperature=25.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), temperature=30.0)
                ],
                unit="°C",
                parameter="temperature"
            ),
            "precipitation": TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), precipitation=60.0),  # >50mm
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), precipitation=10.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), precipitation=0.0)
                ],
                unit="mm/day",
                parameter="precipitation"
            ),
            "air_quality": TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), air_quality_index=120),  # >100
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), air_quality_index=80),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 3), air_quality_index=50)
                ],
                unit="AQI",
                parameter="air_quality"
            )
        }
        
        probabilities = aggregator._calculate_probabilities(data)
        
        assert isinstance(probabilities, ProbabilityMetrics)
        assert probabilities.high_temperature_prob == 1/3  # 1 out of 3 days >90°F
        assert probabilities.heavy_rain_prob == 1/3  # 1 out of 3 days >50mm
        assert probabilities.poor_air_quality_prob == 1/3  # 1 out of 3 days >100 AQI
        assert probabilities.high_wind_prob == 0.0  # No wind data

    def test_calculate_probabilities_empty_data(self, aggregator):
        data = {}
        
        probabilities = aggregator._calculate_probabilities(data)
        
        assert isinstance(probabilities, ProbabilityMetrics)
        assert probabilities.high_temperature_prob == 0.0
        assert probabilities.heavy_rain_prob == 0.0
        assert probabilities.poor_air_quality_prob == 0.0
        assert probabilities.high_wind_prob == 0.0

    def test_create_empty_time_series(self, aggregator):
        empty_ts = aggregator._create_empty_time_series("temperature", "°C")
        
        assert isinstance(empty_ts, TimeSeriesData)
        assert len(empty_ts.data) == 0
        assert empty_ts.unit == "°C"
        assert empty_ts.parameter == "temperature"

    @pytest.mark.asyncio
    async def test_get_data_source_status_success(self, aggregator):
        with patch.object(aggregator.power_service, 'health_check', return_value=True), \
             patch.object(aggregator.power_service, 'get_available_parameters', return_value=["temperature", "precipitation"]), \
             patch.object(aggregator.ges_disc_service, 'get_available_datasets', return_value=[{"id": "gpm", "name": "GPM"}]):
            
            async with aggregator:
                status = await aggregator.get_data_source_status()
                
                assert "nasa_power" in status
                assert "nasa_ges_disc" in status
                
                assert status["nasa_power"]["healthy"] is True
                assert "temperature" in status["nasa_power"]["available_parameters"]
                
                assert status["nasa_ges_disc"]["healthy"] is True
                assert len(status["nasa_ges_disc"]["available_datasets"]) == 1

    @pytest.mark.asyncio
    async def test_get_data_source_status_with_errors(self, aggregator):
        with patch.object(aggregator.power_service, 'health_check', side_effect=Exception("Power API Error")), \
             patch.object(aggregator.ges_disc_service, 'get_available_datasets', side_effect=Exception("GES DISC Error")):
            
            async with aggregator:
                status = await aggregator.get_data_source_status()
                
                assert status["nasa_power"]["healthy"] is False
                assert "Power API Error" in status["nasa_power"]["error"]
                
                assert status["nasa_ges_disc"]["healthy"] is False
                assert "GES DISC Error" in status["nasa_ges_disc"]["error"]

    @pytest.mark.asyncio
    async def test_validate_location_coverage_success(self, aggregator):
        with patch.object(aggregator.power_service, 'validate_location', return_value=True), \
             patch.object(aggregator.ges_disc_service, 'validate_dataset_availability', return_value=True):
            
            async with aggregator:
                coverage = await aggregator.validate_location_coverage(40.7128, -74.0060)
                
                assert coverage["nasa_power"] is True
                assert coverage["nasa_ges_disc"] is True

    @pytest.mark.asyncio
    async def test_validate_location_coverage_with_failures(self, aggregator):
        with patch.object(aggregator.power_service, 'validate_location', side_effect=Exception("Error")), \
             patch.object(aggregator.ges_disc_service, 'validate_dataset_availability', return_value=False):
            
            async with aggregator:
                coverage = await aggregator.validate_location_coverage(40.7128, -74.0060)
                
                assert coverage["nasa_power"] is False
                assert coverage["nasa_ges_disc"] is False

    @pytest.mark.asyncio
    async def test_comprehensive_weather_data_partial_failures(self, aggregator, mock_power_data):
        # Test when some data sources fail but others succeed
        with patch.object(aggregator, '_get_power_data', return_value=mock_power_data), \
             patch.object(aggregator, '_get_ges_disc_precipitation', side_effect=Exception("GES DISC Error")), \
             patch.object(aggregator, '_get_ges_disc_air_quality', return_value={}):
            
            async with aggregator:
                result = await aggregator.get_comprehensive_weather_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 3),
                    parameters=["temperature", "precipitation", "wind_speed", "air_quality"]
                )

                # Should still return valid WeatherData with available data
                assert isinstance(result, WeatherData)
                assert len(result.temperature.data) == 3  # From POWER API
                assert len(result.wind_speed.data) == 3   # From POWER API
                assert len(result.precipitation.data) == 0  # Failed to get data
                assert len(result.air_quality.data) == 0   # No data returned