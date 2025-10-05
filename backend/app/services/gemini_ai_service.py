"""Google Gemini AI service for weather-related conversations"""

import httpx
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class GeminiResponse:
    """Gemini AI response data"""
    content: str
    confidence: float
    sources: List[str]
    suggestions: List[str]
    model_used: str
    tokens_used: int


@dataclass
class ConversationContext:
    """Context for maintaining conversation state"""
    location: Optional[Dict[str, float]] = None
    weather_data: Optional[Any] = None  # Using Any to avoid circular imports
    conversation_history: List[Any] = None
    user_preferences: Dict[str, Any] = None

    def __post_init__(self):
        if self.conversation_history is None:
            self.conversation_history = []
        if self.user_preferences is None:
            self.user_preferences = {}


class GeminiAIService:
    """Google Gemini AI service for weather-related conversations"""
    
    def __init__(self, api_key: Optional[str] = None):
        from ..config import get_settings
        settings = get_settings()
        
        self.api_key = api_key or settings.gemini_api_key or settings.google_gemini_api_key
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"
        self.model = settings.google_gemini_model
        self.max_tokens = 2048
        self.temperature = 0.7
        
        if not self.api_key:
            raise ValueError("Gemini API key is required")
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(settings.api_timeout),
            headers=self._get_default_headers()
        )

    def _get_default_headers(self) -> Dict[str, str]:
        """Get default headers for Gemini API requests"""
        return {
            "Content-Type": "application/json",
            "User-Agent": "NASA-Earth-Dashboard/1.0"
        }

    async def test_connection(self) -> bool:
        """Test connection to Gemini API"""
        try:
            response = await self.client.post(
                f"{self.base_url}/models/{self.model}:generateContent",
                params={"key": self.api_key},
                json={
                    "contents": [{
                        "parts": [{"text": "Hello, this is a connection test."}]
                    }]
                }
            )
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Gemini API connection test failed: {e}")
            return False
        
        if not self.api_key:
            logger.warning("Google Gemini API key not configured")
        
        # System prompts for different types of interactions
        self.system_prompts = {
            "weather_assistant": self._get_weather_assistant_prompt(),
            "data_explainer": self._get_data_explainer_prompt(),
            "risk_advisor": self._get_risk_advisor_prompt(),
            "climate_analyst": self._get_climate_analyst_prompt()
        }

    async def generate_weather_explanation(
        self,
        user_query: str,
        weather_data: Any,
        location: Dict[str, float],
        context: Optional[ConversationContext] = None
    ) -> GeminiResponse:
        """Generate natural language explanation of weather data"""
        try:
            weather_context = self._format_weather_context(weather_data, location)
            prompt = self._build_weather_prompt(user_query, weather_context, context)
            response = await self._call_gemini_api(prompt, "weather_assistant")
            return self._parse_gemini_response(response, weather_data)
        except Exception as e:
            logger.error(f"Error generating weather explanation: {e}")
            return self._create_fallback_response(str(e))

    async def generate_probability_explanation(
        self,
        user_query: str,
        probabilities: Any,
        location: Dict[str, float],
        context: Optional[ConversationContext] = None
    ) -> GeminiResponse:
        """Generate explanation of probability metrics"""
        try:
            prob_context = self._format_probability_context(probabilities, location)
            prompt = self._build_probability_prompt(user_query, prob_context, context)
            response = await self._call_gemini_api(prompt, "risk_advisor")
            return self._parse_gemini_response(response, None)
        except Exception as e:
            logger.error(f"Error generating probability explanation: {e}")
            return self._create_fallback_response(str(e))

    async def continue_conversation(
        self,
        user_query: str,
        context: ConversationContext
    ) -> GeminiResponse:
        """Continue an existing conversation with context"""
        try:
            prompt = self._build_conversation_prompt(user_query, context)
            response = await self._call_gemini_api(prompt, "weather_assistant")
            return self._parse_gemini_response(response, context.weather_data)
        except Exception as e:
            logger.error(f"Error continuing conversation: {e}")
            return self._create_fallback_response(str(e))

    def format_weather_context(self, weather_data: Any, location: Dict[str, float]) -> str:
        """Public method to format weather data as context string"""
        return self._format_weather_context(weather_data, location)

    async def provide_weather_recommendations(
        self,
        weather_data: Any,
        user_context: str,
        location: Dict[str, float]
    ) -> GeminiResponse:
        """Generate weather-based recommendations"""
        try:
            weather_context = self._format_weather_context(weather_data, location)
            prompt = f"""
            Weather Context: {weather_context}
            User Context: {user_context}
            
            Please provide specific, actionable recommendations based on the weather conditions and user context.
            """
            response = await self._call_gemini_api(prompt, "weather_assistant")
            return self._parse_gemini_response(response, weather_data)
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            return self._create_fallback_response(str(e))

    async def analyze_climate_trends(
        self,
        user_query: str,
        climate_data: Any,
        location: Dict[str, float]
    ) -> GeminiResponse:
        """Analyze climate trends and patterns"""
        try:
            climate_context = self._format_climate_context(climate_data, location)
            prompt = f"""
            Climate Data: {climate_context}
            User Question: {user_query}
            
            Please analyze the climate trends and patterns, providing insights about long-term changes.
            """
            response = await self._call_gemini_api(prompt, "climate_analyst")
            return self._parse_gemini_response(response, climate_data)
        except Exception as e:
            logger.error(f"Error analyzing climate trends: {e}")
            return self._create_fallback_response(str(e))

    async def health_check(self) -> bool:
        """Check if the Gemini AI service is healthy"""
        try:
            if not self.api_key:
                return False
            
            # Simple test call
            test_response = await self._call_gemini_api(
                "Hello, please respond with 'OK'", 
                "weather_assistant"
            )
            return bool(test_response.get("candidates"))
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False

    async def _call_gemini_api(self, prompt: str, prompt_type: str) -> Dict[str, Any]:
        """Make API call to Google Gemini"""
        if not self.api_key:
            raise ValueError("Google Gemini API key not configured")
        
        system_prompt = self.system_prompts.get(prompt_type, self.system_prompts["weather_assistant"])
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": f"{system_prompt}\n\nUser Query: {prompt}"}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": self.temperature,
                "maxOutputTokens": self.max_tokens,
                "topP": 0.8,
                "topK": 40
            }
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/models/{self.model}:generateContent",
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.api_key
                },
                json=payload
            )
            
            if response.status_code != 200:
                logger.error(f"Gemini API error: {response.status_code} - {response.text}")
                raise httpx.HTTPStatusError(
                    f"Gemini API returned {response.status_code}",
                    request=response.request,
                    response=response
                )
            
            return response.json()

    def _format_weather_context(self, weather_data: Any, location: Dict[str, float]) -> str:
        """Format weather data into context string for AI"""
        context_parts = []
        context_parts.append(f"Location: {location['latitude']:.4f}°N, {location['longitude']:.4f}°E")
        
        try:
            if hasattr(weather_data, 'temperature') and weather_data.temperature.data:
                temp_values = [p.temperature for p in weather_data.temperature.data if p.temperature is not None]
                if temp_values:
                    context_parts.append(f"Temperature: {min(temp_values):.1f} to {max(temp_values):.1f} {weather_data.temperature.unit}")
                    context_parts.append(f"Average temperature: {sum(temp_values)/len(temp_values):.1f} {weather_data.temperature.unit}")
            
            if hasattr(weather_data, 'precipitation') and weather_data.precipitation.data:
                precip_values = [p.precipitation for p in weather_data.precipitation.data if p.precipitation is not None]
                if precip_values:
                    context_parts.append(f"Precipitation: {min(precip_values):.1f} to {max(precip_values):.1f} {weather_data.precipitation.unit}")
                    context_parts.append(f"Total precipitation: {sum(precip_values):.1f} {weather_data.precipitation.unit}")
            
            if hasattr(weather_data, 'wind_speed') and weather_data.wind_speed.data:
                wind_values = [p.wind_speed for p in weather_data.wind_speed.data if p.wind_speed is not None]
                if wind_values:
                    context_parts.append(f"Wind speed: {min(wind_values):.1f} to {max(wind_values):.1f} {weather_data.wind_speed.unit}")
                    context_parts.append(f"Average wind speed: {sum(wind_values)/len(wind_values):.1f} {weather_data.wind_speed.unit}")
            
            if hasattr(weather_data, 'air_quality') and weather_data.air_quality.data:
                aqi_values = [p.air_quality_index for p in weather_data.air_quality.data if p.air_quality_index is not None]
                if aqi_values:
                    context_parts.append(f"Air Quality Index: {min(aqi_values)} to {max(aqi_values)} {weather_data.air_quality.unit}")
                    context_parts.append(f"Average AQI: {sum(aqi_values)/len(aqi_values):.0f} {weather_data.air_quality.unit}")
            
            if hasattr(weather_data, 'probabilities') and weather_data.probabilities:
                context_parts.append("Risk Probabilities:")
                context_parts.append(f"- High temperature (>90°F): {weather_data.probabilities.high_temperature_prob:.1%}")
                context_parts.append(f"- Heavy rainfall (>50mm/day): {weather_data.probabilities.heavy_rain_prob:.1%}")
                context_parts.append(f"- Poor air quality (AQI >100): {weather_data.probabilities.poor_air_quality_prob:.1%}")
                context_parts.append(f"- High winds (>25mph): {weather_data.probabilities.high_wind_prob:.1%}")
        
        except Exception as e:
            logger.warning(f"Error formatting weather context: {e}")
            context_parts.append("Weather data available but could not be formatted")
        
        return "\n".join(context_parts)

    def _format_probability_context(self, probabilities: Any, location: Dict[str, float]) -> str:
        """Format probability metrics into context string"""
        context_parts = [
            f"Location: {location['latitude']:.4f}°N, {location['longitude']:.4f}°E",
            "Weather Risk Analysis:"
        ]
        
        try:
            context_parts.extend([
                f"- High Temperature Risk (>90°F): {probabilities.high_temperature_prob:.1%}",
                f"- Heavy Rainfall Risk (>50mm/day): {probabilities.heavy_rain_prob:.1%}",
                f"- Poor Air Quality Risk (AQI >100): {probabilities.poor_air_quality_prob:.1%}",
                f"- High Wind Risk (>25mph): {probabilities.high_wind_prob:.1%}"
            ])
        except Exception as e:
            logger.warning(f"Error formatting probability context: {e}")
            context_parts.append("Probability data available but could not be formatted")
        
        return "\n".join(context_parts)

    def _build_weather_prompt(self, user_query: str, weather_context: str, context: Optional[ConversationContext]) -> str:
        """Build prompt for weather explanation"""
        prompt_parts = [
            "Weather Data Context:",
            weather_context,
            "",
            f"User Question: {user_query}",
            "",
            "Please provide a clear, helpful explanation based on the weather data above."
        ]
        
        if context and context.conversation_history:
            recent_messages = context.conversation_history[-3:]
            if recent_messages:
                prompt_parts.insert(-2, "Recent Conversation:")
                for msg in recent_messages:
                    if hasattr(msg, 'sender') and hasattr(msg, 'content'):
                        prompt_parts.insert(-2, f"{msg.sender}: {msg.content}")
                prompt_parts.insert(-2, "")
        
        return "\n".join(prompt_parts)

    def _build_probability_prompt(self, user_query: str, prob_context: str, context: Optional[ConversationContext]) -> str:
        """Build prompt for probability explanation"""
        return "\n".join([
            "Risk Assessment Data:",
            prob_context,
            "",
            f"User Question: {user_query}",
            "",
            "Please explain these risk probabilities in simple terms and provide practical advice."
        ])

    def _build_conversation_prompt(self, user_query: str, context: ConversationContext) -> str:
        """Build prompt for continuing conversation"""
        prompt_parts = [f"User Question: {user_query}"]
        
        if context.weather_data and context.location:
            weather_context = self._format_weather_context(context.weather_data, context.location)
            prompt_parts.insert(0, "Current Weather Data:")
            prompt_parts.insert(1, weather_context)
            prompt_parts.insert(2, "")
        
        if context.conversation_history:
            recent_messages = context.conversation_history[-5:]
            prompt_parts.insert(-1, "Conversation History:")
            for msg in recent_messages:
                if hasattr(msg, 'sender') and hasattr(msg, 'content'):
                    prompt_parts.insert(-1, f"{msg.sender}: {msg.content}")
            prompt_parts.insert(-1, "")
        
        return "\n".join(prompt_parts)

    def _parse_gemini_response(self, response: Dict[str, Any], weather_data: Optional[Any]) -> GeminiResponse:
        """Parse Gemini API response into structured format"""
        try:
            candidates = response.get("candidates", [])
            if not candidates:
                raise ValueError("No candidates in Gemini response")
            
            content = candidates[0].get("content", {})
            parts = content.get("parts", [])
            if not parts:
                raise ValueError("No content parts in Gemini response")
            
            text_content = parts[0].get("text", "")
            usage_metadata = response.get("usageMetadata", {})
            tokens_used = usage_metadata.get("totalTokenCount", 0)
            
            suggestions = self._generate_suggestions(weather_data)
            confidence = self._estimate_confidence(text_content, weather_data)
            
            return GeminiResponse(
                content=text_content,
                confidence=confidence,
                sources=["NASA POWER API", "Google Gemini AI"],
                suggestions=suggestions,
                model_used=self.model,
                tokens_used=tokens_used
            )
            
        except Exception as e:
            logger.error(f"Error parsing Gemini response: {e}")
            raise ValueError(f"Failed to parse Gemini response: {str(e)}")

    def _generate_suggestions(self, weather_data: Optional[Any]) -> List[str]:
        """Generate follow-up suggestions based on weather data"""
        suggestions = [
            "What does this weather pattern mean for outdoor activities?",
            "How do these conditions compare to historical averages?",
            "What should I prepare for based on these forecasts?"
        ]
        
        try:
            if weather_data and hasattr(weather_data, 'probabilities') and weather_data.probabilities:
                if weather_data.probabilities.high_temperature_prob > 0.3:
                    suggestions.append("What precautions should I take for high temperatures?")
                if weather_data.probabilities.heavy_rain_prob > 0.3:
                    suggestions.append("How should I prepare for potential heavy rainfall?")
                if weather_data.probabilities.poor_air_quality_prob > 0.3:
                    suggestions.append("What can I do about poor air quality?")
        except Exception:
            pass
        
        return suggestions[:4]

    def _estimate_confidence(self, content: str, weather_data: Optional[Any]) -> float:
        """Estimate confidence in the response (simplified heuristic)"""
        base_confidence = 0.8
        
        if len(content) < 50:
            base_confidence -= 0.2
        elif len(content) > 200:
            base_confidence += 0.1
        
        if weather_data:
            data_completeness = 0
            try:
                if hasattr(weather_data, 'temperature') and weather_data.temperature.data:
                    data_completeness += 0.25
                if hasattr(weather_data, 'precipitation') and weather_data.precipitation.data:
                    data_completeness += 0.25
                if hasattr(weather_data, 'wind_speed') and weather_data.wind_speed.data:
                    data_completeness += 0.25
                if hasattr(weather_data, 'air_quality') and weather_data.air_quality.data:
                    data_completeness += 0.25
                
                base_confidence = base_confidence * (0.5 + data_completeness * 0.5)
            except Exception:
                pass
        
        return min(max(base_confidence, 0.1), 0.95)

    def _create_fallback_response(self, error_message: str) -> GeminiResponse:
        """Create fallback response when AI service fails"""
        return GeminiResponse(
            content="I'm sorry, I'm having trouble processing your request right now. Please try again later or rephrase your question.",
            confidence=0.1,
            sources=["Fallback Response"],
            suggestions=[
                "Try asking a simpler question",
                "Check if the weather data is available",
                "Refresh the page and try again"
            ],
            model_used="fallback",
            tokens_used=0
        )

    def _get_weather_assistant_prompt(self) -> str:
        """System prompt for weather assistant role"""
        return """You are a helpful weather assistant with expertise in meteorology and climate science. 
        Your role is to explain weather data and conditions in clear, accessible language. 
        
        Guidelines:
        - Use simple, non-technical language when possible
        - Provide practical advice and insights
        - Be accurate and cite the data sources when relevant
        - Help users understand what the weather data means for their daily activities
        - If asked about future conditions, clarify that you're analyzing current/historical data
        - Always be helpful and encouraging
        
        Focus on being informative, practical, and easy to understand."""

    def _get_data_explainer_prompt(self) -> str:
        """System prompt for data explanation role"""
        return """You are a data analyst specializing in weather and climate data interpretation.
        Your role is to explain complex weather datasets, statistics, and trends in understandable terms.
        
        Guidelines:
        - Break down complex data into digestible insights
        - Explain statistical concepts in simple terms
        - Highlight important patterns and anomalies
        - Provide context for what the numbers mean
        - Use analogies and examples when helpful
        - Be precise but accessible
        
        Focus on making data meaningful and actionable for the user."""

    def _get_risk_advisor_prompt(self) -> str:
        """System prompt for risk advisory role"""
        return """You are a weather risk advisor helping people understand and prepare for weather-related risks.
        Your role is to interpret probability data and provide practical safety advice.
        
        Guidelines:
        - Explain probabilities in terms people can understand
        - Provide specific, actionable safety recommendations
        - Help users assess risk levels appropriately
        - Suggest preparation strategies for different scenarios
        - Be clear about uncertainty and limitations
        - Prioritize safety while avoiding unnecessary alarm
        
        Focus on helping users make informed decisions about weather-related risks."""

    def _get_climate_analyst_prompt(self) -> str:
        """System prompt for climate analysis role"""
        return """You are a climate analyst with expertise in long-term weather patterns and climate science.
        Your role is to provide insights about climate trends, patterns, and their implications.
        
        Guidelines:
        - Distinguish between weather and climate
        - Explain trends and patterns in historical context
        - Discuss implications of climate data
        - Be scientifically accurate while remaining accessible
        - Acknowledge uncertainty and limitations in data
        - Connect local patterns to broader climate science
        
        Focus on providing meaningful climate insights based on the available data."""

    async def generate_response(
        self,
        query: str,
        context: Optional[ConversationContext] = None
    ) -> GeminiResponse:
        """Generate AI response for weather-related queries"""
        try:
            # Build the prompt with context
            prompt = self._build_prompt(query, context)
            
            # Prepare request payload
            payload = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "temperature": self.temperature,
                    "maxOutputTokens": self.max_tokens,
                    "topP": 0.8,
                    "topK": 10
                }
            }
            
            # Make API request
            start_time = datetime.now()
            response = await self.client.post(
                f"{self.base_url}/models/{self.model}:generateContent",
                params={"key": self.api_key},
                json=payload
            )
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Log API call
            from ..utils.logger import log_api_call
            log_api_call(
                service="GEMINI",
                endpoint="generateContent",
                params={"query_length": len(query)},
                response_status=response.status_code,
                execution_time=execution_time
            )
            
            if response.status_code != 200:
                raise Exception(f"Gemini API error: {response.status_code} - {response.text}")
            
            # Parse response
            response_data = response.json()
            return self._parse_response(response_data)
            
        except Exception as e:
            logger.error(f"Error generating Gemini response: {e}")
            raise

    def _build_prompt(self, query: str, context: Optional[ConversationContext] = None) -> str:
        """Build a comprehensive prompt with weather context"""
        prompt_parts = [
            "You are an expert climate scientist and meteorologist with access to NASA Earth observation data.",
            "Provide accurate, helpful, and educational responses about weather, climate, and environmental topics.",
            ""
        ]
        
        # Add location context
        if context and context.location:
            lat = context.location.get('latitude', 0)
            lon = context.location.get('longitude', 0)
            prompt_parts.extend([
                f"Current location: {lat:.4f}°N, {lon:.4f}°E",
                ""
            ])
        
        # Add weather data context
        if context and context.weather_data:
            prompt_parts.extend([
                "Current weather data available:",
                self._format_weather_context(context.weather_data),
                ""
            ])
        
        # Add conversation history
        if context and context.conversation_history:
            prompt_parts.extend([
                "Previous conversation context:",
                self._format_conversation_history(context.conversation_history[-3:]),  # Last 3 messages
                ""
            ])
        
        # Add the user query
        prompt_parts.extend([
            "User question:",
            query,
            "",
            "Please provide a comprehensive, accurate response based on the available data and scientific knowledge."
        ])
        
        return "\n".join(prompt_parts)

    def _format_weather_context(self, weather_data: Any) -> str:
        """Format weather data for the AI prompt"""
        try:
            context_parts = []
            
            if hasattr(weather_data, 'temperature') and weather_data.temperature:
                temp_data = weather_data.temperature.data
                if temp_data:
                    latest_temp = temp_data[-1].temperature if temp_data else None
                    avg_temp = sum(d.temperature for d in temp_data if d.temperature) / len(temp_data)
                    context_parts.append(f"- Temperature: Latest {latest_temp}°C, Average {avg_temp:.1f}°C")
            
            if hasattr(weather_data, 'precipitation') and weather_data.precipitation:
                precip_data = weather_data.precipitation.data
                if precip_data:
                    total_precip = sum(d.precipitation for d in precip_data if d.precipitation)
                    context_parts.append(f"- Total precipitation: {total_precip:.1f}mm")
            
            if hasattr(weather_data, 'windSpeed') and weather_data.windSpeed:
                wind_data = weather_data.windSpeed.data
                if wind_data:
                    avg_wind = sum(d.windSpeed for d in wind_data if d.windSpeed) / len(wind_data)
                    context_parts.append(f"- Average wind speed: {avg_wind:.1f}m/s")
            
            return "\n".join(context_parts) if context_parts else "No specific weather data available"
            
        except Exception as e:
            logger.warning(f"Error formatting weather context: {e}")
            return "Weather data available but could not be formatted"

    def _format_conversation_history(self, history: List[Any]) -> str:
        """Format conversation history for context"""
        try:
            formatted_history = []
            for msg in history:
                if hasattr(msg, 'sender') and hasattr(msg, 'content'):
                    role = "User" if msg.sender == "user" else "Assistant"
                    formatted_history.append(f"{role}: {msg.content[:100]}...")
            
            return "\n".join(formatted_history)
        except Exception as e:
            logger.warning(f"Error formatting conversation history: {e}")
            return "Previous conversation available but could not be formatted"

    def _parse_response(self, response_data: Dict[str, Any]) -> GeminiResponse:
        """Parse Gemini API response"""
        try:
            candidates = response_data.get("candidates", [])
            if not candidates:
                raise ValueError("No response candidates found")
            
            candidate = candidates[0]
            content = candidate.get("content", {})
            parts = content.get("parts", [])
            
            if not parts:
                raise ValueError("No content parts found in response")
            
            # Extract the main text content
            text_content = parts[0].get("text", "")
            
            # Extract metadata
            usage_metadata = response_data.get("usageMetadata", {})
            tokens_used = usage_metadata.get("totalTokenCount", 0)
            
            return GeminiResponse(
                content=text_content,
                confidence=0.9,  # Gemini doesn't provide confidence scores
                sources=["NASA Earth Observation Data", "Climate Science Knowledge"],
                suggestions=[],
                model_used=self.model,
                tokens_used=tokens_used
            )
            
        except Exception as e:
            logger.error(f"Error parsing Gemini response: {e}")
            raise

    async def close(self):
        """Close the HTTP client"""
        if hasattr(self, 'client'):
            await self.client.aclose()