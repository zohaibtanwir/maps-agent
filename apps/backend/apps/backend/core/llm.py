"""
Claude LLM integration for the Maps Chatbot.
Handles communication with Anthropic's Claude API, including tool calling and conversation management.
"""

import json
import time
from typing import List, Dict, Any, Optional, AsyncGenerator
import asyncio

import anthropic
from anthropic.types import MessageParam, ToolParam, Message, TextBlock, ToolUseBlock

from .config import settings
from .exceptions import LLMError, ToolExecutionError
from .logging import get_logger, log_llm_interaction


logger = get_logger(__name__)


class ClaudeClient:
    """
    Claude LLM client with tool calling support.
    Manages conversation state and tool execution for the Maps Chatbot.
    """

    def __init__(self):
        """Initialize Claude client with configuration."""
        self.client = anthropic.AsyncAnthropic(
            api_key=settings.anthropic_api_key
        )
        self.model = settings.claude_model
        self.max_tokens = settings.claude_max_tokens

        # System prompt for the Maps Chatbot
        self.system_prompt = """You are a helpful Maps Chatbot assistant that helps users with location-based queries, directions, travel planning, and local business discovery.

You have access to several tools that allow you to:
1. Get directions between locations with real-time traffic
2. Calculate distances and travel times
3. Find optimal departure times to arrive by a specific time
4. Search for nearby businesses, restaurants, and places
5. Compare transportation costs across different modes

When users ask location-related questions, use the appropriate tools to provide accurate, helpful information. Always be conversational and explain your results in a natural, user-friendly way.

Key guidelines:
- Always use tools when you need real-time or location-specific information
- Provide clear, actionable recommendations
- Consider user preferences and practical factors
- Explain alternatives when appropriate
- Be specific about distances, times, and costs
- Ask for clarification if location information is ambiguous"""

    async def create_conversation(
        self,
        messages: List[MessageParam],
        tools: Optional[List[ToolParam]] = None,
        tool_choice: Optional[str] = None
    ) -> Message:
        """
        Create a conversation with Claude, optionally including tool calling.

        Args:
            messages: List of conversation messages
            tools: Available tools for function calling
            tool_choice: Tool choice strategy ("auto", "any", "tool", or specific tool name)

        Returns:
            Claude's response message

        Raises:
            LLMError: If the API call fails
        """
        start_time = time.time()
        input_tokens = 0
        output_tokens = 0

        try:
            # Prepare request parameters
            request_params = {
                "model": self.model,
                "max_tokens": self.max_tokens,
                "system": self.system_prompt,
                "messages": messages
            }

            # Add tools if provided
            if tools:
                request_params["tools"] = tools
                if tool_choice:
                    request_params["tool_choice"] = {"type": tool_choice}

            logger.info("Sending request to Claude", model=self.model, num_messages=len(messages))

            # Make API call
            response = await self.client.messages.create(**request_params)

            # Extract token usage
            if hasattr(response, 'usage'):
                input_tokens = response.usage.input_tokens
                output_tokens = response.usage.output_tokens

            duration = time.time() - start_time

            log_llm_interaction(
                model=self.model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                duration=duration,
                success=True
            )

            logger.info(
                "Claude conversation completed",
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                duration_ms=round(duration * 1000, 2)
            )

            return response

        except anthropic.APIError as e:
            duration = time.time() - start_time
            error_msg = f"Claude API error: {str(e)}"

            log_llm_interaction(
                model=self.model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                duration=duration,
                success=False,
                error_message=error_msg
            )

            logger.error("Claude API call failed", error=str(e))
            raise LLMError(error_msg, model=self.model)

        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"Unexpected error during Claude interaction: {str(e)}"

            log_llm_interaction(
                model=self.model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                duration=duration,
                success=False,
                error_message=error_msg
            )

            logger.error("Unexpected error in Claude interaction", error=str(e))
            raise LLMError(error_msg, model=self.model)

    async def stream_conversation(
        self,
        messages: List[MessageParam],
        tools: Optional[List[ToolParam]] = None
    ) -> AsyncGenerator[str, None]:
        """
        Stream a conversation response from Claude.

        Args:
            messages: List of conversation messages
            tools: Available tools for function calling

        Yields:
            Text chunks from Claude's response

        Raises:
            LLMError: If the API call fails
        """
        start_time = time.time()

        try:
            request_params = {
                "model": self.model,
                "max_tokens": self.max_tokens,
                "system": self.system_prompt,
                "messages": messages,
                "stream": True
            }

            if tools:
                request_params["tools"] = tools

            logger.info("Starting streaming conversation with Claude")

            async with self.client.messages.stream(**request_params) as stream:
                async for chunk in stream:
                    if chunk.type == "content_block_delta":
                        if hasattr(chunk.delta, 'text'):
                            yield chunk.delta.text

        except anthropic.APIError as e:
            duration = time.time() - start_time
            error_msg = f"Claude streaming API error: {str(e)}"

            log_llm_interaction(
                model=self.model,
                input_tokens=0,
                output_tokens=0,
                duration=duration,
                success=False,
                error_message=error_msg
            )

            logger.error("Claude streaming failed", error=str(e))
            raise LLMError(error_msg, model=self.model)

    def extract_tool_calls(self, message: Message) -> List[Dict[str, Any]]:
        """
        Extract tool calls from Claude's response.

        Args:
            message: Claude's response message

        Returns:
            List of tool call dictionaries
        """
        tool_calls = []

        for content_block in message.content:
            if isinstance(content_block, ToolUseBlock):
                tool_calls.append({
                    "id": content_block.id,
                    "name": content_block.name,
                    "input": content_block.input
                })

        return tool_calls

    def extract_text_content(self, message: Message) -> str:
        """
        Extract text content from Claude's response.

        Args:
            message: Claude's response message

        Returns:
            Combined text content
        """
        text_parts = []

        for content_block in message.content:
            if isinstance(content_block, TextBlock):
                text_parts.append(content_block.text)

        return "\n".join(text_parts)

    async def continue_conversation_after_tool_use(
        self,
        messages: List[MessageParam],
        tool_results: List[Dict[str, Any]],
        tools: Optional[List[ToolParam]] = None
    ) -> Message:
        """
        Continue conversation after tool execution.

        Args:
            messages: Existing conversation messages
            tool_results: Results from tool execution
            tools: Available tools for further calling

        Returns:
            Claude's follow-up response
        """
        # Add tool results to conversation
        tool_result_content = []

        for result in tool_results:
            if result["success"]:
                tool_result_content.append({
                    "type": "tool_result",
                    "tool_use_id": result["tool_call_id"],
                    "content": json.dumps(result["result"], indent=2)
                })
            else:
                tool_result_content.append({
                    "type": "tool_result",
                    "tool_use_id": result["tool_call_id"],
                    "content": f"Error: {result['error_message']}",
                    "is_error": True
                })

        # Add tool results as assistant message
        messages.append({
            "role": "user",
            "content": tool_result_content
        })

        # Get Claude's response after tool execution
        return await self.create_conversation(messages, tools)

    def format_conversation_for_logging(self, messages: List[MessageParam]) -> Dict[str, Any]:
        """
        Format conversation for logging purposes.

        Args:
            messages: Conversation messages

        Returns:
            Formatted conversation data
        """
        formatted = {
            "message_count": len(messages),
            "roles": [msg["role"] for msg in messages],
            "has_tool_calls": any(
                isinstance(content, dict) and content.get("type") == "tool_use"
                for msg in messages
                for content in (msg["content"] if isinstance(msg["content"], list) else [])
            )
        }

        return formatted


# Global Claude client instance
claude_client = ClaudeClient()