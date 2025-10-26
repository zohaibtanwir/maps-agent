#!/usr/bin/env python3
"""Test script to try multiple queries"""

import asyncio
import json
import websockets
from datetime import datetime

async def send_query(query_text):
    uri = "ws://localhost:8000/ws/chat"

    try:
        async with websockets.connect(uri) as websocket:
            # Receive welcome message
            welcome = await asyncio.wait_for(websocket.recv(), timeout=5.0)

            # Send query
            message = {
                "type": "message",
                "content": query_text,
                "timestamp": datetime.now().isoformat(),
                "location": {"lat": 40.7580, "lng": -73.9855}
            }
            await websocket.send(json.dumps(message))

            # Get response
            response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
            response_data = json.loads(response)

            return response_data.get('content', str(response_data))

    except Exception as e:
        return f"Error: {e}"

async def main():
    queries = [
        "show me all the chinese restaurants near Times Square, NYC",
        "find Italian restaurants",
        "directions from Times Square to Central Park",
        "help"
    ]

    print("🧪 Testing Multiple Queries")
    print("=" * 80)

    for i, query in enumerate(queries, 1):
        print(f"\n{i}. Query: \"{query}\"")
        print("-" * 80)
        response = await send_query(query)
        print(response)
        print("=" * 80)
        await asyncio.sleep(1)  # Brief pause between queries

if __name__ == "__main__":
    asyncio.run(main())
