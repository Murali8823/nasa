import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from fastapi.testclient import TestClient
from fastapi import HTTPException

from app.main import app
from app.services.gemini_ai_service import GeminiResponse, ConversationContext
from app.models.core import WeatherData, TimeSeriesData, WeatherDataPoint, ProbabilityMetrics, ChatMessage


class TestGeminiChatEndpoints:
    @pytest.fixture
    def client(self):
        return TestClient(app)

    @pytest.fixture
    def mock_gemini_response(self):
        return GeminiResponse(
            content="Based on the weather data, you can expect temperatures around 25°C with light precipitation. I recommend carrying an umbrella and dressing in layers.",
            confidence=0.85,
            sources=["NASA POWER API", "NASA GPM"],
            suggestions=["Ask about specific weather risks", "Get recommendations for outdoor activities"],
            model_used="gemini-pro",
            tokens_used=150
        )

    @pytest.fixture
    def sample_weather_data(self):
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
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), precipitation=2.0),
                ],
                unit="mm/day",
                parameter="precipitation"
            ),
            wind_speed=TimeSeriesData(
                data=[
                    WeatherDataPoint(timestamp=datetime(2023, 1, 1), wind_speed=8.0),
                    WeatherDataPoint(timestamp=datetime(2023, 1, 2), wind_speed=10.0),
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
    def chat_request_data(self):
        return {
            "message": "What's the weather like today?",
            "location": {
                "latitude": 40.7128,
                "longitude": -74.0060
            },
            "date_range": {
                "start_date": "2023-01-01T00:00:00Z",
                "end_date": "2023-01-07T23:59:59Z"
            }
        }

    def test_chat_with_gemini_success(self, client, mock_gemini_response, sample_weather_data, chat_request_data):
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini, \
             patch('app.api.gemini_chat_endpoints.get_nasa_aggregator') as mock_get_nasa:
            
            # Mock services
            mock_gemini_service = AsyncMock()
            mock_gemini_service.continue_conversation.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            mock_nasa_service = AsyncMock()
            mock_nasa_service.get_comprehensive_weather_data.return_value = sample_weather_data
            mock_get_nasa.return_value = mock_nasa_service
            
            response = client.post("/api/gemini/chat", json=chat_request_data)
            
            assert response.status_code == 200
            data = response.json()
            
            assert "conversation_id" in data
            assert data["response"] == mock_gemini_response.content
            assert data["confidence"] == mock_gemini_response.confidence
            assert data["sources"] == mock_gemini_response.sources
            assert data["suggestions"] == mock_gemini_response.suggestions
            assert data["model_used"] == mock_gemini_response.model_used
            assert data["tokens_used"] == mock_gemini_response.tokens_used

    def test_chat_with_conversation_id(self, client, mock_gemini_response, chat_request_data):
        chat_request_data["conversation_id"] = "existing_conv_123"
        
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_service.continue_conversation.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            response = client.post("/api/gemini/chat", json=chat_request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["conversation_id"] == "existing_conv_123"

    def test_chat_without_location(self, client, mock_gemini_response):
        request_data = {
            "message": "Hello, how are you?"
        }
        
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_service.continue_conversation.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            response = client.post("/api/gemini/chat", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["response"] == mock_gemini_response.content

    def test_explain_weather_data_success(self, client, mock_gemini_response, sample_weather_data, chat_request_data):
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini, \
             patch('app.api.gemini_chat_endpoints.get_nasa_aggregator') as mock_get_nasa:
            
            mock_gemini_service = AsyncMock()
            mock_gemini_service.generate_weather_explanation.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            mock_nasa_service = AsyncMock()
            mock_nasa_service.get_comprehensive_weather_data.return_value = sample_weather_data
            mock_get_nasa.return_value = mock_nasa_service
            
            response = client.post("/api/gemini/explain-weather", json=chat_request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["response"] == mock_gemini_response.content

    def test_explain_weather_data_no_location(self, client):
        request_data = {
            "message": "Explain the weather"
        }
        
        response = client.post("/api/gemini/explain-weather", json=request_data)
        
        assert response.status_code == 400
        assert "Location is required" in response.json()["detail"]

    def test_explain_probabilities_success(self, client, mock_gemini_response, sample_weather_data, chat_request_data):
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini, \
             patch('app.api.gemini_chat_endpoints.get_nasa_aggregator') as mock_get_nasa:
            
            mock_gemini_service = AsyncMock()
            mock_gemini_service.explain_probability_analysis.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            mock_nasa_service = AsyncMock()
            mock_nasa_service.get_comprehensive_weather_data.return_value = sample_weather_data
            mock_get_nasa.return_value = mock_nasa_service
            
            response = client.post("/api/gemini/explain-probabilities", json=chat_request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["response"] == mock_gemini_response.content

    def test_explain_probabilities_no_location(self, client):
        request_data = {
            "message": "What do these probabilities mean?"
        }
        
        response = client.post("/api/gemini/explain-probabilities", json=request_data)
        
        assert response.status_code == 400
        assert "Location is required" in response.json()["detail"]

    def test_get_recommendations_success(self, client, mock_gemini_response, sample_weather_data, chat_request_data):
        chat_request_data["message"] = "I'm planning an outdoor wedding"
        
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini, \
             patch('app.api.gemini_chat_endpoints.get_nasa_aggregator') as mock_get_nasa:
            
            mock_gemini_service = AsyncMock()
            mock_gemini_service.provide_weather_recommendations.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            mock_nasa_service = AsyncMock()
            mock_nasa_service.get_comprehensive_weather_data.return_value = sample_weather_data
            mock_get_nasa.return_value = mock_nasa_service
            
            response = client.post("/api/gemini/recommendations", json=chat_request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["response"] == mock_gemini_response.content

    def test_get_recommendations_no_location(self, client):
        request_data = {
            "message": "I need weather recommendations"
        }
        
        response = client.post("/api/gemini/recommendations", json=request_data)
        
        assert response.status_code == 400
        assert "Location is required" in response.json()["detail"]

    def test_analyze_climate_success(self, client, mock_gemini_response, chat_request_data):
        climate_data = {
            "temperature": {
                "statistics": {"mean": 25.0, "min": 20.0, "max": 30.0},
                "trend": {"direction": "increasing", "confidence": 85}
            }
        }
        
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini, \
             patch('app.api.gemini_chat_endpoints.get_nasa_aggregator') as mock_get_nasa:
            
            mock_gemini_service = AsyncMock()
            mock_gemini_service.analyze_climate_trends.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            mock_nasa_service = AsyncMock()
            mock_nasa_service.get_climate_summary.return_value = climate_data
            mock_get_nasa.return_value = mock_nasa_service
            
            response = client.post("/api/gemini/analyze-climate", json=chat_request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["response"] == mock_gemini_response.content

    def test_analyze_climate_no_location(self, client):
        request_data = {
            "message": "Analyze climate trends"
        }
        
        response = client.post("/api/gemini/analyze-climate", json=request_data)
        
        assert response.status_code == 400
        assert "Location is required" in response.json()["detail"]

    def test_get_conversation_history_success(self, client):
        # First, create a conversation
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_response = GeminiResponse(
                content="Hello! How can I help you?",
                confidence=0.9,
                sources=[],
                suggestions=[],
                model_used="gemini-pro",
                tokens_used=20
            )
            mock_gemini_service.chat_with_context.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            # Create conversation
            chat_response = client.post("/api/gemini/chat", json={"message": "Hello"})
            conversation_id = chat_response.json()["conversation_id"]
            
            # Get conversation history
            response = client.get(f"/api/gemini/conversations/{conversation_id}/history")
            
            assert response.status_code == 200
            data = response.json()
            assert data["conversation_id"] == conversation_id
            assert "messages" in data
            assert data["message_count"] >= 2  # User message + AI response

    def test_get_conversation_history_not_found(self, client):
        response = client.get("/api/gemini/conversations/nonexistent_id/history")
        
        assert response.status_code == 404
        assert "Conversation not found" in response.json()["detail"]

    def test_clear_conversation_success(self, client):
        # First, create a conversation
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_response = GeminiResponse(
                content="Hello!",
                confidence=0.9,
                sources=[],
                suggestions=[],
                model_used="gemini-pro",
                tokens_used=10
            )
            mock_gemini_service.chat_with_context.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            # Create conversation
            chat_response = client.post("/api/gemini/chat", json={"message": "Hello"})
            conversation_id = chat_response.json()["conversation_id"]
            
            # Clear conversation
            response = client.delete(f"/api/gemini/conversations/{conversation_id}")
            
            assert response.status_code == 200
            assert "cleared successfully" in response.json()["message"]

    def test_clear_conversation_not_found(self, client):
        response = client.delete("/api/gemini/conversations/nonexistent_id")
        
        assert response.status_code == 404
        assert "Conversation not found" in response.json()["detail"]

    def test_list_active_conversations(self, client):
        # First, create some conversations
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_response = GeminiResponse(
                content="Hello!",
                confidence=0.9,
                sources=[],
                suggestions=[],
                model_used="gemini-pro",
                tokens_used=10
            )
            mock_gemini_service.chat_with_context.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            # Create conversations
            client.post("/api/gemini/chat", json={"message": "Hello 1"})
            client.post("/api/gemini/chat", json={"message": "Hello 2"})
            
            # List conversations
            response = client.get("/api/gemini/conversations")
            
            assert response.status_code == 200
            data = response.json()
            assert "active_conversations" in data
            assert "total_count" in data
            assert data["total_count"] >= 2

    def test_gemini_health_check_success(self, client):
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_service.health_check.return_value = True
            mock_gemini_service.model = "gemini-pro"
            mock_gemini_service.api_key = "test_key"
            mock_get_gemini.return_value = mock_gemini_service
            
            response = client.get("/api/gemini/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["service"] == "Gemini AI"
            assert data["status"] == "healthy"
            assert data["model"] == "gemini-pro"
            assert data["api_configured"] is True

    def test_gemini_health_check_unhealthy(self, client):
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_service.health_check.return_value = False
            mock_gemini_service.model = "gemini-pro"
            mock_gemini_service.api_key = "test_key"
            mock_get_gemini.return_value = mock_gemini_service
            
            response = client.get("/api/gemini/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "unhealthy"

    def test_gemini_health_check_error(self, client):
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_get_gemini.side_effect = HTTPException(status_code=503, detail="Service unavailable")
            
            response = client.get("/api/gemini/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "error"

    def test_test_gemini_connection_success(self, client):
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_response = GeminiResponse(
                content="Hello! I'm ready to help with weather information.",
                confidence=0.95,
                sources=[],
                suggestions=[],
                model_used="gemini-pro",
                tokens_used=15
            )
            mock_gemini_service.chat_with_context.return_value = mock_gemini_response
            mock_get_gemini.return_value = mock_gemini_service
            
            response = client.post("/api/gemini/test-connection")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["response"] == mock_gemini_response.content
            assert data["confidence"] == mock_gemini_response.confidence

    def test_test_gemini_connection_failure(self, client):
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_service.chat_with_context.side_effect = Exception("Connection failed")
            mock_get_gemini.return_value = mock_gemini_service
            
            response = client.post("/api/gemini/test-connection")
            
            assert response.status_code == 503
            assert "Connection test failed" in response.json()["detail"]

    def test_service_unavailable_errors(self, client, chat_request_data):
        # Test when Gemini service is unavailable
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_get_gemini.side_effect = HTTPException(status_code=503, detail="Gemini AI service not available")
            
            response = client.post("/api/gemini/chat", json=chat_request_data)
            assert response.status_code == 503

        # Test when NASA service is unavailable
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini, \
             patch('app.api.gemini_chat_endpoints.get_nasa_aggregator') as mock_get_nasa:
            
            mock_get_gemini.return_value = AsyncMock()
            mock_get_nasa.side_effect = HTTPException(status_code=503, detail="NASA data services not available")
            
            response = client.post("/api/gemini/explain-weather", json=chat_request_data)
            assert response.status_code == 503

    def test_invalid_request_data(self, client):
        # Test with invalid latitude
        invalid_data = {
            "message": "Test",
            "location": {
                "latitude": 100,  # Invalid latitude
                "longitude": -74.0060
            }
        }
        
        response = client.post("/api/gemini/chat", json=invalid_data)
        assert response.status_code == 422  # Validation error

    def test_missing_required_fields(self, client):
        # Test with missing message
        invalid_data = {
            "location": {
                "latitude": 40.7128,
                "longitude": -74.0060
            }
        }
        
        response = client.post("/api/gemini/chat", json=invalid_data)
        assert response.status_code == 422  # Validation error

    def test_error_handling_in_endpoints(self, client, chat_request_data):
        # Test error handling in chat endpoint
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            mock_gemini_service.chat_with_context.side_effect = Exception("Unexpected error")
            mock_get_gemini.return_value = mock_gemini_service
            
            response = client.post("/api/gemini/chat", json=chat_request_data)
            
            assert response.status_code == 500
            assert "Chat processing failed" in response.json()["detail"]

    def test_conversation_context_persistence(self, client):
        """Test that conversation context is maintained across multiple messages"""
        with patch('app.api.gemini_chat_endpoints.get_gemini_service') as mock_get_gemini:
            mock_gemini_service = AsyncMock()
            
            # First response
            first_response = GeminiResponse(
                content="Hello! I can help you with weather information.",
                confidence=0.9,
                sources=[],
                suggestions=["Ask about weather in your area"],
                model_used="gemini-pro",
                tokens_used=20
            )
            
            # Second response
            second_response = GeminiResponse(
                content="Based on our previous conversation, here's more weather info.",
                confidence=0.85,
                sources=["NASA POWER API"],
                suggestions=["Ask about forecasts"],
                model_used="gemini-pro",
                tokens_used=30
            )
            
            mock_gemini_service.chat_with_context.side_effect = [first_response, second_response]
            mock_get_gemini.return_value = mock_gemini_service
            
            # First message
            response1 = client.post("/api/gemini/chat", json={"message": "Hello"})
            assert response1.status_code == 200
            conversation_id = response1.json()["conversation_id"]
            
            # Second message with same conversation ID
            response2 = client.post("/api/gemini/chat", json={
                "message": "Tell me more",
                "conversation_id": conversation_id
            })
            assert response2.status_code == 200
            assert response2.json()["conversation_id"] == conversation_id
            
            # Verify conversation history was maintained
            history_response = client.get(f"/api/gemini/conversations/{conversation_id}/history")
            assert history_response.status_code == 200
            history_data = history_response.json()
            assert history_data["message_count"] == 4  # 2 user messages + 2 AI responses