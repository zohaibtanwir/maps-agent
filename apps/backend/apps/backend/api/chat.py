"""
REST API endpoints for chat functionality.
Provides HTTP endpoints for chat sessions and message history.
"""

from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import JSONResponse

from core.logging import get_logger
from core.exceptions import ValidationError, DatabaseError
from models.requests import ChatMessageRequest
from models.responses import (
    BaseResponse, ChatResponse, SessionInfo, ErrorResponse
)
from services.chat import chat_service


logger = get_logger(__name__)

router = APIRouter()


@router.post("/sessions", response_model=SessionInfo)
async def create_chat_session(
    user_id: Optional[str] = None,
    initial_location: Optional[str] = None,
    initial_coordinates: Optional[List[float]] = None
):
    """
    Create a new chat session.

    Args:
        user_id: Optional user identifier
        initial_location: Initial user location (address)
        initial_coordinates: Initial coordinates [lat, lng]

    Returns:
        Session information
    """
    try:
        # Convert coordinates to tuple if provided
        coords = tuple(initial_coordinates) if initial_coordinates else None

        session_info = await chat_service.create_session(
            user_id=user_id,
            initial_location=initial_location,
            initial_coordinates=coords
        )

        return SessionInfo(
            session_id=session_info["session_id"],
            user_id=session_info.get("user_id"),
            created_at=datetime.fromisoformat(session_info["created_at"]),
            last_activity=datetime.fromisoformat(session_info["created_at"]),
            message_count=0,
            status=session_info["status"]
        )

    except (ValidationError, DatabaseError) as e:
        logger.error("Failed to create session", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("Unexpected error creating session", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/sessions/{session_id}", response_model=dict)
async def get_session_history(
    session_id: str,
    limit: int = Query(default=50, ge=1, le=200, description="Maximum number of messages to return")
):
    """
    Get chat session history.

    Args:
        session_id: Session identifier
        limit: Maximum number of messages to return

    Returns:
        Session history with messages
    """
    try:
        history = await chat_service.get_session_history(session_id, limit)
        return history

    except ValidationError as e:
        logger.error("Invalid session request", session_id=session_id, error=str(e))
        raise HTTPException(status_code=404, detail=str(e))

    except DatabaseError as e:
        logger.error("Database error getting session", session_id=session_id, error=str(e))
        raise HTTPException(status_code=500, detail="Database error")

    except Exception as e:
        logger.error("Unexpected error getting session", session_id=session_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/sessions/{session_id}/messages", response_model=dict)
async def send_message(
    session_id: str,
    request: ChatMessageRequest
):
    """
    Send a message to a chat session.

    Args:
        session_id: Session identifier
        request: Message request

    Returns:
        Chat response
    """
    try:
        # Process message (non-streaming for REST API)
        response_generator = chat_service.process_message(
            session_id=session_id,
            user_message=request.message,
            user_location=None,  # Can be added to request model if needed
            user_coordinates=None,
            stream=False
        )

        # Get the single response (since stream=False)
        response = None
        async for chunk in response_generator:
            response = chunk
            break

        return response

    except ValidationError as e:
        logger.error("Invalid message request", session_id=session_id, error=str(e))
        raise HTTPException(status_code=400, detail=str(e))

    except DatabaseError as e:
        logger.error("Database error processing message", session_id=session_id, error=str(e))
        raise HTTPException(status_code=500, detail="Database error")

    except Exception as e:
        logger.error("Unexpected error processing message", session_id=session_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/sessions/{session_id}")
async def close_session(session_id: str):
    """
    Close a chat session.

    Args:
        session_id: Session identifier

    Returns:
        Session closure information
    """
    try:
        closure_info = await chat_service.close_session(session_id)
        return closure_info

    except ValidationError as e:
        logger.error("Invalid session closure request", session_id=session_id, error=str(e))
        raise HTTPException(status_code=404, detail=str(e))

    except DatabaseError as e:
        logger.error("Database error closing session", session_id=session_id, error=str(e))
        raise HTTPException(status_code=500, detail="Database error")

    except Exception as e:
        logger.error("Unexpected error closing session", session_id=session_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/sessions/{session_id}/summary")
async def get_session_summary(session_id: str):
    """
    Get a summary of the chat session.

    Args:
        session_id: Session identifier

    Returns:
        Session summary
    """
    try:
        # Get basic session info
        history = await chat_service.get_session_history(session_id, limit=1)

        # Calculate summary statistics
        summary = {
            "session_id": session_id,
            "status": history["status"],
            "created_at": history["created_at"],
            "last_activity": history["last_activity"],
            "total_messages": history["message_count"],
            "total_tool_calls": history["tool_calls_count"],
            "duration_minutes": None
        }

        # Calculate session duration
        if history["created_at"] and history["last_activity"]:
            created = datetime.fromisoformat(history["created_at"].replace('Z', '+00:00'))
            last_activity = datetime.fromisoformat(history["last_activity"].replace('Z', '+00:00'))
            duration = last_activity - created
            summary["duration_minutes"] = round(duration.total_seconds() / 60, 1)

        return summary

    except ValidationError as e:
        logger.error("Invalid session summary request", session_id=session_id, error=str(e))
        raise HTTPException(status_code=404, detail=str(e))

    except Exception as e:
        logger.error("Unexpected error getting session summary", session_id=session_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")