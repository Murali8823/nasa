import httpx
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import os
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class AuthToken:
    """NASA Earthdata authentication token"""
    access_token: str
    token_type: str
    expires_at: datetime
    refresh_token: Optional[str] = None

    @property
    def is_expired(self) -> bool:
        """Check if token is expired with 5-minute buffer"""
        return datetime.now() >= (self.expires_at - timedelta(minutes=5))

    @property
    def authorization_header(self) -> str:
        """Get authorization header value"""
        return f"{self.token_type} {self.access_token}"


class NASAEarthdataAuth:
    """NASA Earthdata Login authentication service"""
    
    def __init__(self):
        self.base_url = "https://urs.earthdata.nasa.gov"
        self.username = os.getenv("NASA_EARTHDATA_USERNAME")
        self.password = os.getenv("NASA_EARTHDATA_PASSWORD")
        self._token: Optional[AuthToken] = None
        self._client: Optional[httpx.AsyncClient] = None
        
        if not self.username or not self.password:
            logger.warning("NASA Earthdata credentials not found in environment variables")

    async def __aenter__(self):
        """Async context manager entry"""
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            follow_redirects=True
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self._client:
            await self._client.aclose()

    async def authenticate(self) -> AuthToken:
        """Authenticate with NASA Earthdata Login and get access token"""
        if not self.username or not self.password:
            raise ValueError("NASA Earthdata credentials not configured")

        if self._token and not self._token.is_expired:
            return self._token

        try:
            # NASA Earthdata uses OAuth2 with username/password flow
            auth_data = {
                "grant_type": "password",
                "username": self.username,
                "password": self.password,
                "client_id": "earthdata_client"  # Default client ID
            }

            if not self._client:
                self._client = httpx.AsyncClient(timeout=httpx.Timeout(30.0))

            response = await self._client.post(
                f"{self.base_url}/oauth/token",
                data=auth_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )

            if response.status_code == 200:
                token_data = response.json()
                expires_in = token_data.get("expires_in", 3600)  # Default 1 hour
                
                self._token = AuthToken(
                    access_token=token_data["access_token"],
                    token_type=token_data.get("token_type", "Bearer"),
                    expires_at=datetime.now() + timedelta(seconds=expires_in),
                    refresh_token=token_data.get("refresh_token")
                )
                
                logger.info("Successfully authenticated with NASA Earthdata")
                return self._token
            else:
                logger.error(f"Authentication failed: {response.status_code} - {response.text}")
                raise Exception(f"NASA Earthdata authentication failed: {response.status_code}")

        except httpx.RequestError as e:
            logger.error(f"Network error during authentication: {e}")
            raise Exception(f"Network error during NASA authentication: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during authentication: {e}")
            raise

    async def get_valid_token(self) -> AuthToken:
        """Get a valid token, refreshing if necessary"""
        if not self._token or self._token.is_expired:
            if self._token and self._token.refresh_token:
                try:
                    return await self._refresh_token()
                except Exception as e:
                    logger.warning(f"Token refresh failed, re-authenticating: {e}")
            
            return await self.authenticate()
        
        return self._token

    async def _refresh_token(self) -> AuthToken:
        """Refresh the access token using refresh token"""
        if not self._token or not self._token.refresh_token:
            raise ValueError("No refresh token available")

        try:
            refresh_data = {
                "grant_type": "refresh_token",
                "refresh_token": self._token.refresh_token,
                "client_id": "earthdata_client"
            }

            if not self._client:
                self._client = httpx.AsyncClient(timeout=httpx.Timeout(30.0))

            response = await self._client.post(
                f"{self.base_url}/oauth/token",
                data=refresh_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )

            if response.status_code == 200:
                token_data = response.json()
                expires_in = token_data.get("expires_in", 3600)
                
                self._token = AuthToken(
                    access_token=token_data["access_token"],
                    token_type=token_data.get("token_type", "Bearer"),
                    expires_at=datetime.now() + timedelta(seconds=expires_in),
                    refresh_token=token_data.get("refresh_token", self._token.refresh_token)
                )
                
                logger.info("Successfully refreshed NASA Earthdata token")
                return self._token
            else:
                raise Exception(f"Token refresh failed: {response.status_code}")

        except Exception as e:
            logger.error(f"Token refresh error: {e}")
            raise

    async def revoke_token(self) -> bool:
        """Revoke the current access token"""
        if not self._token:
            return True

        try:
            if not self._client:
                self._client = httpx.AsyncClient(timeout=httpx.Timeout(30.0))

            response = await self._client.post(
                f"{self.base_url}/oauth/revoke",
                data={"token": self._token.access_token},
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )

            self._token = None
            logger.info("Successfully revoked NASA Earthdata token")
            return response.status_code == 200

        except Exception as e:
            logger.error(f"Token revocation error: {e}")
            return False


