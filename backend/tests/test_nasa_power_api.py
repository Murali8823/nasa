import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import date, datetime
from app.services.nasa_power_api import NASAPowerAPIService
from app.models.core import WeatherDataPoint, TimeSeriesData


class TestNASAPowerAPIService:
    @pytest.fixture
    def mock_auth_service(self):
        auth_service = AsyncMock()
        auth_service.__aenter__.return_value = auth_service
        auth_service.__aexit__.return_value = None
        return auth_service

    @pytest.fixture
    def power_api_service(self, mock_auth_service):
        return NASAPowerAPIService(mock_auth_service)

    @pytest.fixture
    def mock_power_response(self):
        return {
            "header": {
                "latitude": 40.7128,
                "longitude": -74.0060,
                "elevation": 10.0,
                "start": "20230101",
                "end": "20230103"
            },
            "properties": {
                "parameter": {
                    "T2M": {
                        "20230101": 15.5,
                        "20230102": 16.2,
                        "20230103": 14.8
                    },
                    "PRECTOTCORR": {
                        "20230101": 0.0,
                        "20230102": 5.2,
                        "20230103": 2.1
                    },
                    "WS2M": {
                        "20230101": 3.5,
                        "20230102": 4.1,
                        "20230103": 2.8
                    }
                }
            }
        }

    @pytest.mark.asyncio
    async def test_get_weather_data_success(self, power_api_service, mock_power_response):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_power_response
        mock_response.raise_for_status.return_value = None

        with patch.object(power_api_service, 'get', return_value=mock_response):
            async with power_api_service:
                result = await power_api_service.get_weather_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 3),
                    parameters=["temperature", "precipitation", "wind_speed"]
                )

                assert "temperature" in result
                assert "precipitation" in result
                assert "wind_speed" in result
                
                # Check temperature data
                temp_data = result["temperature"]
                assert isinstance(temp_data, TimeSeriesData)
                assert len(temp_data.data) == 3
                assert temp_data.unit == "°C"
                assert temp_data.parameter == "temperature"
                
                # Check first temperature data point
                first_point = temp_data.data[0]
                assert isinstance(first_point, WeatherDataPoint)
                assert first_point.temperature == 15.5
                assert first_point.timestamp.date() == date(2023, 1, 1)

    @pytest.mark.asyncio
    async def test_get_weather_data_invalid_parameters(self, power_api_service):
        async with power_api_service:
            with pytest.raises(ValueError, match="No valid parameters specified"):
                await power_api_service.get_weather_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 3),
                    parameters=["invalid_param"]
                )

    @pytest.mark.asyncio
    async def test_get_weather_data_api_error(self, power_api_service):
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_response.raise_for_status.side_effect = Exception("API Error")

        with patch.object(power_api_service, 'get', return_value=mock_response):
            async with power_api_service:
                with pytest.raises(Exception, match="Failed to retrieve weather data"):
                    await power_api_service.get_weather_data(
                        latitude=40.7128,
                        longitude=-74.0060,
                        start_date=date(2023, 1, 1),
                        end_date=date(2023, 1, 3),
                        parameters=["temperature"]
                    )

    def test_parse_power_response_success(self, power_api_service, mock_power_response):
        param_mapping = {
            "T2M": "temperature",
            "PRECTOTCORR": "precipitation",
            "WS2M": "wind_speed"
        }
        
        result = power_api_service._parse_power_response(mock_power_response, param_mapping)
        
        assert "temperature" in result
        assert "precipitation" in result
        assert "wind_speed" in result
        
        # Check temperature data parsing
        temp_data = result["temperature"]
        assert len(temp_data.data) == 3
        assert temp_data.data[0].temperature == 15.5
        assert temp_data.data[1].temperature == 16.2
        assert temp_data.data[2].temperature == 14.8

    def test_parse_power_response_missing_data(self, power_api_service):
        # Response with missing parameter data
        response_data = {
            "properties": {
                "parameter": {
                    "T2M": {
                        "20230101": 15.5,
                        "20230102": -999,  # Missing data value
                        "20230103": 14.8
                    }
                }
            }
        }
        
        param_mapping = {"T2M": "temperature"}
        result = power_api_service._parse_power_response(response_data, param_mapping)
        
        # Should only have 2 data points (excluding -999 value)
        assert len(result["temperature"].data) == 2

    def test_parse_power_response_no_parameters(self, power_api_service):
        response_data = {"properties": {}}
        param_mapping = {"T2M": "temperature"}
        
        with pytest.raises(ValueError, match="No parameter data found"):
            power_api_service._parse_power_response(response_data, param_mapping)

    def test_get_parameter_unit(self, power_api_service):
        assert power_api_service._get_parameter_unit("temperature") == "°C"
        assert power_api_service._get_parameter_unit("precipitation") == "mm/day"
        assert power_api_service._get_parameter_unit("wind_speed") == "m/s"
        assert power_api_service._get_parameter_unit("humidity") == "%"
        assert power_api_service._get_parameter_unit("unknown") == ""

    @pytest.mark.asyncio
    async def test_get_available_parameters(self, power_api_service):
        async with power_api_service:
            parameters = await power_api_service.get_available_parameters()
            
            assert "temperature" in parameters
            assert "precipitation" in parameters
            assert "wind_speed" in parameters
            assert "humidity" in parameters
            assert "pressure" in parameters

    @pytest.mark.asyncio
    async def test_validate_location_success(self, power_api_service):
        mock_response = MagicMock()
        mock_response.status_code = 200
        
        with patch.object(power_api_service, 'get', return_value=mock_response):
            async with power_api_service:
                result = await power_api_service.validate_location(40.7128, -74.0060)
                assert result is True

    @pytest.mark.asyncio
    async def test_validate_location_failure(self, power_api_service):
        mock_response = MagicMock()
        mock_response.status_code = 400
        
        with patch.object(power_api_service, 'get', return_value=mock_response):
            async with power_api_service:
                result = await power_api_service.validate_location(40.7128, -74.0060)
                assert result is False

    @pytest.mark.asyncio
    async def test_validate_location_exception(self, power_api_service):
        with patch.object(power_api_service, 'get', side_effect=Exception("Network error")):
            async with power_api_service:
                result = await power_api_service.validate_location(40.7128, -74.0060)
                assert result is False

    @pytest.mark.asyncio
    async def test_get_data_availability_success(self, power_api_service):
        mock_response_data = {
            "header": {
                "latitude": 40.7128,
                "longitude": -74.0060,
                "elevation": 10.0,
                "start": "19810101",
                "end": "20231231"
            }
        }
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status.return_value = None
        
        with patch.object(power_api_service, 'get', return_value=mock_response):
            async with power_api_service:
                result = await power_api_service.get_data_availability(40.7128, -74.0060)
                
                assert "location" in result
                assert "data_range" in result
                assert "available_parameters" in result
                assert result["location"]["latitude"] == 40.7128
                assert result["location"]["longitude"] == -74.0060
                assert result["source"] == "NASA POWER API"

    @pytest.mark.asyncio
    async def test_get_climatology_data_success(self, power_api_service):
        mock_response_data = {
            "properties": {
                "parameter": {
                    "T2M": {
                        "JAN": 5.2,
                        "FEB": 7.1,
                        "MAR": 12.3
                    }
                }
            }
        }
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status.return_value = None
        
        with patch.object(power_api_service, 'get', return_value=mock_response):
            async with power_api_service:
                result = await power_api_service.get_climatology_data(
                    40.7128, -74.0060, ["temperature"]
                )
                
                assert result == mock_response_data

    @pytest.mark.asyncio
    async def test_get_climatology_data_invalid_parameters(self, power_api_service):
        async with power_api_service:
            with pytest.raises(ValueError, match="No valid parameters for climatology request"):
                await power_api_service.get_climatology_data(
                    40.7128, -74.0060, ["invalid_param"]
                )

    def test_parameter_mapping(self, power_api_service):
        # Test that all expected parameters are mapped
        expected_params = [
            "temperature", "temperature_max", "temperature_min",
            "precipitation", "wind_speed", "humidity", "pressure",
            "solar_radiation", "cloud_cover"
        ]
        
        for param in expected_params:
            assert param in power_api_service.available_parameters
            assert power_api_service.available_parameters[param] is not None

    def test_nasa_parameter_codes(self, power_api_service):
        # Test that NASA parameter codes are correct
        assert power_api_service.available_parameters["temperature"] == "T2M"
        assert power_api_service.available_parameters["precipitation"] == "PRECTOTCORR"
        assert power_api_service.available_parameters["wind_speed"] == "WS2M"
        assert power_api_service.available_parameters["humidity"] == "RH2M"