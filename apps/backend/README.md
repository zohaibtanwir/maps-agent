# Maps Chatbot Backend

A FastAPI-based backend for an AI-powered conversational maps assistant that provides intelligent location-based services through natural language interactions.

## Features

- **AI-Powered Chat**: Integration with Claude Sonnet 4 for natural language understanding
- **5 Core Tools**: Complete suite of mapping and location tools
- **Real-time Communication**: WebSocket support for live chat
- **Spatial Database**: PostgreSQL with PostGIS for location data
- **RESTful API**: Complete REST endpoints for all functionality
- **Production Ready**: Comprehensive error handling, logging, and monitoring

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React Client  │◄──►│  FastAPI Server │◄──►│  Claude Sonnet  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Tool System   │
                       └─────────────────┘
                                │
                       ┌────────┼────────┐
                       ▼        ▼        ▼
              ┌─────────────┬─────────┬─────────────┐
              │ Google Maps │ Places  │ PostgreSQL  │
              │     API     │   API   │ + PostGIS   │
              └─────────────┴─────────┴─────────────┘
```

## Core Tools

1. **get_directions** - Multi-modal routing with real-time traffic
2. **calculate_distance** - Distance/time calculations with multiple transport modes
3. **find_departure_time** - Reverse time calculation for arrival targets
4. **search_nearby_places** - Business discovery with filtering
5. **compare_transportation_costs** - Cost analysis across transport methods

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL with PostGIS extension
- Google Maps API key
- Anthropic API key

### Installation

1. **Clone and navigate to backend directory**:
   ```bash
   cd /path/to/maps-agent/apps/backend
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and database configuration
   ```

4. **Initialize database**:
   ```bash
   # Create PostgreSQL database with PostGIS
   createdb maps_chatbot
   psql maps_chatbot -c "CREATE EXTENSION postgis;"

   # Run migrations
   alembic upgrade head
   ```

5. **Start the server**:
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

The API will be available at `http://localhost:8000` with interactive documentation at `http://localhost:8000/docs`.

## Environment Configuration

Copy `.env.example` to `.env` and configure:

```env
# API Keys
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here

# Database
DATABASE_URL=postgresql+asyncpg://username:password@localhost:5432/maps_chatbot

# Server Configuration
API_HOST=0.0.0.0
API_PORT=8000
ENVIRONMENT=development
DEBUG=true
```

## API Endpoints

### Health Check
- `GET /` - Service information
- `GET /health` - Basic health check
- `GET /health/detailed` - Detailed health with external services

### Chat API
- `POST /api/v1/chat/sessions` - Create new chat session
- `GET /api/v1/chat/sessions/{session_id}` - Get session history
- `POST /api/v1/chat/sessions/{session_id}/messages` - Send message
- `DELETE /api/v1/chat/sessions/{session_id}` - Close session

### Tools API
- `GET /api/v1/tools/` - List all tools
- `GET /api/v1/tools/{tool_name}` - Get tool information
- `POST /api/v1/tools/execute` - Execute any tool
- `POST /api/v1/tools/directions` - Get directions
- `POST /api/v1/tools/distance` - Calculate distance
- `POST /api/v1/tools/departure-time` - Find departure time
- `POST /api/v1/tools/places` - Search places
- `POST /api/v1/tools/transportation-costs` - Compare costs
- `POST /api/v1/tools/batch` - Execute multiple tools

### WebSocket
- `WS /api/v1/ws/chat` - Real-time chat connection

## WebSocket Protocol

Connect to `/api/v1/ws/chat` and send messages in the following format:

### Start Session
```json
{
  "type": "start_session",
  "user_id": "optional_user_id",
  "initial_location": "123 Main St, City",
  "initial_coordinates": [40.7128, -74.0060]
}
```

### Send Message
```json
{
  "type": "chat_message",
  "message": "How do I get from Times Square to Central Park?",
  "user_location": "Times Square, NYC",
  "user_coordinates": [40.7580, -73.9855]
}
```

### Other Message Types
- `get_history` - Retrieve chat history
- `end_session` - Close the session
- `ping` - Keep connection alive

## Database Schema

The system uses PostgreSQL with PostGIS for spatial data:

