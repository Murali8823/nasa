"""
Simple logging utilities for NASA Earth Dashboard
"""
import logging
from datetime import datetime
from typing import Optional, Dict, Any

# Configure basic logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger('nasa_dashboard')

def log_api_call(service: str, endpoint: str, params: dict, response_status: int, 
                execution_time: float, error: Optional[str] = None):
    """Log external API calls"""
    logger.info(
        f"API call to {service} - {endpoint} - Status: {response_status} - Time: {execution_time:.2f}s"
    )
    if error:
        logger.error(f"API call error: {error}")

def log_execution_time(operation_name: str):
    """Simple context manager for logging execution time"""
    class ExecutionTimer:
        def __init__(self, name):
            self.name = name
            self.start_time = None
            
        def __enter__(self):
            self.start_time = datetime.utcnow()
            return self
            
        def __exit__(self, exc_type, exc_val, exc_tb):
            if self.start_time:
                duration = (datetime.utcnow() - self.start_time).total_seconds()
                logger.info(f"Operation '{self.name}' completed in {duration:.2f}s")
    
    return ExecutionTimer(operation_name)