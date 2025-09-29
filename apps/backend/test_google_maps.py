#!/usr/bin/env python3
"""Test Google Maps API integration"""

import googlemaps
import os
from dotenv import load_dotenv

load_dotenv()

def test_google_maps_api():
    api_key = os.getenv('GOOGLE_MAPS_API_KEY')
    if not api_key:
        print("❌ No Google Maps API key found")
        return False

    print(f"🔑 API Key: {api_key[:10]}...")

    try:
        gmaps = googlemaps.Client(key=api_key)
        print("✅ Google Maps client initialized")

        # Test 1: Geocoding
        print("\n🧪 Test 1: Geocoding")
        result = gmaps.geocode("New York City")
        if result:
            print(f"✅ Geocoding successful: {result[0]['formatted_address']}")
        else:
            print("❌ Geocoding failed")

        # Test 2: Find Place (Text Search)
        print("\n🧪 Test 2: Find Place")
        result = gmaps.find_place(
            input="coffee shops in New York",
            input_type="textquery",
            fields=["name", "formatted_address", "rating", "types"]
        )
        print(f"📊 Find Place Result: {result}")

        if result.get('candidates'):
            print(f"✅ Find Place successful: Found {len(result['candidates'])} places")
            for place in result['candidates'][:3]:
                print(f"   📍 {place.get('name', 'Unknown')} - {place.get('formatted_address', 'No address')}")
        else:
            print("❌ Find Place returned no results")

        # Test 3: Places Nearby (requires coordinates)
        print("\n🧪 Test 3: Places Nearby")
        # Get NYC coordinates first
        nyc_result = gmaps.geocode("New York City")
        if nyc_result:
            location = nyc_result[0]['geometry']['location']
            print(f"📍 NYC coordinates: {location}")

            nearby_result = gmaps.places_nearby(
                location=location,
                radius=5000,
                keyword="coffee"
            )
            print(f"📊 Places Nearby Result: {nearby_result}")

            if nearby_result.get('results'):
                print(f"✅ Places Nearby successful: Found {len(nearby_result['results'])} places")
                for place in nearby_result['results'][:3]:
                    print(f"   📍 {place.get('name', 'Unknown')} - {place.get('vicinity', 'No address')}")
            else:
                print("❌ Places Nearby returned no results")

        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 Testing Google Maps API Integration")
    print("=" * 50)
    success = test_google_maps_api()
    print("=" * 50)
    if success:
        print("🎉 Google Maps API tests completed")
    else:
        print("💥 Google Maps API tests failed")