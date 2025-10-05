import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timedelta

from app.services.nasa_auth import NASAEarthdataAuth, AuthToken, NASAAPIBase


class TestAuthToken:
    def test_auth_token_creation(self):
        expires_at = datetime.now() + timedelta(hours=1)
        token = AuthToken(
            access_token="test_token",
            token_type="Bearer",
            expires_at=expires_at
        )
        
        assert token.access_token == "test_token"
        assert token.token_type == "Bearer"
        assert token.expires_at == expires_at
        assert not token.is_expired

    def test_auth_token_expired(self):
        expires_at = datetime.now() - timedelta(hours=1)
        token = AuthToken(
            access_token="test_token",
            token_type="Bearer",
            expires_at=expires_at
        )
        
        assert token.is_expired

    def test_auth_token_expiring_soon(self):
        # Token expires in 3 minutes (less than 5-minute buffer)
        expires_at = datetime.now() + timedelta(minutes=3)
        token = AuthToken(
            access_token="test_token",
            token_type="Bearer",
            expires_at=expires_at
        )
        
        assert token.is_expired  # Should be considered expired due to buffer

    def test_authorization_header(self):
        token = AuthToken(
            access_token="test_token",
            token_type="Bearer",
            expires_at=datetime.now() + timedelta(hours=1)
        )
        
        assert token.authorization_header == "Bearer test_token"


class TestNASAEarthdataAuth:
    @pytest.fixture
    def auth_service(self):
        with patch.dict('os.environ', {
            'NASA_EARTHDATA_USERNAME': 'test_user',
            'NASA_EARTHDATA_PASSWORD': 'test_pass'
        }):
            return NASAEarthdataAuth()

    @pytest.fixture
    def mock_response(self):
        response = MagicMock()
        response.status_code = 200
        response.json.return_value = {
            "access_token": "test_access_token",
            "token_type": "Bearer",
            "expires_in": 3600,
            "refresh_token": "test_refresh_token"
        }
        return response

    @pytest.mark.asyncio
    async def test_authenticate_success(self, auth_service, mock_response):
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.post.return_value = mock_response
            
            async with auth_service:
                token = await auth_service.authenticate()
                
                assert token.access_token == "test_access_token"
                assert token.token_type == "Bearer"
                assert token.refresh_token == "test_refresh_token"
                assert not token.is_expired

    @pytest.mark.asyncio
    async def test_authenticate_failure(self, auth_service):
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.post.return_value = mock_response
            
            async with auth_service:
                with pytest.raises(Exception, match="NASA Earthdata authentication failed"):
                    await auth_service.authenticate()

    @pytest.mark.asyncio
    async def test_authenticate_missing_credentials(self):
        with patch.dict('os.environ', {}, clear=True):
            auth_service = NASAEarthdataAuth()
            
            async with auth_service:
                with pytest.raises(ValueError, match="NASA Earthdata credentials not configured"):
                    await auth_service.authenticate()

    @pytest.mark.asyncio
    async def test_get_valid_token_cached(self, auth_service):
        # Set up a valid cached token
        expires_at = datetime.now() + timedelta(hours=1)
        auth_service._token = AuthToken(
            access_token="cached_token",
            token_type="Bearer",
            expires_at=expires_at
        )
        
        async with auth_service:
            token = await auth_service.get_valid_token()
            assert token.access_token == "cached_token"

    @pytest.mark.asyncio
    async def test_get_valid_token_expired(self, auth_service, mock_response):
        # Set up an expired token
        expires_at = datetime.now() - timedelta(hours=1)
        auth_service._token = AuthToken(
            access_token="expired_token",
            token_type="Bearer",
            expires_at=expires_at
        )
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.post.return_value = mock_response
            
            async with auth_service:
                token = await auth_service.get_valid_token()
                assert token.access_token == "test_access_token"  # New token

    @pytest.mark.asyncio
    async def test_refresh_token_success(self, auth_service):
        # Set up token with refresh token
        expires_at = datetime.now() - timedelta(minutes=1)
        auth_service._token = AuthToken(
            access_token="old_token",
            token_type="Bearer",
            expires_at=expires_at,
            refresh_token="refresh_token"
        )
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "access_token": "new_access_token",
            "token_type": "Bearer",
            "expires_in": 3600
        }
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.post.return_value = mock_response
            
            async with auth_service:
                token = await auth_service._refresh_token()
                assert token.access_token == "new_access_token"

    @pytest.mark.asyncio
    async def test_refresh_token_failure(self, auth_service):
        # Set up token with refresh token
        expires_at = datetime.now() - timedelta(minutes=1)
        auth_service._token = AuthToken(
            access_token="old_token",
            token_type="Bearer",
            expires_at=expires_at,
            refresh_token="refresh_token"
        )
        
        mock_response = MagicMock()
        mock_response.status_code = 400
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.post.return_value = mock_response
            
            async with auth_service:
                with pytest.raises(Exception, match="Token refresh failed"):
                    await auth_service._refresh_token()

    @pytest.mark.asyncio
    async def test_revoke_token_success(self, auth_service):
        # Set up token
        auth_service._token = AuthToken(
            access_token="token_to_revoke",
            token_type="Bearer",
            expires_at=datetime.now() + timedelta(hours=1)
        )
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.post.return_value = mock_response
            
            async with auth_service:
                result = await auth_service.revoke_token()
                assert result is True
                assert auth_service._token is None