class NASAAPIBase:
    """Base class for NASA API services with authentication and retry logic"""
    
    def __init__(self, auth_service: Optional[NASAEarthdataAuth] = None):
        self.auth_service = auth_service or NASAEarthdataAuth()
        self._client: Optional[httpx.AsyncClient] = None
        self.max_retries = 3
        self.retry_delay = 1.0  # seconds
        self.rate_limit_delay = 2.0  # seconds between requests

    async def __aenter__(self):
        """Async context manager entry"""
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(60.0),
            follow_redirects=True,
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
        )
        await self.auth_service.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self._client:
            await self._client.aclose()
        await self.auth_service.__aexit__(exc_type, exc_val, exc_tb)

    async def _make_authenticated_request(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> httpx.Response:
        """Make an authenticated request with retry logic"""
        if not self._client:
            raise RuntimeError("Client not initialized. Use async context manager.")

        # Get valid authentication token
        token = await self.auth_service.get_valid_token()
        
        # Add authorization header
        headers = kwargs.get("headers", {})
        headers["Authorization"] = token.authorization_header
        kwargs["headers"] = headers

        # Implement retry logic with exponential backoff
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                # Rate limiting - wait between requests
                if attempt > 0:
                    await asyncio.sleep(self.retry_delay * (2 ** (attempt - 1)))

                response = await self._client.request(method, url, **kwargs)
                
                # Handle rate limiting
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", self.rate_limit_delay))
                    logger.warning(f"Rate limited, waiting {retry_after} seconds")
                    await asyncio.sleep(retry_after)
                    continue
                
                # Handle authentication errors
                if response.status_code == 401:
                    logger.warning("Authentication failed, refreshing token")
                    token = await self.auth_service.authenticate()
                    headers["Authorization"] = token.authorization_header
                    kwargs["headers"] = headers
                    continue
                
                # Handle server errors (5xx) - retry
                if 500 <= response.status_code < 600:
                    logger.warning(f"Server error {response.status_code}, retrying...")
                    continue
                
                # Success or client error (4xx) - return response
                return response
                
            except httpx.RequestError as e:
                last_exception = e
                logger.warning(f"Request error on attempt {attempt + 1}: {e}")
                if attempt == self.max_retries - 1:
                    break
                continue
        
        # All retries exhausted
        if last_exception:
            raise last_exception
        else:
            raise Exception(f"Request failed after {self.max_retries} attempts")

    async def get(self, url: str, **kwargs) -> httpx.Response:
        """Make authenticated GET request"""
        return await self._make_authenticated_request("GET", url, **kwargs)

    async def post(self, url: str, **kwargs) -> httpx.Response:
        """Make authenticated POST request"""
        return await self._make_authenticated_request("POST", url, **kwargs)

    async def put(self, url: str, **kwargs) -> httpx.Response:
        """Make authenticated PUT request"""
        return await self._make_authenticated_request("PUT", url, **kwargs)

    async def delete(self, url: str, **kwargs) -> httpx.Response:
        """Make authenticated DELETE request"""
        return await self._make_authenticated_request("DELETE", url, **kwargs)

    def validate_response(self, response: httpx.Response) -> Dict[str, Any]:
        """Validate and parse JSON response"""
        try:
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
            raise Exception(f"API request failed: {e.response.status_code} - {e.response.text}")
        except ValueError as e:
            logger.error(f"Invalid JSON response: {e}")
            raise Exception(f"Invalid JSON response from API: {e}")

    async def health_check(self) -> bool:
        """Check if the NASA API service is accessible"""
        try:
            # Try to authenticate
            await self.auth_service.get_valid_token()
            return True
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False