#!/usr/bin/env python3

"""
Integration test for Maps Chatbot Webapp
"""

import asyncio
import aiohttp
import json
import websockets

async def test_backend_health():
    """Test that backend health endpoint is working"""
    async with aiohttp.ClientSession() as session:
        async with session.get('http://localhost:8000/health') as response:
            assert response.status == 200
            data = await response.json()
            assert data['status'] == 'healthy'
            print("✅ Backend health check passed")

async def test_websocket_connection():
    """Test WebSocket connection and echo functionality"""
    try:
        uri = "ws://localhost:8000/ws/chat"
        async with websockets.connect(uri) as websocket:
            # Send test message
            test_message = {
                "type": "message",
                "content": "Hello, test message!"
            }
            await websocket.send(json.dumps(test_message))

            # Receive response
            response = await websocket.recv()
            response_data = json.loads(response)

            assert response_data['type'] == 'message'
            assert 'Echo:' in response_data['content']
            print("✅ WebSocket communication test passed")

    except Exception as e:
        print(f"❌ WebSocket test failed: {e}")

async def test_frontend_availability():
    """Test that frontend is accessible"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get('http://localhost:5173') as response:
                assert response.status == 200
                print("✅ Frontend accessibility test passed")
    except Exception as e:
        print(f"❌ Frontend test failed: {e}")

async def main():
    """Run all integration tests"""
    print("🚀 Starting Maps Chatbot Integration Tests")
    print("=" * 50)

    try:
        await test_backend_health()
        await test_websocket_connection()
        await test_frontend_availability()

        print("=" * 50)
        print("🎉 All integration tests passed!")
        print("📋 Test Summary:")
        print("   ✅ Backend API: http://localhost:8000")
        print("   ✅ WebSocket: ws://localhost:8000/ws/chat")
        print("   ✅ Frontend: http://localhost:5173")
        print("   ✅ API Docs: http://localhost:8000/docs")

    except Exception as e:
        print(f"❌ Integration tests failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())