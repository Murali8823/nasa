# NASA Earth Dashboard Services

from .nasa_auth import NASAEarthdataAuth, AuthToken, NASAAPIBase
from .nasa_power_api import NASAPowerAPIService
from .nasa_ges_disc import NASAGESDiscService
from .nasa_data_aggregator import NASADataAggregator

# Try to import Gemini service, but don't fail if there are issues
try:
    from .gemini_ai_service import GeminiAIService, GeminiResponse, ConversationContext
    _gemini_available = True
except ImportError as e:
    import logging
    logging.getLogger(__name__).warning(f"Gemini AI service not available: {e}")
    _gemini_available = False

__all__ = [
    "NASAEarthdataAuth",
    "AuthToken", 
    "NASAAPIBase",
    "NASAPowerAPIService",
    "NASAGESDiscService",
    "NASADataAggregator"
]

if _gemini_available:
    __all__.extend(["GeminiAIService", "GeminiResponse", "ConversationContext"])