import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import date, datetime
from app.services.nasa_ges_disc import NASAGESDiscService
from app.models.core import WeatherDataPoint, TimeSeriesData


class TestNASAGESDiscService:
    @pytest.fixture
    def mock_auth_service(self):
        auth_service = AsyncMock()
        auth_service.__aenter__.return_value = auth_service
        auth_service.__aexit__.return_value = None
        return auth_service

    @pytest.fixture
    def ges_disc_service(self, mock_auth_service):
        return NASAGESDiscService(mock_auth_service)

    @pytest.fixture
    def mock_precipitation_response(self):
        return {
            "data": [
                {
                    "time": "2023-01-01T00:00:00",
                    "precipitationCal": 5.2
                },
                {
                    "time": "2023-01-02T00:00:00",
                    "precipitationCal": 0.0
                },
                {
                    "time": "2023-01-03T00:00:00",
                    "precipitationCal": 12.8
                }
            ]
        }

    @pytest.fixture
    def mock_aerosol_response(self):
        return {
            "data": [
                {
                    "time": "2023-01-01T00:00:00",
                    "Aerosol_Optical_Depth_Land_Ocean_Mean": 0.15,
                    "Cloud_Fraction_Mean": 0.65
                },
                {
                    "time": "2023-01-02T00:00:00",
                    "Aerosol_Optical_Depth_Land_Ocean_Mean": 0.25,
                    "Cloud_Fraction_Mean": 0.45
                }
            ]
        }

    @pytest.mark.asyncio
    async def test_get_precipitation_data_success(self, ges_disc_service, mock_precipitation_response):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_precipitation_response
        mock_response.raise_for_status.return_value = None

        with patch.object(ges_disc_service, 'get', return_value=mock_response):
            async with ges_disc_service:
                result = await ges_disc_service.get_precipitation_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 3)
                )

                assert isinstance(result, TimeSeriesData)
                assert len(result.data) == 3
                assert result.unit == "mm/day"
                assert result.parameter == "precipitation"
                
                # Check first data point
                first_point = result.data[0]
                assert isinstance(first_point, WeatherDataPoint)
                assert first_point.precipitation == 5.2

    @pytest.mark.asyncio
    async def test_get_aerosol_data_success(self, ges_disc_service, mock_aerosol_response):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_aerosol_response
        mock_response.raise_for_status.return_value = None

        with patch.object(ges_disc_service, 'get', return_value=mock_response):
            async with ges_disc_service:
                result = await ges_disc_service.get_aerosol_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 2)
                )

                assert "air_quality" in result
                air_quality_data = result["air_quality"]
                assert isinstance(air_quality_data, TimeSeriesData)
                assert len(air_quality_data.data) == 2
                assert air_quality_data.unit == "AQI (estimated)"

    def test_parse_precipitation_response_success(self, ges_disc_service, mock_precipitation_response):
        result = ges_disc_service._parse_precipitation_response(mock_precipitation_response)
        
        assert isinstance(result, TimeSeriesData)
        assert len(result.data) == 3
        assert result.data[0].precipitation == 5.2
        assert result.data[1].precipitation == 0.0
        assert result.data[2].precipitation == 12.8

    def test_parse_precipitation_response_with_invalid_data(self, ges_disc_service):
        response_data = {
            "data": [
                {
                    "time": "2023-01-01T00:00:00",
                    "precipitationCal": 5.2
                },
                {
                    "time": "2023-01-02T00:00:00",
                    "precipitationCal": -999  # Invalid value
                },
                {
                    "time": "invalid-date",  # Invalid timestamp
                    "precipitationCal": 12.8
                }
            ]
        }
        
        result = ges_disc_service._parse_precipitation_response(response_data)
        
        # Should only have 1 valid data point
        assert len(result.data) == 1
        assert result.data[0].precipitation == 5.2

    def test_parse_aerosol_response_success(self, ges_disc_service, mock_aerosol_response):
        result = ges_disc_service._parse_aerosol_response(mock_aerosol_response)
        
        assert "air_quality" in result
        air_quality_data = result["air_quality"]
        assert len(air_quality_data.data) == 2
        
        # Check AQI estimation (AOD * 200)
        assert air_quality_data.data[0].air_quality_index == 30  # 0.15 * 200
        assert air_quality_data.data[1].air_quality_index == 50  # 0.25 * 200

    @pytest.mark.asyncio
    async def test_get_atmospheric_profile_success(self, ges_disc_service):
        mock_response_data = {
            "data": [
                {
                    "time": "2023-01-01T00:00:00",
                    "Temperature_A": [288.15, 285.0, 280.0],  # Kelvin values
                    "RelHumid_A": [65.0, 70.0, 75.0]
                }
            ]
        }
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status.return_value = None

        with patch.object(ges_disc_service, 'get', return_value=mock_response):
            async with ges_disc_service:
                result = await ges_disc_service.get_atmospheric_profile(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 1)
                )

                assert "temperature" in result
                temp_data = result["temperature"]
                assert len(temp_data.data) == 1
                # Should convert from Kelvin to Celsius: 288.15 - 273.15 = 15.0
                assert temp_data.data[0].temperature == 15.0

    @pytest.mark.asyncio
    async def test_get_available_datasets(self, ges_disc_service):
        async with ges_disc_service:
            datasets = await ges_disc_service.get_available_datasets()
            
            assert len(datasets) == 3
            dataset_ids = [d["id"] for d in datasets]
            assert "gpm_precipitation" in dataset_ids
            assert "modis_aerosol" in dataset_ids
            assert "airs_temperature" in dataset_ids

    @pytest.mark.asyncio
    async def test_validate_dataset_availability_success(self, ges_disc_service):
        mock_response = MagicMock()
        mock_response.status_code = 200
        
        with patch.object(ges_disc_service, 'get', return_value=mock_response):
            async with ges_disc_service:
                result = await ges_disc_service.validate_dataset_availability(
                    "gpm_precipitation",
                    40.7128,
                    -74.0060,
                    (date(2023, 1, 1), date(2023, 1, 1))
                )
                
                assert result is True

    @pytest.mark.asyncio
    async def test_validate_dataset_availability_failure(self, ges_disc_service):
        mock_response = MagicMock()
        mock_response.status_code = 404
        
        with patch.object(ges_disc_service, 'get', return_value=mock_response):
            async with ges_disc_service:
                result = await ges_disc_service.validate_dataset_availability(
                    "gpm_precipitation",
                    40.7128,
                    -74.0060,
                    (date(2023, 1, 1), date(2023, 1, 1))
                )
                
                assert result is False

    @pytest.mark.asyncio
    async def test_validate_dataset_availability_invalid_dataset(self, ges_disc_service):
        async with ges_disc_service:
            result = await ges_disc_service.validate_dataset_availability(
                "invalid_dataset",
                40.7128,
                -74.0060,
                (date(2023, 1, 1), date(2023, 1, 1))
            )
            
            assert result is False

    @pytest.mark.asyncio
    async def test_get_precipitation_data_api_error(self, ges_disc_service):
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_response.raise_for_status.side_effect = Exception("API Error")

        with patch.object(ges_disc_service, 'get', return_value=mock_response):
            async with ges_disc_service:
                with pytest.raises(Exception, match="Failed to retrieve precipitation data"):
                    await ges_disc_service.get_precipitation_data(
                        latitude=40.7128,
                        longitude=-74.0060,
                        start_date=date(2023, 1, 1),
                        end_date=date(2023, 1, 3)
                    )

    def test_dataset_configuration(self, ges_disc_service):
        # Test that all expected datasets are configured
        expected_datasets = ["gpm_precipitation", "modis_aerosol", "airs_temperature"]
        
        for dataset_id in expected_datasets:
            assert dataset_id in ges_disc_service.available_datasets
            dataset = ges_disc_service.available_datasets[dataset_id]
            assert "name" in dataset
            assert "description" in dataset
            assert "parameters" in dataset
            assert "temporal_resolution" in dataset
            assert "spatial_resolution" in dataset

    def test_parse_precipitation_response_empty_data(self, ges_disc_service):
        response_data = {"data": []}
        
        result = ges_disc_service._parse_precipitation_response(response_data)
        
        assert isinstance(result, TimeSeriesData)
        assert len(result.data) == 0
        assert result.unit == "mm/day"
        assert result.parameter == "precipitation"

    def test_parse_aerosol_response_empty_data(self, ges_disc_service):
        response_data = {"data": []}
        
        result = ges_disc_service._parse_aerosol_response(response_data)
        
        assert isinstance(result, dict)
        assert len(result) == 0