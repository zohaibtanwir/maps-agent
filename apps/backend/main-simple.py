#!/usr/bin/env python3

"""
Maps Chatbot Webapp - Simple Backend for Testing
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, List
import json
import uvicorn

# Initialize FastAPI app
app = FastAPI(
    title="Maps Chatbot API",
    description="A conversational maps assistant API",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple connection manager for WebSocket
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

manager = ConnectionManager()

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Maps Chatbot API is running", "status": "ok"}

@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "service": "Maps Chatbot API",
        "version": "1.0.0"
    }

@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for chat communication"""
    await manager.connect(websocket)
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)

            # Simple echo response for testing
            response = {
                "type": "message",
                "content": f"Echo: {message_data.get('content', 'No content')}",
                "timestamp": "2024-01-01T00:00:00Z",
                "message_id": "test-123"
            }

            # Send response back to client
            await manager.send_personal_message(json.dumps(response), websocket)

    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    uvicorn.run("main-simple:app", host="0.0.0.0", port=8000, reload=True)