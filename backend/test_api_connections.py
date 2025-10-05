#!/usr/bin/env python3
"""
Test script for NASA and Gemini API connections
Run this script to verify that your API keys are working correctly.
"""

import asyncio
import os
import sys
from datetime import date, datetime, timedelta

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.config import get_settings
from app.services.nasa_power_api import NASAPowerAPIService
from app.services.gemini_ai_service import GeminiAIService, ConversationContext


async def test_nasa_api():
    """Test NASA POWER API connection and data retrieval"""
    print("🛰️ Testing NASA POWER API...")
    
    settings = get_settings()
    
    if not settings.nasa_api_configured:
        print("❌ NASA API key not configured")
        print("   Please set NASA_API_KEY environment variable")
        return False
    
    try:
        # Initialize service
        nasa_service = NASAPowerAPIService(api_key=settings.nasa_api_key)
        
        # Test connection
        print("   Testing connection...")
        connected = await nasa_service.test_connection()
        
        if not connected:
            print("❌ NASA API connection failed")
            return False
        
        print("✅ NASA API connection successful")
        
        # Test data retrieval
        print("   Testing data retrieval...")
        end_date = date.today()
        start_date = end_date - timedelta(days=7)
        
        weather_data = await nasa_service.get_weather_data(
            latitude=40.7128,  # New York City
            longitude=-74.0060,
            start_date=start_date,
            end_date=end_date,
            parameters=["temperature", "precipitation", "wind_speed"]
        )
        
        if weather_data:
            print(f"✅ Successfully retrieved data for {len(weather_data)} parameters")
            for param, data in weather_data.items():
                print(f"   - {param}: {len(data.data)} data points")
        else:
            print("⚠️ No data retrieved")
        
        await nasa_service.close()
        return True
        
    except Exception as e:
        print(f"❌ NASA API test failed: {e}")
        return False


async def test_gemini_api():
    """Test Gemini AI API connection and response generation"""
    print("🤖 Testing Gemini AI API...")
    
    settings = get_settings()
    
    if not settings.gemini_configured:
        print("❌ Gemini API key not configured")
        print("   Please set GEMINI_API_KEY environment variable")
        return False
    
    try:
        # Initialize service
        gemini_service = GeminiAIService(
            api_key=settings.gemini_api_key or settings.google_gemini_api_key
        )
        
        # Test connection
        print("   Testing connection...")
        connected = await gemini_service.test_connection()
        
        if not connected:
            print("❌ Gemini API connection failed")
            return False
        
        print("✅ Gemini API connection successful")
        
        # Test response generation
        print("   Testing response generation...")
        context = ConversationContext(
            location={"latitude": 40.7128, "longitude": -74.0060}
        )
        
        response = await gemini_service.generate_response(
            query="What's the weather like today?",
            context=context
        )
        
        if response and response.content:
            print("✅ Successfully generated AI response")
            print(f"   Response length: {len(response.content)} characters")
            print(f"   Tokens used: {response.tokens_used}")
            print(f"   Model: {response.model_used}")
        else:
            print("⚠️ Empty response generated")
        
        await gemini_service.close()
        return True
        
    except Exception as e:
        print(f"❌ Gemini API test failed: {e}")
        return False


async def main():
    """Run all API connection tests"""
    print("🚀 NASA Earth Dashboard API Connection Tests")
    print("=" * 50)
    
    # Load environment variables
    settings = get_settings()
    print(f"Environment: {settings.environment}")
    print(f"NASA API configured: {settings.nasa_api_configured}")
    print(f"Gemini API configured: {settings.gemini_configured}")
    print()
    
    # Test NASA API
    nasa_success = await test_nasa_api()
    print()
    
    # Test Gemini API
    gemini_success = await test_gemini_api()
    print()
    
    # Summary
    print("📊 Test Results Summary:")
    print(f"   NASA POWER API: {'✅ PASS' if nasa_success else '❌ FAIL'}")
    print(f"   Gemini AI API: {'✅ PASS' if gemini_success else '❌ FAIL'}")
    
    if nasa_success and gemini_success:
        print("\n🎉 All API connections are working correctly!")
        print("   You can now start the FastAPI server with: uvicorn main:app --reload")
    else:
        print("\n⚠️ Some API connections failed.")
        print("   Please check your API keys and network connection.")
        
        if not nasa_success:
            print("   - Get NASA API key from: https://api.nasa.gov/")
        if not gemini_success:
            print("   - Get Gemini API key from: https://makersuite.google.com/")


if __name__ == "__main__":
    # Check if .env file exists
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    if not os.path.exists(env_file):
        print("⚠️ No .env file found!")
        print("   Please create a .env file with your API keys:")
        print("   NASA_API_KEY=your_nasa_api_key_here")
        print("   GEMINI_API_KEY=your_gemini_api_key_here")
        sys.exit(1)
    
    asyncio.run(main())