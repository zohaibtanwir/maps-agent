# Maps Chatbot Webapp - Simplified Setup

A conversational maps assistant with **chat history and database features disabled** for easier setup.

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Modern web browser

### 1. Install Dependencies
```bash
cd apps/backend
pip install -r requirements-no-db.txt
```

### 2. Start the Backend
```bash
cd apps/backend
python main-no-db.py
```

### 3. Open the Chat Interface
Open `simple-chat.html` in your browser or visit the endpoints below.

## 📍 Available Endpoints

- **Chat Interface**: Open `simple-chat.html` in browser
- **Backend API**: http://localhost:8000
- **Health Check**: http://localhost:8000/health
- **API Documentation**: http://localhost:8000/docs
- **WebSocket**: ws://localhost:8000/ws/chat

## ✅ Features Enabled

- ✅ **WebSocket Chat**: Real-time messaging
- ✅ **Session Management**: In-memory session tracking
- ✅ **Responsive UI**: Works on desktop and mobile
- ✅ **Auto-reconnection**: Handles connection drops
- ✅ **Smart Responses**: Context-aware chat responses

## ❌ Features Disabled

- ❌ **Database Persistence**: No PostgreSQL required
- ❌ **Chat History Storage**: Messages not saved between sessions
- ❌ **User Authentication**: No login system
- ❌ **Claude Integration**: Mock responses (can be enabled with API keys)
- ❌ **Google Maps Integration**: Mock responses (can be enabled with API keys)

## 🔧 Configuration

The simplified setup uses:
- **No database**: All data stored in memory
- **No external APIs**: Mock responses for testing
- **Minimal dependencies**: Only FastAPI, WebSockets, and basic tools

## 🧪 Testing

Test the integration:
```bash
python test_integration.py
```

## 📁 Project Structure

```
maps-agent/
├── apps/backend/
│   ├── main-no-db.py          # Simplified backend (no database)
│   ├── requirements-no-db.txt # Minimal dependencies
│   └── ...
├── simple-chat.html           # Basic chat interface
├── .env.no-db                 # Simplified environment config
└── README-simple.md           # This file
```

## 🚀 Running the Application

1. **Start Backend** (Terminal 1):
   ```bash
   cd apps/backend
   python main-no-db.py
   ```

2. **Open Chat Interface**:
   - Open `simple-chat.html` in your browser
   - Or visit http://localhost:8000/docs for API documentation

## 💬 Chat Features

The simplified chat supports:
- **Basic conversation**: Hello, help, general questions
- **Mock responses**: Simulated maps assistant responses
- **Session management**: Each browser tab gets its own session
- **Real-time**: Instant WebSocket communication

## 🔮 Enabling Full Features

To enable full mapping functionality:

1. **Add API Keys** to `.env` file:
   ```bash
   ANTHROPIC_API_KEY=your_key_here
   GOOGLE_MAPS_API_KEY=your_key_here
   ```

2. **Switch to full backend**:
   ```bash
   python main.py  # Full featured version
   ```

3. **Add database** (optional):
   ```bash
   # Set up PostgreSQL with PostGIS
   # Update DATABASE_URL in .env
   ```

## 🐛 Troubleshooting

**Backend won't start?**
- Check Python version: `python --version`
- Install dependencies: `pip install -r requirements-no-db.txt`

**WebSocket connection fails?**
- Ensure backend is running on port 8000
- Check firewall/antivirus blocking connections

**Chat not responding?**
- Open browser developer tools (F12)
- Check console for WebSocket errors
- Verify backend health: http://localhost:8000/health

## 📊 Health Check

Check system status:
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database": "disabled",
  "chat_history": "in-memory only",
  "active_connections": 0,
  "total_sessions": 0
}
```

---

This simplified setup gets you up and running quickly without database complexity. Upgrade to full features when you're ready for production deployment!