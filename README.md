# Maps Chatbot Webapp (Simplified - No Database)

A conversational maps assistant that provides intelligent location-based services through natural language interactions. This simplified version runs without database dependencies for easy setup and testing.

## 🚀 Quick Start Summary

```bash
# 1. Install dependencies
cd apps/backend && pip install -r requirements-no-db.txt

# 2. Start backend
python main-no-db.py

# 3. Open chat interface
open ../simple-chat.html
```

**That's it!** No database setup, no complex configuration, just install and run.

## Features

✅ **Currently Available:**
- **Real-time Chat Interface**: WebSocket-based messaging with auto-reconnection
- **Session Management**: In-memory session tracking (no database required)
- **Smart Responses**: Context-aware mock responses for testing
- **Responsive Design**: Works on desktop and mobile browsers

🔮 **Available with API Keys:**
- **Natural Language Interface**: Ask questions in plain English instead of navigating complex map UIs
- **Intelligent Route Planning**: AI-powered recommendations considering multiple factors
- **Comprehensive Local Discovery**: Find restaurants, cafes, and businesses with contextual recommendations
- **Multi-modal Transportation**: Compare options across driving, public transit, walking, and ride-sharing

## Technology Stack

### Current Implementation (Simplified)
- **Backend**: FastAPI (Python) with minimal dependencies
- **Frontend**: Simple HTML + JavaScript (CDN-based Tailwind CSS)
- **Communication**: WebSocket for real-time chat
- **Storage**: In-memory (no database required)
- **Dependencies**: Only essential packages (fastapi, uvicorn, websockets)

### Full Implementation (Available)
- **Frontend**: React 18+ with TypeScript, Vite, shadcn/ui
- **LLM Integration**: Anthropic Claude Sonnet 4 (requires API key)
- **Maps Integration**: Google Maps APIs (requires API key)
- **Database**: PostgreSQL with PostGIS (optional)
- **Caching**: Redis (optional)

## Project Structure

```
maps-chatbot/
├── apps/
│   ├── frontend/          # React application
│   └── backend/           # Python FastAPI application
├── packages/
│   ├── shared-types/      # TypeScript type definitions
│   ├── ui-components/     # Shared React components
│   └── utils/             # Shared utilities
├── tools/
│   ├── docker/            # Docker configurations
│   └── scripts/           # Build and deployment scripts
└── docs/                  # Documentation
```

## Quick Start

### Prerequisites

