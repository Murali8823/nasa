from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
from uuid import uuid4

from ..services.gemini_ai_service import GeminiAIService, ConversationContext, GeminiResponse
from ..services.nasa_data_aggregator import NASADataAggregator
from ..models.api_models import GeminiChatRequest, GeminiChatResponse
from ..models.core import ChatMessage, WeatherData, LocationInfo
from ..config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/gemini", tags=["ai-chat"])
settings = get_settings()

# Global services
gemini_service: Optional[GeminiAIService] = None

# In-memory conversation storage (in production, use Redis or database)
active_conversations: Dict[str, ConversationContext] = {}


async def initialize_gemini_services(gemini_ai_service):
    """Initialize Gemini-related services"""
    global gemini_service
    gemini_service = gemini_ai_service
    logger.info("Gemini chat services initialized")


def get_gemini_service():
    """Dependency to get Gemini AI service"""
    if gemini_service is None:
        raise HTTPException(status_code=503, detail="Gemini AI service not available")
    return gemini_service


@router.post("/chat", response_model=GeminiChatResponse)
async def chat_with_gemini(
    request: GeminiChatRequest,
    gemini: GeminiAIService = Depends(get_gemini_service)
) -> GeminiChatResponse:
    """
    Chat with Gemini AI about weather data
    
    Supports conversational interactions with context awareness
    """
    try:
        # Get or create conversation context
        conversation_id = request.conversation_id or str(uuid4())
        context = active_conversations.get(conversation_id, ConversationContext())
        
        # Update context with location if provided
        if request.location:
            context.location = {
                "latitude": request.location.latitude,
                "longitude": request.location.longitude
            }
        
        # Fetch weather data if location is available and not cached
        if context.location and not context.weather_data:
            try:
                nasa_aggregator = get_nasa_aggregator()
                weather_data = await nasa_aggregator.get_comprehensive_weather_data(
                    lat=context.location["latitude"],
                    lon=context.location["longitude"],
                    start_date=request.date_range.start_date if request.date_range else None,
                    end_date=request.date_range.end_date if request.date_range else None
                )
                context.weather_data = weather_data
            except Exception as e:
                logger.warning(f"Could not fetch weather data: {e}")
        
        # Add user message to conversation history
        user_message = ChatMessage(
            id=str(uuid4()),
            content=request.message,
            sender="user",
            timestamp=datetime.now()
        )
        context.conversation_history.append(user_message)
        
        # Generate AI response
        ai_response = await gemini.continue_conversation(request.message, context)
        
        # Add AI response to conversation history
        ai_message = ChatMessage(
            id=str(uuid4()),
            content=ai_response.content,
            sender="assistant",
            timestamp=datetime.now()
        )
        context.conversation_history.append(ai_message)
        
        # Store updated context
        active_conversations[conversation_id] = context
        
        return GeminiChatResponse(
            conversation_id=conversation_id,
            response=ai_response.content,
            confidence=ai_response.confidence,
            sources=ai_response.sources,
            suggestions=ai_response.suggestions,
            model_used=ai_response.model_used,
            tokens_used=ai_response.tokens_used,
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")


@router.post("/explain-weather", response_model=GeminiChatResponse)
async def explain_weather_data(
    request: GeminiChatRequest,
    gemini: GeminiAIService = Depends(get_gemini_service),
    nasa_aggregator: NASADataAggregator = Depends(get_nasa_aggregator)
) -> GeminiChatResponse:
    """
    Get AI explanation of weather data for a specific location
    """
    try:
        if not request.location:
            raise HTTPException(status_code=400, detail="Location is required for weather explanation")
        
        # Fetch weather data
        weather_data = await nasa_aggregator.get_comprehensive_weather_data(
            lat=request.location.latitude,
            lon=request.location.longitude,
            start_date=request.date_range.start_date if request.date_range else None,
            end_date=request.date_range.end_date if request.date_range else None
        )
        
        location_dict = {
            "latitude": request.location.latitude,
            "longitude": request.location.longitude
        }
        
        # Generate explanation
        ai_response = await gemini.generate_weather_explanation(
            request.message,
            weather_data,
            location_dict
        )
        
        return GeminiChatResponse(
            conversation_id=request.conversation_id or str(uuid4()),
            response=ai_response.content,
            confidence=ai_response.confidence,
            sources=ai_response.sources,
            suggestions=ai_response.suggestions,
            model_used=ai_response.model_used,
            tokens_used=ai_response.tokens_used,
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error explaining weather data: {e}")
        raise HTTPException(status_code=500, detail=f"Weather explanation failed: {str(e)}")


@router.post("/explain-probabilities", response_model=GeminiChatResponse)
async def explain_probability_analysis(
    request: GeminiChatRequest,
    gemini: GeminiAIService = Depends(get_gemini_service),
    nasa_aggregator: NASADataAggregator = Depends(get_nasa_aggregator)
) -> GeminiChatResponse:
    """
    Get AI explanation of weather probability analysis
    """
    try:
        if not request.location:
            raise HTTPException(status_code=400, detail="Location is required for probability analysis")
        
        # Fetch weather data to get probabilities
        weather_data = await nasa_aggregator.get_comprehensive_weather_data(
            lat=request.location.latitude,
            lon=request.location.longitude,
            start_date=request.date_range.start_date if request.date_range else None,
            end_date=request.date_range.end_date if request.date_range else None
        )
        
        location_dict = {
            "latitude": request.location.latitude,
            "longitude": request.location.longitude
        }
        
        # Generate probability explanation
        ai_response = await gemini.generate_probability_explanation(
            request.message,
            weather_data.probabilities,
            location_dict
        )
        
        return GeminiChatResponse(
            conversation_id=request.conversation_id or str(uuid4()),
            response=ai_response.content,
            confidence=ai_response.confidence,
            sources=ai_response.sources,
            suggestions=ai_response.suggestions,
            model_used=ai_response.model_used,
            tokens_used=ai_response.tokens_used,
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error explaining probabilities: {e}")
        raise HTTPException(status_code=500, detail=f"Probability explanation failed: {str(e)}")


@router.post("/recommendations", response_model=GeminiChatResponse)
async def get_weather_recommendations(
    request: GeminiChatRequest,
    gemini: GeminiAIService = Depends(get_gemini_service),
    nasa_aggregator: NASADataAggregator = Depends(get_nasa_aggregator)
) -> GeminiChatResponse:
    """
    Get AI-powered weather recommendations based on user context
    """
    try:
        if not request.location:
            raise HTTPException(status_code=400, detail="Location is required for recommendations")
        
        # Fetch weather data
        weather_data = await nasa_aggregator.get_comprehensive_weather_data(
            lat=request.location.latitude,
            lon=request.location.longitude,
            start_date=request.date_range.start_date if request.date_range else None,
            end_date=request.date_range.end_date if request.date_range else None
        )
        
        location_dict = {
            "latitude": request.location.latitude,
            "longitude": request.location.longitude
        }
        
        # Generate recommendations
        ai_response = await gemini.provide_weather_recommendations(
            weather_data,
            request.message,  # User context (e.g., "planning outdoor event")
            location_dict
        )
        
        return GeminiChatResponse(
            conversation_id=request.conversation_id or str(uuid4()),
            response=ai_response.content,
            confidence=ai_response.confidence,
            sources=ai_response.sources,
            suggestions=ai_response.suggestions,
            model_used=ai_response.model_used,
            tokens_used=ai_response.tokens_used,
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error generating recommendations: {e}")
        raise HTTPException(status_code=500, detail=f"Recommendation generation failed: {str(e)}")


@router.post("/analyze-climate", response_model=GeminiChatResponse)
async def analyze_climate_trends(
    request: GeminiChatRequest,
    gemini: GeminiAIService = Depends(get_gemini_service),
    nasa_aggregator: NASADataAggregator = Depends(get_nasa_aggregator)
) -> GeminiChatResponse:
    """
    Get AI analysis of climate trends and patterns
    """
    try:
        if not request.location:
            raise HTTPException(status_code=400, detail="Location is required for climate analysis")
        
        # Fetch comprehensive climate data (longer time range)
        # For now, use regular weather data - climate summary can be added later
        climate_data = await nasa_aggregator.get_comprehensive_weather_data(
            lat=request.location.latitude,
            lon=request.location.longitude,
            start_date=request.date_range.start_date if request.date_range else None,
            end_date=request.date_range.end_date if request.date_range else None
        )
        
        location_dict = {
            "latitude": request.location.latitude,
            "longitude": request.location.longitude
        }
        
        # Generate climate analysis
        ai_response = await gemini.analyze_climate_trends(
            request.message,
            climate_data,
            location_dict
        )
        
        return GeminiChatResponse(
            conversation_id=request.conversation_id or str(uuid4()),
            response=ai_response.content,
            confidence=ai_response.confidence,
            sources=ai_response.sources,
            suggestions=ai_response.suggestions,
            model_used=ai_response.model_used,
            tokens_used=ai_response.tokens_used,
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error analyzing climate trends: {e}")
        raise HTTPException(status_code=500, detail=f"Climate analysis failed: {str(e)}")


@router.get("/conversations/{conversation_id}/history")
async def get_conversation_history(conversation_id: str) -> Dict[str, Any]:
    """
    Get conversation history for a specific conversation
    """
    try:
        context = active_conversations.get(conversation_id)
        if not context:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return {
            "conversation_id": conversation_id,
            "messages": [
                {
                    "id": msg.id,
                    "content": msg.content,
                    "sender": msg.sender,
                    "timestamp": msg.timestamp.isoformat()
                }
                for msg in context.conversation_history
            ],
            "location": context.location,
            "message_count": len(context.conversation_history)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving conversation history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve conversation history")


@router.delete("/conversations/{conversation_id}")
async def clear_conversation(conversation_id: str) -> Dict[str, str]:
    """
    Clear a conversation and its history
    """
    try:
        if conversation_id in active_conversations:
            del active_conversations[conversation_id]
            return {"message": f"Conversation {conversation_id} cleared successfully"}
        else:
            raise HTTPException(status_code=404, detail="Conversation not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error clearing conversation: {e}")
        raise HTTPException(status_code=500, detail="Failed to clear conversation")


@router.get("/conversations")
async def list_active_conversations() -> Dict[str, Any]:
    """
    List all active conversations
    """
    try:
        conversations = []
        for conv_id, context in active_conversations.items():
            last_message = None
            if context.conversation_history:
                last_msg = context.conversation_history[-1]
                last_message = {
                    "content": last_msg.content[:100] + "..." if len(last_msg.content) > 100 else last_msg.content,
                    "timestamp": last_msg.timestamp.isoformat(),
                    "sender": last_msg.sender
                }
            
            conversations.append({
                "conversation_id": conv_id,
                "message_count": len(context.conversation_history),
                "location": context.location,
                "last_message": last_message
            })
        
        return {
            "active_conversations": conversations,
            "total_count": len(conversations)
        }
        
    except Exception as e:
        logger.error(f"Error listing conversations: {e}")
        raise HTTPException(status_code=500, detail="Failed to list conversations")


@router.get("/health")
async def gemini_health_check() -> Dict[str, Any]:
    """
    Check Gemini AI service health
    """
    try:
        gemini = get_gemini_service()
        is_healthy = await gemini.health_check()
        
        return {
            "service": "Gemini AI",
            "status": "healthy" if is_healthy else "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "model": gemini.model if is_healthy else None,
            "api_configured": bool(gemini.api_key)
        }
        
    except Exception as e:
        logger.error(f"Gemini health check failed: {e}")
        return {
            "service": "Gemini AI",
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@router.post("/test-connection")
async def test_gemini_connection(
    gemini: GeminiAIService = Depends(get_gemini_service)
) -> Dict[str, Any]:
    """
    Test Gemini AI connection with a simple query
    """
    try:
        test_response = await gemini.continue_conversation(
            "Hello, please respond with a brief weather-related greeting.",
            ConversationContext()
        )
        
        return {
            "status": "success",
            "response": test_response.content,
            "confidence": test_response.confidence,
            "model_used": test_response.model_used,
            "tokens_used": test_response.tokens_used,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Gemini connection test failed: {e}")
        raise HTTPException(status_code=503, detail=f"Connection test failed: {str(e)}")


# Services will be initialized by the main app startup event
@
router.post("/gemini-chat")
async def chat_with_gemini(
    request: GeminiChatRequest,
    gemini: GeminiAIService = Depends(get_gemini_service)
):
    """
    Chat with Gemini AI about weather and climate data
    """
    try:
        # Create conversation context
        context = ConversationContext(
            location=request.location.dict() if request.location else None,
            weather_data=request.context,
            conversation_history=request.conversation_history or []
        )
        
        # Generate AI response
        logger.info(f"Processing Gemini chat request: {request.query[:100]}...")
        response = await gemini.generate_response(
            query=request.query,
            context=context
        )
        
        # Create chat message
        chat_message = ChatMessage(
            id=str(uuid4()),
            content=response.content,
            sender="assistant",
            timestamp=datetime.utcnow(),
            metadata={
                "model": response.model_used,
                "tokens_used": response.tokens_used,
                "confidence": response.confidence
            }
        )
        
        # Build response
        chat_response = GeminiChatResponse(
            success=True,
            message=response.content,
            chat_message=chat_message,
            metadata={
                "model_used": response.model_used,
                "tokens_used": response.tokens_used,
                "confidence": response.confidence,
                "sources": response.sources,
                "suggestions": response.suggestions,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
        return chat_response
        
    except Exception as e:
        logger.error(f"Error in Gemini chat: {e}")
        raise HTTPException(status_code=500, detail=f"Chat service error: {str(e)}")


@router.get("/chat/health")
async def chat_health_check(
    gemini: GeminiAIService = Depends(get_gemini_service)
):
    """
    Check the health of the Gemini AI chat service
    """
    try:
        # Test connection
        is_healthy = await gemini.test_connection()
        
        return {
            "service": "gemini_chat",
            "status": "healthy" if is_healthy else "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "model": gemini.model,
            "configured": True
        }
        
    except Exception as e:
        logger.error(f"Chat health check failed: {e}")
        return {
            "service": "gemini_chat",
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
            "configured": False
        }