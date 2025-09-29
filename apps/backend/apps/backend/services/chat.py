"""
Chat service for the Maps Chatbot.
Handles conversation management, message processing, and tool execution.
"""

import json
import time
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, AsyncGenerator

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.logging import get_logger
from core.exceptions import (
    ToolExecutionError, LLMError, DatabaseError, ValidationError
)
from core.llm import claude_client
from tools.registry import tool_registry
from database.connection import db_manager
from database.models import (
    ChatSession, ChatMessage, User, MessageType, SessionStatus
)


logger = get_logger(__name__)


class ChatService:
    """
    Service for managing chat conversations with Claude and tool execution.
    Handles message processing, conversation context, and database persistence.
    """

    def __init__(self):
        """Initialize chat service."""
        self.max_context_messages = 20  # Limit context to prevent token overflow

    async def create_session(
        self,
        user_id: Optional[str] = None,
        initial_location: Optional[str] = None,
        initial_coordinates: Optional[tuple] = None
    ) -> Dict[str, Any]:
        """
        Create a new chat session.

        Args:
            user_id: Optional user identifier
            initial_location: Initial user location (address)
            initial_coordinates: Initial user coordinates (lat, lng)

        Returns:
            Session information

        Raises:
            DatabaseError: If session creation fails
        """
        try:
            session_id = str(uuid.uuid4())

            async with db_manager.get_session() as db_session:
                # Get or create user if user_id provided
                user = None
                if user_id:
                    user = await self._get_or_create_user(db_session, user_id)

                # Create chat session
                chat_session = ChatSession(
                    session_id=session_id,
                    user_id=user.id if user else None,
                    initial_location=initial_location,
                    initial_coordinates=f"POINT({initial_coordinates[1]} {initial_coordinates[0]})" if initial_coordinates else None,
                    status=SessionStatus.active,
                    last_activity=datetime.now(timezone.utc)
                )

                db_session.add(chat_session)
                await db_session.commit()

                logger.info(
                    "Chat session created",
                    session_id=session_id,
                    user_id=user_id,
                    has_location=bool(initial_location)
                )

                return {
                    "session_id": session_id,
                    "user_id": user_id,
                    "status": "active",
                    "created_at": chat_session.created_at.isoformat(),
                    "initial_location": initial_location
                }

        except Exception as e:
            logger.error("Failed to create chat session", error=str(e))
            raise DatabaseError(f"Session creation failed: {str(e)}")

    async def process_message(
        self,
        session_id: str,
        user_message: str,
        user_location: Optional[str] = None,
        user_coordinates: Optional[tuple] = None,
        stream: bool = False
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Process a user message and generate response with tool calling.

        Args:
            session_id: Chat session ID
            user_message: User's message
            user_location: Current user location
            user_coordinates: Current user coordinates
            stream: Whether to stream the response

        Yields:
            Response chunks or complete response

        Raises:
            ValidationError: If message validation fails
            DatabaseError: If database operations fail
        """
        start_time = time.time()

        try:
            # Validate input
            if not user_message.strip():
                raise ValidationError("Message cannot be empty")

            async with db_manager.get_session() as db_session:
                # Get session
                session = await self._get_session(db_session, session_id)
                if not session:
                    raise ValidationError(f"Session {session_id} not found")

                # Store user message
                user_msg = await self._store_message(
                    db_session,
                    session,
                    MessageType.user,
                    user_message,
                    user_location=user_location,
                    user_coordinates=user_coordinates
                )

                # Get conversation context
                conversation_messages = await self._get_conversation_context(
                    db_session,
                    session
                )

                # Process with Claude and tools
                if stream:
                    async for chunk in self._process_streaming_response(
                        db_session,
                        session,
                        conversation_messages,
                        user_msg
                    ):
                        yield chunk
                else:
                    response = await self._process_complete_response(
                        db_session,
                        session,
                        conversation_messages,
                        user_msg
                    )
                    yield response

                # Update session activity
                session.last_activity = datetime.now(timezone.utc)
                session.message_count = session.message_count + 1
                await db_session.commit()

        except Exception as e:
            duration = time.time() - start_time
            logger.error(
                "Message processing failed",
                session_id=session_id,
                error=str(e),
                duration_ms=round(duration * 1000, 2)
            )

            # Yield error response
            yield {
                "type": "error",
                "message": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

    async def _process_complete_response(
        self,
        db_session: AsyncSession,
        session: ChatSession,
        conversation_messages: List[Dict[str, Any]],
        user_msg: ChatMessage
    ) -> Dict[str, Any]:
        """Process complete response (non-streaming)."""
        start_time = time.time()

        try:
            # Get tool schemas
            tool_schemas = tool_registry.get_tool_schemas()

            # Create conversation with Claude
            claude_response = await claude_client.create_conversation(
                messages=conversation_messages,
                tools=tool_schemas,
                tool_choice="auto"
            )

            # Extract tool calls
            tool_calls = claude_client.extract_tool_calls(claude_response)
            tool_results = []

            # Execute tools if any
            if tool_calls:
                logger.info(f"Executing {len(tool_calls)} tool calls")

                for tool_call in tool_calls:
                    try:
                        result = await tool_registry.execute_tool(
                            tool_call["name"],
                            tool_call["input"]
                        )
                        tool_results.append({
                            "tool_call_id": tool_call["id"],
                            "success": True,
                            "result": result["result"]
                        })

                        session.tool_calls_count = session.tool_calls_count + 1

                    except ToolExecutionError as e:
                        logger.error(f"Tool execution failed", tool_name=tool_call["name"], error=str(e))
                        tool_results.append({
                            "tool_call_id": tool_call["id"],
                            "success": False,
                            "error_message": str(e)
                        })

                # Continue conversation with tool results
                claude_response = await claude_client.continue_conversation_after_tool_use(
                    messages=conversation_messages,
                    tool_results=tool_results,
                    tools=tool_schemas
                )

            # Extract final response text
            response_text = claude_client.extract_text_content(claude_response)

            # Store assistant message
            assistant_msg = await self._store_message(
                db_session,
                session,
                MessageType.assistant,
                response_text,
                tool_calls=tool_calls,
                tool_results=tool_results,
                processing_time_ms=round((time.time() - start_time) * 1000, 2),
                tokens_used=getattr(claude_response, 'usage', {}).get('output_tokens', 0) if hasattr(claude_response, 'usage') else None
            )

            return {
                "type": "message",
                "message_id": assistant_msg.message_id,
                "content": response_text,
                "tool_calls": tool_calls,
                "tool_results": tool_results,
                "processing_time_ms": round((time.time() - start_time) * 1000, 2),
                "timestamp": assistant_msg.created_at.isoformat()
            }

        except LLMError as e:
            logger.error("LLM processing failed", error=str(e))
            # Store error message
            await self._store_message(
                db_session,
                session,
                MessageType.error,
                f"AI processing failed: {str(e)}",
                error_code="LLM_ERROR",
                error_message=str(e)
            )
            raise

        except Exception as e:
            logger.error("Unexpected error in response processing", error=str(e))
            await self._store_message(
                db_session,
                session,
                MessageType.error,
                f"Processing failed: {str(e)}",
                error_code="PROCESSING_ERROR",
                error_message=str(e)
            )
            raise

    async def _process_streaming_response(
        self,
        db_session: AsyncSession,
        session: ChatSession,
        conversation_messages: List[Dict[str, Any]],
        user_msg: ChatMessage
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Process streaming response."""
        # For now, implement as complete response
        # In a full implementation, this would handle Claude's streaming API
        response = await self._process_complete_response(
            db_session,
            session,
            conversation_messages,
            user_msg
        )
        yield response

    async def _get_conversation_context(
        self,
        db_session: AsyncSession,
        session: ChatSession
    ) -> List[Dict[str, Any]]:
        """Get conversation context for Claude."""
        # Get recent messages from the session
        query = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session.id)
            .where(ChatMessage.type.in_([MessageType.user, MessageType.assistant]))
            .order_by(ChatMessage.sequence_number)
            .limit(self.max_context_messages)
        )

        result = await db_session.execute(query)
        messages = result.scalars().all()

        # Convert to Claude message format
        conversation_messages = []
        for msg in messages:
            if msg.type == MessageType.user:
                conversation_messages.append({
                    "role": "user",
                    "content": msg.content
                })
            elif msg.type == MessageType.assistant:
                conversation_messages.append({
                    "role": "assistant",
                    "content": msg.content
                })

        return conversation_messages

    async def _store_message(
        self,
        db_session: AsyncSession,
        session: ChatSession,
        message_type: MessageType,
        content: str,
        user_location: Optional[str] = None,
        user_coordinates: Optional[tuple] = None,
        tool_calls: Optional[List[Dict]] = None,
        tool_results: Optional[List[Dict]] = None,
        processing_time_ms: Optional[float] = None,
        tokens_used: Optional[int] = None,
        error_code: Optional[str] = None,
        error_message: Optional[str] = None
    ) -> ChatMessage:
        """Store a message in the database."""
        # Get next sequence number
        query = (
            select(func.coalesce(func.max(ChatMessage.sequence_number), 0) + 1)
            .where(ChatMessage.session_id == session.id)
        )
        result = await db_session.execute(query)
        sequence_number = result.scalar()

        message = ChatMessage(
            message_id=str(uuid.uuid4()),
            session_id=session.id,
            type=message_type,
            content=content,
            sequence_number=sequence_number,
            user_location=user_location,
            user_coordinates=f"POINT({user_coordinates[1]} {user_coordinates[0]})" if user_coordinates else None,
            tool_calls=tool_calls or [],
            tool_results=tool_results or [],
            processing_time_ms=processing_time_ms,
            tokens_used=tokens_used,
            error_code=error_code,
            error_message=error_message
        )

        db_session.add(message)
        await db_session.flush()  # Get the ID without committing

        return message

    async def _get_session(
        self,
        db_session: AsyncSession,
        session_id: str
    ) -> Optional[ChatSession]:
        """Get chat session by ID."""
        query = select(ChatSession).where(ChatSession.session_id == session_id)
        result = await db_session.execute(query)
        return result.scalar_one_or_none()

    async def _get_or_create_user(
        self,
        db_session: AsyncSession,
        user_id: str
    ) -> User:
        """Get or create user by user_id."""
        query = select(User).where(User.user_id == user_id)
        result = await db_session.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            user = User(
                user_id=user_id,
                total_sessions=0,
                total_messages=0,
                last_activity=datetime.now(timezone.utc)
            )
            db_session.add(user)
            await db_session.flush()

        return user

    async def get_session_history(
        self,
        session_id: str,
        limit: int = 50
    ) -> Dict[str, Any]:
        """
        Get chat session history.

        Args:
            session_id: Session ID
            limit: Maximum number of messages to return

        Returns:
            Session history with messages

        Raises:
            ValidationError: If session not found
        """
        try:
            async with db_manager.get_session() as db_session:
                # Get session
                session = await self._get_session(db_session, session_id)
                if not session:
                    raise ValidationError(f"Session {session_id} not found")

                # Get messages
                query = (
                    select(ChatMessage)
                    .where(ChatMessage.session_id == session.id)
                    .order_by(ChatMessage.sequence_number)
                    .limit(limit)
                )

                result = await db_session.execute(query)
                messages = result.scalars().all()

                return {
                    "session_id": session_id,
                    "status": session.status.value,
                    "created_at": session.created_at.isoformat(),
                    "last_activity": session.last_activity.isoformat() if session.last_activity else None,
                    "message_count": session.message_count,
                    "tool_calls_count": session.tool_calls_count,
                    "messages": [
                        {
                            "message_id": msg.message_id,
                            "type": msg.type.value,
                            "content": msg.content,
                            "timestamp": msg.created_at.isoformat(),
                            "processing_time_ms": msg.processing_time_ms,
                            "tool_calls": msg.tool_calls,
                            "tool_results": msg.tool_results
                        }
                        for msg in messages
                    ]
                }

        except Exception as e:
            logger.error("Failed to get session history", session_id=session_id, error=str(e))
            raise DatabaseError(f"Failed to get session history: {str(e)}")

    async def close_session(self, session_id: str) -> Dict[str, Any]:
        """
        Close a chat session.

        Args:
            session_id: Session ID

        Returns:
            Session closure information
        """
        try:
            async with db_manager.get_session() as db_session:
                session = await self._get_session(db_session, session_id)
                if not session:
                    raise ValidationError(f"Session {session_id} not found")

                session.status = SessionStatus.completed
                session.last_activity = datetime.now(timezone.utc)

                await db_session.commit()

                logger.info("Chat session closed", session_id=session_id)

                return {
                    "session_id": session_id,
                    "status": "completed",
                    "closed_at": session.last_activity.isoformat(),
                    "total_messages": session.message_count,
                    "total_tool_calls": session.tool_calls_count
                }

        except Exception as e:
            logger.error("Failed to close session", session_id=session_id, error=str(e))
            raise DatabaseError(f"Failed to close session: {str(e)}")


# Global chat service instance
chat_service = ChatService()