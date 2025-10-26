#!/usr/bin/env python3
"""Test script to interact with the Maps Chatbot WebSocket"""

import asyncio
import json
import websockets
from datetime import datetime

async def test_chat():
    uri = "ws://localhost:8000/ws/chat"

    print("🔗 Connecting to WebSocket at", uri)

    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Connected successfully!")

            # Test query
            test_query = "show me all the chinese restaurants near Times Square, NYC"

            # Create message
            message = {
                "type": "message",
                "content": test_query,
                "timestamp": datetime.now().isoformat(),
                "location": {
                    "lat": 40.7580,  # Times Square coordinates
                    "lng": -73.9855
                }
            }

            # First receive welcome message
            try:
                welcome = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                welcome_data = json.loads(welcome)
                print(f"📨 Welcome message: {welcome_data.get('content', '')}")
            except asyncio.TimeoutError:
                print("⏱️ Welcome message timeout")

            print(f"\n📤 Sending query: '{test_query}'")
            await websocket.send(json.dumps(message))

            print("⏳ Waiting for response...")

            # Wait for response (with timeout)
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                response_data = json.loads(response)

                print("\n📥 Response received:")
                print("=" * 60)
                print(response_data.get('content', response_data))
                print("=" * 60)

                return response_data

            except asyncio.TimeoutError:
                print("⏱️ Response timeout (10 seconds)")
                return None

    except Exception as e:
        print(f"❌ Error: {e}")
        return None

if __name__ == "__main__":
    print("🧪 Maps Chatbot WebSocket Test")
    print("=" * 60)
    result = asyncio.run(test_chat())

    if result:
        print("\n✅ Test completed successfully!")
    else:
        print("\n❌ Test failed")
