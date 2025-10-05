"""
Simple error handling middleware for FastAPI
"""
import traceback
import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Simple middleware to handle unhandled exceptions"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        # Generate request ID for tracking
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        try:
            response = await call_next(request)
            return response
            
        except HTTPException as e:
            # Handle HTTP exceptions (expected errors)
            return JSONResponse(
                status_code=e.status_code,
                content={
                    "success": False,
                    "error": {
                        "type": "HTTPException",
                        "message": e.detail,
                        "status_code": e.status_code,
                        "request_id": request_id
                    },
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            
        except Exception as e:
            # Handle unexpected errors
            print(f"Unexpected error: {str(e)}")
            print(traceback.format_exc())
            
            # Return user-friendly error response
            return JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "error": {
                        "type": "InternalServerError",
                        "message": "An unexpected error occurred. Please try again later.",
                        "request_id": request_id
                    },
                    "timestamp": datetime.utcnow().isoformat()
                }
            )