- **Python**: 3.8+ ([Download](https://python.org/))
- **Modern Web Browser**: Chrome, Firefox, Safari, or Edge

### Simple Setup (Recommended)

1. **Install Python dependencies**:
   ```bash
   cd apps/backend
   pip install -r requirements-no-db.txt
   ```

2. **Start the backend**:
   ```bash
   python main-no-db.py
   ```

3. **Open the chat interface**:
   ```bash
   # Open simple-chat.html in your browser
   open ../simple-chat.html
   ```

### One-Command Setup

Use the startup script:
```bash
./start.sh
```

### What You Get

- ✅ **Backend API**: http://localhost:8000
- ✅ **Chat Interface**: `simple-chat.html`
- ✅ **API Documentation**: http://localhost:8000/docs
- ✅ **WebSocket Chat**: Real-time messaging
- ✅ **Health Check**: http://localhost:8000/health

## Development

### Testing the Application

1. **Start the backend**:
   ```bash
   cd apps/backend
   python main-no-db.py
   ```

2. **Test with the chat interface**:
   - Open `simple-chat.html` in your browser
   - Try these sample messages:
     - "Hello"
     - "Help"
     - "Find restaurants near me"
     - "Get directions to Times Square"

3. **Test the API directly**:
   ```bash
   # Health check
   curl http://localhost:8000/health

   # API documentation
   open http://localhost:8000/docs
   ```

### Available Services

- **Chat Interface**: `simple-chat.html`
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **WebSocket**: ws://localhost:8000/ws/chat

### Development Workflow

1. **Backend Development (Simplified)**:
   ```bash
   cd apps/backend
   python main-no-db.py              # Start dev server
   python test_integration.py        # Run integration tests (from root)
   ```

2. **Frontend Development (Future)**:
   ```bash
   cd apps/frontend
   npm install                        # Install dependencies
   npm run dev                        # Start React dev server
   ```

3. **Adding Features**:
   - Edit `main-no-db.py` for backend changes
   - Edit `simple-chat.html` for frontend changes
   - Test with the chat interface

## Enabling Full Features

The simplified version works without API keys, but you can enable full mapping functionality:

### Optional API Keys

1. **Anthropic Claude API Key** (for real AI responses):
   - Sign up at [Anthropic Console](https://console.anthropic.com/)
   - Generate an API key
   - Add to `.env` as `ANTHROPIC_API_KEY`

2. **Google Maps API Key** (for real mapping data):
   - Create a project in [Google Cloud Console](https://console.cloud.google.com/)
   - Enable Maps APIs (Maps JavaScript API, Places API, Directions API, Geocoding API)
   - Generate an API key
   - Add to `.env` as `GOOGLE_MAPS_API_KEY`

### Environment Configuration

Current simplified setup uses these defaults:

```bash
# No database required
DATABASE_ENABLED=false

# No external APIs required (mock responses)
ANTHROPIC_API_KEY=optional
GOOGLE_MAPS_API_KEY=optional

# Application settings
API_PORT=8000
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

See `.env.no-db` for the simplified configuration template.

## Testing

### Integration Tests
```bash
# Test the complete application
python test_integration.py
```

### Manual Testing
```bash
# Test health endpoint
curl http://localhost:8000/health

# Test API documentation
open http://localhost:8000/docs

# Test chat interface
open simple-chat.html
```

### Expected Test Results
```bash
🚀 Starting Maps Chatbot Integration Tests
==================================================
✅ Backend health check passed
✅ WebSocket communication test passed
✅ Frontend accessibility test passed
==================================================
🎉 All integration tests passed!
```

## Production Deployment

### Simple Production Setup

The current simplified version is ready for production:

```bash
# 1. Install dependencies
cd apps/backend
pip install -r requirements-no-db.txt

# 2. Start the server
python main-no-db.py

# 3. Serve the HTML file (using any web server)
# Example with Python's built-in server:
cd ..
python -m http.server 8080

# Access at:
# - Backend: http://your-server:8000
# - Frontend: http://your-server:8080/simple-chat.html
```

### Production Considerations

For production use, consider:
- Using a process manager like systemd or PM2
- Setting up a reverse proxy (nginx)
- Adding SSL certificates
- Enabling API keys for full functionality
- Setting up proper logging and monitoring

## Troubleshooting

### Common Issues

1. **Backend won't start**:
   ```bash
   # Check Python version
   python --version  # Should be 3.8+

   # Install dependencies
   cd apps/backend
   pip install -r requirements-no-db.txt

   # Check for port conflicts
   lsof -i :8000
   ```

2. **WebSocket connection fails**:
   ```bash
   # Verify backend is running
   curl http://localhost:8000/health

   # Check browser console for errors
   # Open Developer Tools (F12) in your browser
   ```

3. **Chat interface not working**:
   ```bash
   # Make sure to open simple-chat.html in a browser
   # File:// protocol should work fine

   # Or use a simple web server:
   python -m http.server 8080
   # Then visit: http://localhost:8080/simple-chat.html
   ```

4. **Permission issues**:
   ```bash
   # Make startup script executable
   chmod +x start.sh
   ```

### Getting Help

1. **Check Health Status**:
   ```bash
   curl http://localhost:8000/health
   ```

2. **Review API Documentation**: http://localhost:8000/docs (when backend is running)

3. **Check Backend Logs**: Look at the terminal where you started `python main-no-db.py`

4. **Browser Console**: Open Developer Tools (F12) to see JavaScript errors

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Run tests: `npm run test`
5. Commit your changes: `git commit -m 'Add amazing feature'`
6. Push to the branch: `git push origin feature/amazing-feature`
7. Open a Pull Request

### Development Guidelines

- Follow the existing code style
- Write tests for new features
- Update documentation as needed
- Use conventional commit messages
- Ensure all tests pass before submitting PR

## Architecture

### Current Simplified Architecture

1. **Chat Interface**: Simple HTML + JavaScript with WebSocket
2. **Backend API**: FastAPI with minimal dependencies
3. **Real-time Communication**: WebSocket-based chat
4. **Storage**: In-memory (no database)
5. **Mock Responses**: Context-aware testing responses

### Future Full Architecture

When API keys are added, the system supports:

1. **LLM Integration**: Claude Sonnet 4 for natural language processing
2. **Tool Calling System**: 5 core tools for maps, directions, places, and costs
3. **Spatial Database**: PostgreSQL with PostGIS (optional)
4. **Caching Layer**: Redis for performance (optional)
5. **React Frontend**: Full TypeScript application (available in `/apps/frontend/`)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [Anthropic](https://anthropic.com/) for Claude LLM
- [Google Maps Platform](https://developers.google.com/maps) for mapping services
- [FastAPI](https://fastapi.tiangolo.com/) for the backend framework
- [React](https://reactjs.org/) for the frontend framework
- [Vite](https://vitejs.dev/) for build tooling