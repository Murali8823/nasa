#!/usr/bin/env python3
"""
Simple NASA API Test Script
Tests the NASA POWER API connection with your API key
"""

import asyncio
import httpx
import os
from datetime import datetime, date, timedelta

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

async def test_nasa_power_api():
    """Test NASA POWER API connection"""
    
    # Get API key from environment
    api_key = os.getenv('NASA_API_KEY')
    
    print("🚀 NASA Earth Dashboard API Test")
    print("=" * 50)
    
    if not api_key or api_key == 'DEMO_KEY':
        print("❌ NASA API key not configured!")
        print("Please set NASA_API_KEY in your .env file")
        return False
    
    print(f"✅ NASA API Key: {api_key[:8]}...")
    
    # Test parameters
    latitude = 40.7128  # New York City
    longitude = -74.0060
    end_date = date.today() - timedelta(days=1)  # Yesterday
    start_date = end_date - timedelta(days=7)    # 7 days ago
    
    print(f"📍 Test Location: New York City ({latitude}, {longitude})")
    print(f"📅 Date Range: {start_date} to {end_date}")
    
    # NASA POWER API endpoint
    base_url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start": start_date.strftime("%Y%m%d"),
        "end": end_date.strftime("%Y%m%d"),
        "community": "RE",  # Renewable Energy community
        "parameters": "T2M,PRECTOTCORR,WS10M",  # Temperature, Precipitation, Wind Speed
        "format": "JSON",
        "header": "true",
        "time-standard": "LST"
    }
    
    headers = {
        "X-API-Key": api_key,
        "User-Agent": "NASA-Earth-Dashboard/1.0"
    }
    
    print("\n🛰️ Testing NASA POWER API...")
    print("-" * 30)
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            print("📡 Sending request to NASA POWER API...")
            
            response = await client.get(
                base_url,
                params=params,
                headers=headers
            )
            
            print(f"📊 Response Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                print("✅ NASA API Connection Successful!")
                print(f"📈 Retrieved data for parameters: {list(data.get('properties', {}).get('parameter', {}).keys())}")
                
                # Show sample data
                parameters = data.get('properties', {}).get('parameter', {})
                for param_name, param_data in parameters.items():
                    if isinstance(param_data, dict) and param_data:
                        sample_date = list(param_data.keys())[0]
                        sample_value = param_data[sample_date]
                        print(f"   • {param_name}: {sample_date} = {sample_value}")
                
                return True
                
            elif response.status_code == 400:
                print("❌ Bad Request - Check your parameters")
                print(f"Response: {response.text}")
                return False
                
            elif response.status_code == 401:
                print("❌ Unauthorized - Check your API key")
                print("Make sure your NASA API key is valid")
                return False
                
            elif response.status_code == 429:
                print("❌ Rate Limited - Too many requests")
                print("Wait a moment and try again")
                return False
                
            else:
                print(f"❌ API Error: {response.status_code}")
                print(f"Response: {response.text}")
                return False
                
    except httpx.TimeoutException:
        print("❌ Request timed out")
        print("Check your internet connection")
        return False
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

async def main():
    """Main test function"""
    success = await test_nasa_power_api()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 NASA API is working perfectly!")
        print("\n✅ Next steps:")
        print("1. Get a Gemini API key from https://makersuite.google.com/")
        print("2. Add it to your .env file as GEMINI_API_KEY")
        print("3. Start your backend: uvicorn main:app --reload")
        print("4. Start your frontend: npm run dev")
    else:
        print("❌ NASA API test failed")
        print("\n🔧 Troubleshooting:")
        print("1. Check if your API key is correct")
        print("2. Make sure you have internet connection")
        print("3. Try again in a few minutes")

if __name__ == "__main__":
    asyncio.run(main())