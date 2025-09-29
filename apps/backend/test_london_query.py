#!/usr/bin/env python3
"""Test the specific London query that's giving mock results"""

import googlemaps
import os
from dotenv import load_dotenv

load_dotenv()

def test_london_query():
    api_key = os.getenv('GOOGLE_MAPS_API_KEY')
    if not api_key:
        print("❌ No Google Maps API key found")
        return False

    print(f"🔑 API Key: {api_key[:10]}...")

    try:
        gmaps = googlemaps.Client(key=api_key)
        print("✅ Google Maps client initialized")

        # Test the exact query: thai restaurants near Folgate Street, London
        print("\n🧪 Testing: Thai restaurants near Folgate Street, London")

        # First try find_place (what our app uses when location is specified)
        print("\n1️⃣ Testing find_place method:")
        result = gmaps.find_place(
            input="thai restaurants near Folgate Street, London",
            input_type="textquery",
            fields=["name", "formatted_address", "rating", "price_level", "types", "geometry"]
        )
        print(f"📊 Find Place Result: {result}")

        # Also try places_nearby with geocoding
        print("\n2️⃣ Testing places_nearby method:")

        # First geocode Folgate Street, London
        geocode_result = gmaps.geocode("Folgate Street, London")
        if geocode_result:
            location = geocode_result[0]['geometry']['location']
            print(f"📍 Folgate Street coordinates: {location}")

            nearby_result = gmaps.places_nearby(
                location=location,
                radius=1000,  # 1km radius
                keyword="thai restaurants"
            )
            print(f"📊 Places Nearby Result: {nearby_result}")

            if nearby_result.get('results'):
                print(f"✅ Found {len(nearby_result['results'])} places")
                for i, place in enumerate(nearby_result['results'][:3]):
                    print(f"   {i+1}. {place.get('name', 'Unknown')} - {place.get('vicinity', 'No address')}")
            else:
                print("❌ No results from places_nearby")
        else:
            print("❌ Could not geocode Folgate Street, London")

        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 Testing London Thai Restaurant Query")
    print("=" * 50)
    success = test_london_query()
    print("=" * 50)
    if success:
        print("🎉 London query test completed")
    else:
        print("💥 London query test failed")