"""
Tool registry for the Maps Chatbot.
Central registry for all available tools and their execution.
"""

import time
from typing import Dict, Any, List, Callable, Optional
from anthropic.types import ToolParam

from core.logging import get_logger, log_tool_execution
from core.exceptions import ToolExecutionError

# Import all tools
from .directions import get_directions, GET_DIRECTIONS_TOOL
from .distance import calculate_distance, CALCULATE_DISTANCE_TOOL
from .departure_time import find_departure_time, FIND_DEPARTURE_TIME_TOOL
from .places import search_nearby_places, SEARCH_NEARBY_PLACES_TOOL
from .transportation_costs import compare_transportation_costs, COMPARE_TRANSPORTATION_COSTS_TOOL


logger = get_logger(__name__)


class ToolRegistry:
    """
    Registry for all available tools in the Maps Chatbot.
    Manages tool schemas, execution, and error handling.
    """

    def __init__(self):
        """Initialize the tool registry with all available tools."""
        self._tools: Dict[str, Dict[str, Any]] = {}
        self._register_all_tools()

    def _register_all_tools(self):
        """Register all available tools."""
        # Register each tool with its schema and execution function
        self._register_tool(
            name="get_directions",
            schema=GET_DIRECTIONS_TOOL,
            function=get_directions,
            description="Get directions between locations with real-time traffic"
        )

        self._register_tool(
            name="calculate_distance",
            schema=CALCULATE_DISTANCE_TOOL,
            function=calculate_distance,
            description="Calculate distance and travel time between locations"
        )

        self._register_tool(
            name="find_departure_time",
            schema=FIND_DEPARTURE_TIME_TOOL,
            function=find_departure_time,
            description="Calculate optimal departure time to arrive by specific time"
        )

        self._register_tool(
            name="search_nearby_places",
            schema=SEARCH_NEARBY_PLACES_TOOL,
            function=search_nearby_places,
            description="Search for businesses and places near a location"
        )

        self._register_tool(
            name="compare_transportation_costs",
            schema=COMPARE_TRANSPORTATION_COSTS_TOOL,
            function=compare_transportation_costs,
            description="Compare costs across different transportation methods"
        )

        logger.info(f"Registered {len(self._tools)} tools in registry")

    def _register_tool(
        self,
        name: str,
        schema: ToolParam,
        function: Callable,
        description: str
    ):
        """Register a single tool in the registry."""
        self._tools[name] = {
            "schema": schema,
            "function": function,
            "description": description
        }

    def get_tool_schemas(self) -> List[ToolParam]:
        """
        Get all tool schemas for Claude function calling.

        Returns:
            List of tool schemas compatible with Claude API
        """
        return [tool["schema"] for tool in self._tools.values()]

    def get_tool_names(self) -> List[str]:
        """
        Get list of all available tool names.

        Returns:
            List of tool names
        """
        return list(self._tools.keys())

    def get_tool_info(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a specific tool.

        Args:
            tool_name: Name of the tool

        Returns:
            Tool information or None if not found
        """
        return self._tools.get(tool_name)

    async def execute_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute a tool with given parameters.

        Args:
            tool_name: Name of the tool to execute
            parameters: Parameters to pass to the tool

        Returns:
            Tool execution result

        Raises:
            ToolExecutionError: If the tool is not found or execution fails
        """
        start_time = time.time()

        if tool_name not in self._tools:
            error_msg = f"Tool '{tool_name}' not found in registry"
            logger.error("Tool not found", tool_name=tool_name, available_tools=list(self._tools.keys()))
            raise ToolExecutionError(
                message=error_msg,
                tool_name=tool_name,
                tool_parameters=parameters
            )

        tool_info = self._tools[tool_name]
        tool_function = tool_info["function"]

        try:
            logger.info(
                "Executing tool",
                tool_name=tool_name,
                parameters_keys=list(parameters.keys())
            )

            # Execute the tool function
            result = await tool_function(**parameters)

            duration = time.time() - start_time

            logger.info(
                "Tool execution completed successfully",
                tool_name=tool_name,
                duration_ms=round(duration * 1000, 2)
            )

            return {
                "tool_name": tool_name,
                "success": True,
                "result": result,
                "execution_time_ms": round(duration * 1000, 2),
                "parameters": parameters
            }

        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"Tool execution failed: {str(e)}"

            log_tool_execution(
                tool_name=tool_name,
                duration=duration,
                success=False,
                error_message=error_msg
            )

            logger.error(
                "Tool execution failed",
                tool_name=tool_name,
                error=str(e),
                duration_ms=round(duration * 1000, 2)
            )

            # Re-raise as ToolExecutionError if not already
            if isinstance(e, ToolExecutionError):
                raise
            else:
                raise ToolExecutionError(
                    message=error_msg,
                    tool_name=tool_name,
                    tool_parameters=parameters
                )

    async def execute_multiple_tools(
        self,
        tool_calls: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Execute multiple tools in sequence.

        Args:
            tool_calls: List of tool calls with name and parameters

        Returns:
            List of tool execution results
        """
        results = []

        for tool_call in tool_calls:
            tool_name = tool_call.get("name")
            parameters = tool_call.get("input", {})
            tool_call_id = tool_call.get("id")

            try:
                result = await self.execute_tool(tool_name, parameters)
                results.append({
                    "tool_call_id": tool_call_id,
                    "success": True,
                    "result": result["result"],
                    "execution_time_ms": result["execution_time_ms"]
                })

            except ToolExecutionError as e:
                logger.error(
                    "Tool execution failed in batch",
                    tool_name=tool_name,
                    tool_call_id=tool_call_id,
                    error=str(e)
                )

                results.append({
                    "tool_call_id": tool_call_id,
                    "success": False,
                    "error_message": str(e),
                    "tool_name": tool_name
                })

        return results

    def validate_tool_parameters(
        self,
        tool_name: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate tool parameters against the tool schema.

        Args:
            tool_name: Name of the tool
            parameters: Parameters to validate

        Returns:
            Validation result with errors if any

        Raises:
            ToolExecutionError: If tool is not found
        """
        if tool_name not in self._tools:
            raise ToolExecutionError(
                message=f"Tool '{tool_name}' not found",
                tool_name=tool_name,
                tool_parameters=parameters
            )

        tool_schema = self._tools[tool_name]["schema"]
        required_params = tool_schema["input_schema"].get("required", [])
        schema_properties = tool_schema["input_schema"].get("properties", {})

        validation_result = {
            "valid": True,
            "errors": [],
            "missing_required": [],
            "invalid_types": []
        }

        # Check required parameters
        for param in required_params:
            if param not in parameters:
                validation_result["missing_required"].append(param)
                validation_result["valid"] = False

        # Check parameter types (basic validation)
        for param, value in parameters.items():
            if param in schema_properties:
                expected_type = schema_properties[param].get("type")
                if expected_type == "string" and not isinstance(value, str):
                    validation_result["invalid_types"].append(f"{param}: expected string, got {type(value).__name__}")
                    validation_result["valid"] = False
                elif expected_type == "integer" and not isinstance(value, int):
                    validation_result["invalid_types"].append(f"{param}: expected integer, got {type(value).__name__}")
                    validation_result["valid"] = False
                elif expected_type == "number" and not isinstance(value, (int, float)):
                    validation_result["invalid_types"].append(f"{param}: expected number, got {type(value).__name__}")
                    validation_result["valid"] = False
                elif expected_type == "boolean" and not isinstance(value, bool):
                    validation_result["invalid_types"].append(f"{param}: expected boolean, got {type(value).__name__}")
                    validation_result["valid"] = False

        if validation_result["missing_required"]:
            validation_result["errors"].append(f"Missing required parameters: {validation_result['missing_required']}")

        if validation_result["invalid_types"]:
            validation_result["errors"].extend(validation_result["invalid_types"])

        return validation_result

    def get_registry_info(self) -> Dict[str, Any]:
        """
        Get information about the tool registry.

        Returns:
            Registry information including tool count and descriptions
        """
        return {
            "total_tools": len(self._tools),
            "tool_names": list(self._tools.keys()),
            "tools": {
                name: {
                    "description": info["description"],
                    "required_parameters": info["schema"]["input_schema"].get("required", []),
                    "optional_parameters": [
                        param for param in info["schema"]["input_schema"].get("properties", {}).keys()
                        if param not in info["schema"]["input_schema"].get("required", [])
                    ]
                }
                for name, info in self._tools.items()
            }
        }


# Global tool registry instance
tool_registry = ToolRegistry()