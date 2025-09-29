"""
WebSocket API for the Maps Chatbot.
Handles real-time chat communication with message queuing and session management.
"""

import json
import asyncio
import time
from typing import Dict, Any, Optional, Set
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.websockets import WebSocketState

from core.logging import get_logger
from core.exceptions import ValidationError, DatabaseError
from services.chat import chat_service
from models.requests import ChatMessageRequest


logger = get_logger(__name__)

router = APIRouter()


class ConnectionManager:
    """
    WebSocket connection manager.
    Manages active connections, message broadcasting, and connection lifecycle.
    """

    def __init__(self):
        """Initialize connection manager."""
        self.active_connections: Dict[str, WebSocket] = {}
        self.connection_sessions: Dict[str, str] = {}  # connection_id -> session_id
        self.session_connections: Dict[str, Set[str]] = {}  # session_id -> set of connection_ids

    async def connect(self, websocket: WebSocket, connection_id: str) -> None:
        """
        Accept a new WebSocket connection.

        Args:
            websocket: WebSocket connection
            connection_id: Unique connection identifier
        """
        await websocket.accept()
        self.active_connections[connection_id] = websocket

        logger.info(
            "WebSocket connection established",
            connection_id=connection_id,
            total_connections=len(self.active_connections)
        )

    def disconnect(self, connection_id: str) -> None:
        """
        Disconnect a WebSocket connection.

        Args:
            connection_id: Connection identifier
        """
        # Remove from active connections
        if connection_id in self.active_connections:
            del self.active_connections[connection_id]

        # Clean up session associations
        if connection_id in self.connection_sessions:
            session_id = self.connection_sessions[connection_id]
            del self.connection_sessions[connection_id]

            # Remove from session connections
            if session_id in self.session_connections:
                self.session_connections[session_id].discard(connection_id)
                if not self.session_connections[session_id]:
                    del self.session_connections[session_id]

        logger.info(
            "WebSocket connection closed",
            connection_id=connection_id,
            total_connections=len(self.active_connections)
        )

    def associate_session(self, connection_id: str, session_id: str) -> None:
        """
        Associate a connection with a chat session.

        Args:
            connection_id: Connection identifier
            session_id: Chat session identifier
        """
        self.connection_sessions[connection_id] = session_id

        if session_id not in self.session_connections:
            self.session_connections[session_id] = set()
        self.session_connections[session_id].add(connection_id)

        logger.debug(
            "Connection associated with session",
            connection_id=connection_id,
            session_id=session_id
        )

    async def send_personal_message(self, connection_id: str, message: Dict[str, Any]) -> bool:
        """
        Send a message to a specific connection.

        Args:
            connection_id: Target connection ID
            message: Message to send

        Returns:
            True if message was sent successfully, False otherwise
        """
        if connection_id not in self.active_connections:
            logger.warning("Attempted to send message to non-existent connection", connection_id=connection_id)
            return False

        websocket = self.active_connections[connection_id]

        try:
            await websocket.send_text(json.dumps(message))
            return True
        except Exception as e:
            logger.error(
                "Failed to send message to connection",
                connection_id=connection_id,
                error=str(e)
            )
            # Clean up disconnected connection
            self.disconnect(connection_id)
            return False

    async def broadcast_to_session(self, session_id: str, message: Dict[str, Any]) -> int:
        """
        Broadcast a message to all connections in a session.

        Args:
            session_id: Session ID
            message: Message to broadcast

        Returns:
            Number of connections the message was sent to
        """
        if session_id not in self.session_connections:
            return 0

        sent_count = 0
        connections_to_remove = []

        for connection_id in self.session_connections[session_id].copy():
            if await self.send_personal_message(connection_id, message):
                sent_count += 1
            else:
                connections_to_remove.append(connection_id)

        # Clean up failed connections
        for connection_id in connections_to_remove:
            self.disconnect(connection_id)

        return sent_count

    def get_connection_count(self) -> int:
        """Get total number of active connections."""
        return len(self.active_connections)

    def get_session_connection_count(self, session_id: str) -> int:
        """Get number of connections for a specific session."""
        return len(self.session_connections.get(session_id, set()))


# Global connection manager
manager = ConnectionManager()


