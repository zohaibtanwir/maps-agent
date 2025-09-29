#!/usr/bin/env python3
"""Test only the Directions API which might be working"""

import googlemaps
import os
from dotenv import load_dotenv

load_dotenv()

def test_directions_api():
    api_key = os.getenv('GOOGLE_MAPS_API_KEY')
    if not api_key:
        print("❌ No Google Maps API key found")
        return False

    print(f"🔑 API Key: {api_key[:10]}...")

    try:
        gmaps = googlemaps.Client(key=api_key)
        print("✅ Google Maps client initialized")

        # Test Directions API only
        print("\n🧪 Testing Directions API")
        result = gmaps.directions(
            origin="Times Square, New York",
            destination="Central Park, New York",
            mode="driving"
        )

        if result:
            route = result[0]
            leg = route['legs'][0]
            print(f"✅ Directions API working!")
            print(f"   📍 From: {leg['start_address']}")
            print(f"   📍 To: {leg['end_address']}")
            print(f"   ⏱️ Duration: {leg['duration']['text']}")
            print(f"   📏 Distance: {leg['distance']['text']}")
            return True
        else:
            print("❌ Directions API returned no results")
            return False

    except Exception as e:
        print(f"❌ Directions API Error: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Directions API Only")
    print("=" * 40)
    success = test_directions_api()
    print("=" * 40)
    if success:
        print("🎉 Directions API is working!")
    else:
        print("💥 Directions API failed")