### Core Tables
- **users** - User information and preferences
- **chat_sessions** - Chat session management
- **chat_messages** - Message history with spatial context
- **places** - Cached place information
- **cached_responses** - API response caching
- **search_history** - User search analytics

### Spatial Features
- PostGIS geometry columns for location data
- Spatial indexing for efficient location queries
- Support for geographic calculations

## Tool System

### Tool Registry
The tool registry manages all available tools:

```python
from tools.registry import tool_registry

# Get all tool schemas for Claude
schemas = tool_registry.get_tool_schemas()

# Execute a tool
result = await tool_registry.execute_tool("get_directions", {
    "origin": "Times Square, NYC",
    "destination": "Central Park, NYC",
    "mode": "walking"
})
```

### Adding New Tools

1. Create tool function in `/tools/`
2. Define tool schema for Claude
3. Register in `tools/registry.py`
4. Add tests in `/tests/`

Example:
```python
from anthropic.types import ToolParam

MY_TOOL: ToolParam = {
    "name": "my_tool",
    "description": "Description of what the tool does",
    "input_schema": {
        "type": "object",
        "properties": {
            "param1": {"type": "string", "description": "Parameter description"}
        },
        "required": ["param1"]
    }
}

async def my_tool(param1: str) -> Dict[str, Any]:
    # Tool implementation
    return {"result": "success"}
```

## Testing

Run the test suite:

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_tools.py

# Run tests matching pattern
pytest -k "test_directions"
```

### Test Structure
- `tests/conftest.py` - Test fixtures and configuration
- `tests/test_tools.py` - Tool system tests
- `tests/test_api.py` - API endpoint tests
- `tests/test_database.py` - Database tests (to be added)

## Development

### Code Style
The project uses:
- **Black** for code formatting
- **isort** for import sorting
- **flake8** for linting
- **mypy** for type checking

```bash
# Format code
black .
isort .

# Lint code
flake8 .
mypy .
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Description of changes"

# Apply migrations
alembic upgrade head

# Downgrade migration
alembic downgrade -1
```

### Logging

The application uses structured logging with different levels:

```python
from core.logging import get_logger

logger = get_logger(__name__)

logger.info("Operation completed", user_id="123", duration_ms=150)
logger.error("Operation failed", error=str(e), context={"key": "value"})
```

## Deployment

### Docker Support

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Production Configuration

For production deployment:

1. Set `ENVIRONMENT=production` in environment variables
2. Use a proper WSGI server like Gunicorn with Uvicorn workers
3. Set up SSL/TLS termination
4. Configure logging aggregation
5. Set up monitoring and health checks
6. Use connection pooling for database
7. Configure rate limiting

```bash
# Example production command
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## Monitoring

The application provides several monitoring endpoints:

- `/health` - Basic health check
- `/health/detailed` - Detailed health with dependencies
- `/api/v1/ws/connections/stats` - WebSocket connection statistics

### Metrics Collected
- API response times
- Tool execution times
- LLM interaction metrics
- Database query performance
- WebSocket connection stats

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Verify PostgreSQL is running
   - Check DATABASE_URL in .env
   - Ensure PostGIS extension is installed

2. **Google Maps API Errors**
   - Verify API key is valid
   - Check API quotas and billing
   - Ensure required APIs are enabled

3. **Claude API Errors**
   - Verify Anthropic API key
   - Check rate limits
   - Monitor token usage

4. **WebSocket Connection Issues**
   - Check firewall settings
   - Verify CORS configuration
   - Monitor connection timeouts

### Debug Mode

Enable debug mode for detailed error information:

```env
DEBUG=true
LOG_LEVEL=DEBUG
```

This enables:
- Detailed error traces
- SQL query logging
- Request/response logging
- Development-friendly error pages

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Run the test suite
5. Submit a pull request

### Development Workflow

```bash
# Set up development environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Run tests before committing
pytest
black .
isort .
flake8 .
mypy .

# Start development server
uvicorn main:app --reload
```

## License

This project is part of the Maps Chatbot Webapp. See the main project LICENSE file for details.

## Support

For support and questions:
1. Check the troubleshooting section
2. Review the API documentation at `/docs`
3. Check the test examples in `/tests/`
4. Create an issue in the project repository