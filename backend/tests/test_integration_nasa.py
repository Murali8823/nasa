import pytest
import asyncio
from datetime import date, datetime, timedelta
from unittest.mock import patch, MagicMock

from app.services.nasa_auth import NASAEarthdataAuth
from app.services.nasa_power_api import NASAPowerAPIService
from app.config import Settings


class TestNASAIntegration:
    """Integration tests for NASA API services"""
    
    @pytest.fixture
    def mock_settings(self):
        """Mock settings with NASA credentials"""
        with patch('app.config.settings') as mock_settings:
            mock_settings.nasa_earthdata_username = "test_user"
            mock_settings.nasa_earthdata_password = "test_pass"
            mock_settings.nasa_credentials_configured = True
            yield mock_settings

    @pytest.fixture
    def auth_service(self, mock_settings):
        """Create auth service with mocked credentials"""
        with patch.dict('os.environ', {
            'NASA_EARTHDATA_USERNAME': 'test_user',
            'NASA_EARTHDATA_PASSWORD': 'test_pass'
        }):
            return NASAEarthdataAuth()

    @pytest.fixture
    def power_service(self, auth_service):
        """Create NASA POWER API service"""
        return NASAPowerAPIService(auth_service)

    @pytest.mark.asyncio
    async def test_full_weather_data_flow(self, power_service):
        """Test complete flow from authentication to data retrieval"""
        
        # Mock authentication response
        auth_response = MagicMock()
        auth_response.status_code = 200
        auth_response.json.return_value = {
            "access_token": "test_token",
            "token_type": "Bearer",
            "expires_in": 3600
        }
        
        # Mock weather data response
        weather_response = MagicMock()
        weather_response.status_code = 200
        weather_response.json.return_value = {
            "header": {
                "latitude": 40.7128,
                "longitude": -74.0060,
                "elevation": 10.0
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
                    }
                }
            }
        }
        weather_response.raise_for_status.return_value = None
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            
            # Mock both auth and data requests
            mock_client.post.return_value = auth_response
            mock_client.request.return_value = weather_response
            
            async with power_service:
                # Test the complete flow
                result = await power_service.get_weather_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 3),
                    parameters=["temperature", "precipitation"]
                )
                
                # Verify results
                assert "temperature" in result
                assert "precipitation" in result
                
                temp_data = result["temperature"]
                assert len(temp_data.data) == 3
                assert temp_data.data[0].temperature == 15.5
                
                precip_data = result["precipitation"]
                assert len(precip_data.data) == 3
                assert precip_data.data[1].precipitation == 5.2

    @pytest.mark.asyncio
    async def test_authentication_retry_on_failure(self, power_service):
        """Test authentication retry mechanism"""
        
        # First auth attempt fails, second succeeds
        failed_response = MagicMock()
        failed_response.status_code = 401
        failed_response.text = "Unauthorized"
        
        success_response = MagicMock()
        success_response.status_code = 200
        success_response.json.return_value = {
            "access_token": "test_token",
            "token_type": "Bearer",
            "expires_in": 3600
        }
        
        data_response = MagicMock()
        data_response.status_code = 200
        data_response.json.return_value = {
            "properties": {"parameter": {"T2M": {"20230101": 15.5}}}
        }
        data_response.raise_for_status.return_value = None
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            
            # Mock auth responses (fail then succeed)
            mock_client.post.side_effect = [failed_response, success_response]
            mock_client.request.return_value = data_response
            
            async with power_service:
                # Should succeed after retry
                result = await power_service.get_weather_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 1),
                    parameters=["temperature"]
                )
                
                assert "temperature" in result

    @pytest.mark.asyncio
    async def test_rate_limiting_handling(self, power_service):
        """Test handling of API rate limiting"""
        
        # Mock authentication
        auth_response = MagicMock()
        auth_response.status_code = 200
        auth_response.json.return_value = {
            "access_token": "test_token",
            "token_type": "Bearer",
            "expires_in": 3600
        }
        
        # First request is rate limited, second succeeds
        rate_limited_response = MagicMock()
        rate_limited_response.status_code = 429
        rate_limited_response.headers = {"Retry-After": "1"}
        
        success_response = MagicMock()
        success_response.status_code = 200
        success_response.json.return_value = {
            "properties": {"parameter": {"T2M": {"20230101": 15.5}}}
        }
        success_response.raise_for_status.return_value = None
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            
            mock_client.post.return_value = auth_response
            mock_client.request.side_effect = [rate_limited_response, success_response]
            
            with patch('asyncio.sleep') as mock_sleep:
                async with power_service:
                    result = await power_service.get_weather_data(
                        latitude=40.7128,
                        longitude=-74.0060,
                        start_date=date(2023, 1, 1),
                        end_date=date(2023, 1, 1),
                        parameters=["temperature"]
                    )
                    
                    # Should have waited for rate limit
                    mock_sleep.assert_called_with(1)
                    assert "temperature" in result

    @pytest.mark.asyncio
    async def test_token_refresh_flow(self, auth_service):
        """Test token refresh mechanism"""
        
        # Initial auth response with refresh token
        initial_auth_response = MagicMock()
        initial_auth_response.status_code = 200
        initial_auth_response.json.return_value = {
            "access_token": "initial_token",
            "token_type": "Bearer",
            "expires_in": 1,  # Expires quickly
            "refresh_token": "refresh_token"
        }
        
        # Refresh response
        refresh_response = MagicMock()
        refresh_response.status_code = 200
        refresh_response.json.return_value = {
            "access_token": "refreshed_token",
            "token_type": "Bearer",
            "expires_in": 3600
        }
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            
            # First call returns initial token, second call refreshes
            mock_client.post.side_effect = [initial_auth_response, refresh_response]
            
            async with auth_service:
                # Get initial token
                token1 = await auth_service.authenticate()
                assert token1.access_token == "initial_token"
                
                # Wait for token to expire
                await asyncio.sleep(2)
                
                # Get token again - should refresh
                token2 = await auth_service.get_valid_token()
                assert token2.access_token == "refreshed_token"

    @pytest.mark.asyncio
    async def test_concurrent_requests(self, power_service):
        """Test handling of concurrent API requests"""
        
        # Mock responses
        auth_response = MagicMock()
        auth_response.status_code = 200
        auth_response.json.return_value = {
            "access_token": "test_token",
            "token_type": "Bearer",
            "expires_in": 3600
        }
        
        data_response = MagicMock()
        data_response.status_code = 200
        data_response.json.return_value = {
            "properties": {"parameter": {"T2M": {"20230101": 15.5}}}
        }
        data_response.raise_for_status.return_value = None
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            
            mock_client.post.return_value = auth_response
            mock_client.request.return_value = data_response
            
            async with power_service:
                # Make multiple concurrent requests
                tasks = []
                for i in range(3):
                    task = power_service.get_weather_data(
                        latitude=40.0 + i,
                        longitude=-74.0,
                        start_date=date(2023, 1, 1),
                        end_date=date(2023, 1, 1),
                        parameters=["temperature"]
                    )
                    tasks.append(task)
                
                # Wait for all requests to complete
                results = await asyncio.gather(*tasks)
                
                # All should succeed
                assert len(results) == 3
                for result in results:
                    assert "temperature" in result

    @pytest.mark.asyncio
    async def test_error_recovery(self, power_service):
        """Test error recovery and retry mechanisms"""
        
        # Mock authentication
        auth_response = MagicMock()
        auth_response.status_code = 200
        auth_response.json.return_value = {
            "access_token": "test_token",
            "token_type": "Bearer",
            "expires_in": 3600
        }
        
        # Server error followed by success
        error_response = MagicMock()
        error_response.status_code = 500
        
        success_response = MagicMock()
        success_response.status_code = 200
        success_response.json.return_value = {
            "properties": {"parameter": {"T2M": {"20230101": 15.5}}}
        }
        success_response.raise_for_status.return_value = None
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            
            mock_client.post.return_value = auth_response
            mock_client.request.side_effect = [error_response, success_response]
            
            async with power_service:
                # Should recover from server error
                result = await power_service.get_weather_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 1),
                    parameters=["temperature"]
                )
                
                assert "temperature" in result

    @pytest.mark.asyncio
    async def test_data_validation_and_cleaning(self, power_service):
        """Test data validation and cleaning of NASA responses"""
        
        # Mock authentication
        auth_response = MagicMock()
        auth_response.status_code = 200
        auth_response.json.return_value = {
            "access_token": "test_token",
            "token_type": "Bearer",
            "expires_in": 3600
        }
        
        # Response with mixed valid and invalid data
        data_response = MagicMock()
        data_response.status_code = 200
        data_response.json.return_value = {
            "properties": {
                "parameter": {
                    "T2M": {
                        "20230101": 15.5,    # Valid
                        "20230102": -999,    # Invalid (missing data)
                        "20230103": 16.2,    # Valid
                        "20230104": None,    # Invalid (null)
                        "20230105": 14.8     # Valid
                    }
                }
            }
        }
        data_response.raise_for_status.return_value = None
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client
            
            mock_client.post.return_value = auth_response
            mock_client.request.return_value = data_response
            
            async with power_service:
                result = await power_service.get_weather_data(
                    latitude=40.7128,
                    longitude=-74.0060,
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 5),
                    parameters=["temperature"]
                )
                
                # Should only have 3 valid data points
                temp_data = result["temperature"]
                assert len(temp_data.data) == 3
                
                # Check that invalid values were filtered out
                temperatures = [point.temperature for point in temp_data.data]
                assert 15.5 in temperatures
                assert 16.2 in temperatures
                assert 14.8 in temperatures
                assert -999 not in temperatures
                assert None not in temperatures