#!/usr/bin/env python3
"""
API Setup and Testing Script for NASA Earth Dashboard
This script helps you configure and test your API connections safely.
"""

import os
import asyncio
import httpx
from datetime import datetime, date, timedelta
from app.config import get_settings
from app.services.nasa_power_api import NASAPowerAPIService
from app.services.gemini_ai_service import GeminiAIService

class APISetupHelper:
    def __init__(self):
        self.settings = get_settings()
        
    def check_environment_setup(self):
        """Check if all required environment variables are set"""
        print("🔍 Checking Environment Configuration...")
        print("-" * 50)
        
        required_vars = {
            'NASA_API_KEY': self.settings.nasa_api_key,
            'GEMINI_API_KEY': self.settings.gemini_api_key,
        }
        
        missing_vars = []
        for var_name, var_value in required_vars.items():
            if not var_value or var_value in ['your_api_key_here', 'DEMO_KEY']:
                print(f"❌ {var_name}: Not configured")
                missing_vars.append(var_name)
            else:
                # Show only first 8 characters for security
                masked_value = var_value[:8] + "..." if len(var_value) > 8 else "***"
                print(f"✅ {var_name}: {masked_value}")
        
        if missing_vars:
            print(f"\n⚠️  Missing API keys: {', '.join(missing_vars)}")
            print("\n📝 To fix this:")
            print("1. Edit backend/.env file")
            print("2. Replace placeholder values with your actual API keys")
            print("3. Run this script again")
            return False
        
        print("\n✅ All environment variables are configured!")
        return True
    
    async def test_nasa_api(self):
        """Test NASA POWER API connection"""
        print("\n🛰️  Testing NASA POWER API...")
        print("-" * 50)
        
        try:
            # Test with a simple location (New York City)
            nasa_service = NASAPowerAPIService()
            
            # Use recent dates for testing
            end_date = date.today() - timedelta(days=1)  # Yesterday
            start_date = end_date - timedelta(days=7)    # 7 days ago
            
            print(f"📍 Testing location: New York City (40.7128, -74.0060)")
            print(f"📅 Date range: {start_date} to {end_date}")
            
            # Test the API call
            result = await nasa_service.get_weather_data(
                latitude=40.7128,
                longitude=-74.0060,
                start_date=start_date,
                end_date=end_date,
                parameters=["T2M", "PRECTOTCORR"]  # Temperature and Precipitation
            )
            
            if result:
                print("✅ NASA API connection successful!")
                print(f"📊 Retrieved data for {len(result)} parameters")
                
                # Show sample data
                for param_name, param_data in result.items():
                    if hasattr(param_data, 'data') and param_data.data:
                        sample_point = param_data.data[0]
                        print(f"   • {param_name}: {len(param_data.data)} data points")
                        print(f"     Sample: {sample_point.timestamp} = {getattr(sample_point, param_name.lower(), 'N/A')}")
                
                return True
            else:
                print("❌ NASA API returned no data")
                return False
                
        except Exception as e:
            print(f"❌ NASA API test failed: {str(e)}")
            print("\n🔧 Troubleshooting:")
            print("1. Check if your NASA API key is valid")
            print("2. Visit https://api.nasa.gov/ to get a free API key")
            print("3. Ensure your API key has access to POWER API")
            return False
    
    async def test_gemini_api(self):
        """Test Google Gemini AI API connection"""
        print("\n🤖 Testing Google Gemini AI API...")
        print("-" * 50)
        
        try:
            gemini_service = GeminiAIService()
            
            # Test with a simple weather query
            test_query = "What can you tell me about weather data analysis?"
            test_context = {
                "location": "New York City",
                "temperature": "20°C",
                "conditions": "Clear skies"
            }
            
            print(f"💬 Test query: {test_query}")
            
            response = await gemini_service.generate_weather_insights(
                query=test_query,
                weather_context=test_context,
                location_info={"name": "New York City", "latitude": 40.7128, "longitude": -74.0060}
            )
            
            if response and len(response) > 10:  # Basic response validation
                print("✅ Gemini AI connection successful!")
                print(f"📝 Response preview: {response[:100]}...")
                return True
            else:
                print("❌ Gemini AI returned empty or invalid response")
                return False
                
        except Exception as e:
            print(f"❌ Gemini AI test failed: {str(e)}")
            print("\n🔧 Troubleshooting:")
            print("1. Check if your Gemini API key is valid")
            print("2. Visit https://makersuite.google.com/ to get an API key")
            print("3. Ensure the Gemini API is enabled in your Google Cloud project")
            return False
    
    def show_next_steps(self, nasa_success: bool, gemini_success: bool):
        """Show next steps based on test results"""
        print("\n" + "="*60)
        print("🎯 SETUP SUMMARY")
        print("="*60)
        
        if nasa_success and gemini_success:
            print("🎉 All APIs are working correctly!")
            print("\n✅ You can now:")
            print("1. Start the backend server: uvicorn main:app --reload")
            print("2. Start the frontend: npm run dev")
            print("3. Open http://localhost:3000 in your browser")
            
        elif nasa_success and not gemini_success:
            print("⚠️  NASA API works, but Gemini AI needs attention")
            print("\n📋 To fix Gemini AI:")
            print("1. Get a Gemini API key from https://makersuite.google.com/")
            print("2. Update GEMINI_API_KEY in backend/.env")
            print("3. Run this script again")
            
        elif not nasa_success and gemini_success:
            print("⚠️  Gemini AI works, but NASA API needs attention")
            print("\n📋 To fix NASA API:")
            print("1. Get a NASA API key from https://api.nasa.gov/")
            print("2. Update NASA_API_KEY in backend/.env")
            print("3. Run this script again")
            
        else:
            print("❌ Both APIs need configuration")
            print("\n📋 Required steps:")
            print("1. Get NASA API key: https://api.nasa.gov/")
            print("2. Get Gemini API key: https://makersuite.google.com/")
            print("3. Update both keys in backend/.env")
            print("4. Run this script again")
        
        print(f"\n📁 Configuration file: backend/.env")
        print("🔒 Keep your API keys secure and never commit them to version control!")

async def main():
    """Main setup function"""
    print("🚀 NASA Earth Dashboard API Setup")
    print("="*60)
    
    helper = APISetupHelper()
    
    # Step 1: Check environment
    env_ok = helper.check_environment_setup()
    
    if not env_ok:
        return
    
    # Step 2: Test APIs
    nasa_success = await helper.test_nasa_api()
    gemini_success = await helper.test_gemini_api()
    
    # Step 3: Show results and next steps
    helper.show_next_steps(nasa_success, gemini_success)

if __name__ == "__main__":
    asyncio.run(main())