class WebSocketHandler:
    """
    WebSocket message handler.
    Processes incoming messages and coordinates responses.
    """

    def __init__(self, websocket: WebSocket, connection_id: str):
        """
        Initialize WebSocket handler.

        Args:
            websocket: WebSocket connection
            connection_id: Unique connection identifier
        """
        self.websocket = websocket
        self.connection_id = connection_id
        self.session_id: Optional[str] = None
        self.user_id: Optional[str] = None

    async def handle_connection(self) -> None:
        """Handle the WebSocket connection lifecycle."""
        try:
            await manager.connect(self.websocket, self.connection_id)

            # Send welcome message
            await self.send_message({
                "type": "connection_established",
                "connection_id": self.connection_id,
                "timestamp": datetime.utcnow().isoformat()
            })

            # Message processing loop
            while True:
                try:
                    # Receive message
                    data = await self.websocket.receive_text()
                    message = json.loads(data)

                    # Process message
                    await self.process_message(message)

                except WebSocketDisconnect:
                    logger.info("WebSocket disconnected normally", connection_id=self.connection_id)
                    break

                except json.JSONDecodeError as e:
                    logger.warning("Invalid JSON received", connection_id=self.connection_id, error=str(e))
                    await self.send_error("Invalid JSON format")

                except Exception as e:
                    logger.error(
                        "Error processing WebSocket message",
                        connection_id=self.connection_id,
                        error=str(e)
                    )
                    await self.send_error(f"Message processing failed: {str(e)}")

        except Exception as e:
            logger.error("WebSocket handler error", connection_id=self.connection_id, error=str(e))

        finally:
            manager.disconnect(self.connection_id)

    async def process_message(self, message: Dict[str, Any]) -> None:
        """
        Process an incoming WebSocket message.

        Args:
            message: Parsed message data
        """
        message_type = message.get("type")

        if not message_type:
            await self.send_error("Message type is required")
            return

        logger.debug(
            "Processing WebSocket message",
            connection_id=self.connection_id,
            message_type=message_type
        )

        # Route message based on type
        if message_type == "start_session":
            await self.handle_start_session(message)

        elif message_type == "chat_message":
            await self.handle_chat_message(message)

        elif message_type == "get_history":
            await self.handle_get_history(message)

        elif message_type == "end_session":
            await self.handle_end_session(message)

        elif message_type == "ping":
            await self.handle_ping(message)

        else:
            await self.send_error(f"Unknown message type: {message_type}")

    async def handle_start_session(self, message: Dict[str, Any]) -> None:
        """Handle session start request."""
        try:
            user_id = message.get("user_id")
            initial_location = message.get("initial_location")
            initial_coordinates = message.get("initial_coordinates")

            # Create new session
            session_info = await chat_service.create_session(
                user_id=user_id,
                initial_location=initial_location,
                initial_coordinates=initial_coordinates
            )

            self.session_id = session_info["session_id"]
            self.user_id = user_id

            # Associate connection with session
            manager.associate_session(self.connection_id, self.session_id)

            await self.send_message({
                "type": "session_started",
                "session_id": self.session_id,
                "user_id": user_id,
                "timestamp": datetime.utcnow().isoformat()
            })

            logger.info(
                "Session started",
                connection_id=self.connection_id,
                session_id=self.session_id,
                user_id=user_id
            )

        except Exception as e:
            logger.error("Failed to start session", connection_id=self.connection_id, error=str(e))
            await self.send_error(f"Failed to start session: {str(e)}")

    async def handle_chat_message(self, message: Dict[str, Any]) -> None:
        """Handle chat message."""
        try:
            if not self.session_id:
                await self.send_error("No active session. Start a session first.")
                return

            user_message = message.get("message")
            user_location = message.get("user_location")
            user_coordinates = message.get("user_coordinates")

            if not user_message:
                await self.send_error("Message content is required")
                return

            # Send typing indicator
            await self.send_message({
                "type": "typing",
                "timestamp": datetime.utcnow().isoformat()
            })

            # Process message with chat service
            async for response_chunk in chat_service.process_message(
                session_id=self.session_id,
                user_message=user_message,
                user_location=user_location,
                user_coordinates=user_coordinates,
                stream=False  # For now, use complete responses
            ):
                await self.send_message(response_chunk)

        except Exception as e:
            logger.error("Failed to process chat message", connection_id=self.connection_id, error=str(e))
            await self.send_error(f"Failed to process message: {str(e)}")

    async def handle_get_history(self, message: Dict[str, Any]) -> None:
        """Handle history request."""
        try:
            if not self.session_id:
                await self.send_error("No active session")
                return

            limit = message.get("limit", 50)
            history = await chat_service.get_session_history(self.session_id, limit)

            await self.send_message({
                "type": "history",
                "data": history,
                "timestamp": datetime.utcnow().isoformat()
            })

        except Exception as e:
            logger.error("Failed to get history", connection_id=self.connection_id, error=str(e))
            await self.send_error(f"Failed to get history: {str(e)}")

    async def handle_end_session(self, message: Dict[str, Any]) -> None:
        """Handle session end request."""
        try:
            if not self.session_id:
                await self.send_error("No active session")
                return

            # Close session
            closure_info = await chat_service.close_session(self.session_id)

            await self.send_message({
                "type": "session_ended",
                "data": closure_info,
                "timestamp": datetime.utcnow().isoformat()
            })

            # Clear session association
            self.session_id = None

        except Exception as e:
            logger.error("Failed to end session", connection_id=self.connection_id, error=str(e))
            await self.send_error(f"Failed to end session: {str(e)}")

    async def handle_ping(self, message: Dict[str, Any]) -> None:
        """Handle ping request."""
        await self.send_message({
            "type": "pong",
            "timestamp": datetime.utcnow().isoformat()
        })

    async def send_message(self, message: Dict[str, Any]) -> None:
        """Send a message through the WebSocket."""
        try:
            await self.websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error("Failed to send WebSocket message", connection_id=self.connection_id, error=str(e))

    async def send_error(self, error_message: str) -> None:
        """Send an error message."""
        await self.send_message({
            "type": "error",
            "message": error_message,
            "timestamp": datetime.utcnow().isoformat()
        })


@router.websocket("/chat")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for chat communication.

    This endpoint handles real-time chat communication including:
    - Session management
    - Message processing with Claude
    - Tool execution
    - Chat history
    """
    connection_id = f"conn_{int(time.time() * 1000)}"
    handler = WebSocketHandler(websocket, connection_id)
    await handler.handle_connection()


@router.get("/connections/stats")
async def get_connection_stats():
    """Get WebSocket connection statistics."""
    return {
        "total_connections": manager.get_connection_count(),
        "active_sessions": len(manager.session_connections),
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/sessions/{session_id}/broadcast")
async def broadcast_to_session(session_id: str, message: Dict[str, Any]):
    """
    Broadcast a message to all connections in a session.
    Useful for system notifications or updates.
    """
    sent_count = await manager.broadcast_to_session(session_id, {
        "type": "broadcast",
        "data": message,
        "timestamp": datetime.utcnow().isoformat()
    })

    return {
        "session_id": session_id,
        "connections_reached": sent_count,
        "timestamp": datetime.utcnow().isoformat()
    }