class TestNASAAPIBase:
    @pytest.fixture
    def mock_auth_service(self):
        auth_service = AsyncMock()
        token = AuthToken(
            access_token="test_token",
            token_type="Bearer",
            expires_at=datetime.now() + timedelta(hours=1)
        )
        auth_service.get_valid_token.return_value = token
        auth_service.__aenter__.return_value = auth_service
        auth_service.__aexit__.return_value = None
        return auth_service

    @pytest.fixture
    def api_base(self, mock_auth_service):
        return NASAAPIBase(mock_auth_service)

    @pytest.mark.asyncio
    async def test_make_authenticated_request_success(self, api_base, mock_auth_service):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "test"}
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.request.return_value = mock_response
            
            async with api_base:
                response = await api_base.get("https://test.com/api")
                assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_make_authenticated_request_rate_limit(self, api_base, mock_auth_service):
        # First response is rate limited, second is successful
        rate_limit_response = MagicMock()
        rate_limit_response.status_code = 429
        rate_limit_response.headers = {"Retry-After": "1"}
        
        success_response = MagicMock()
        success_response.status_code = 200
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.request.side_effect = [rate_limit_response, success_response]
            
            with patch('asyncio.sleep') as mock_sleep:
                async with api_base:
                    response = await api_base.get("https://test.com/api")
                    assert response.status_code == 200
                    mock_sleep.assert_called_with(1)

    @pytest.mark.asyncio
    async def test_make_authenticated_request_auth_error(self, api_base, mock_auth_service):
        # First response is unauthorized, second is successful after re-auth
        auth_error_response = MagicMock()
        auth_error_response.status_code = 401
        
        success_response = MagicMock()
        success_response.status_code = 200
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.request.side_effect = [auth_error_response, success_response]
            
            async with api_base:
                response = await api_base.get("https://test.com/api")
                assert response.status_code == 200
                # Should have called authenticate after 401
                mock_auth_service.authenticate.assert_called_once()

    @pytest.mark.asyncio
    async def test_make_authenticated_request_server_error_retry(self, api_base, mock_auth_service):
        # Server error followed by success
        server_error_response = MagicMock()
        server_error_response.status_code = 500
        
        success_response = MagicMock()
        success_response.status_code = 200
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.request.side_effect = [server_error_response, success_response]
            
            async with api_base:
                response = await api_base.get("https://test.com/api")
                assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_validate_response_success(self, api_base):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "test"}
        mock_response.raise_for_status.return_value = None
        
        result = api_base.validate_response(mock_response)
        assert result == {"data": "test"}

    @pytest.mark.asyncio
    async def test_validate_response_http_error(self, api_base):
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404", request=MagicMock(), response=mock_response
        )
        
        with pytest.raises(Exception, match="API request failed"):
            api_base.validate_response(mock_response)

    @pytest.mark.asyncio
    async def test_validate_response_invalid_json(self, api_base):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None
        mock_response.json.side_effect = ValueError("Invalid JSON")
        
        with pytest.raises(Exception, match="Invalid JSON response"):
            api_base.validate_response(mock_response)

    @pytest.mark.asyncio
    async def test_health_check_success(self, api_base, mock_auth_service):
        async with api_base:
            result = await api_base.health_check()
            assert result is True
            mock_auth_service.get_valid_token.assert_called_once()

    @pytest.mark.asyncio
    async def test_health_check_failure(self, api_base, mock_auth_service):
        mock_auth_service.get_valid_token.side_effect = Exception("Auth failed")
        
        async with api_base:
            result = await api_base.health_check()
            assert result is False