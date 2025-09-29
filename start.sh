#!/bin/bash

# Maps Chatbot - Simple Startup Script (No Database)

echo "🚀 Starting Maps Chatbot (Simplified - No Database)"
echo "=================================================="

# Check if Python is available
if ! command -v python &> /dev/null; then
    echo "❌ Python not found. Please install Python 3.8+ and try again."
    exit 1
fi

# Check if we're in the right directory
if [ ! -f "apps/backend/main-no-db.py" ]; then
    echo "❌ Please run this script from the project root directory"
    echo "   Current directory: $(pwd)"
    echo "   Expected file: apps/backend/main-no-db.py"
    exit 1
fi

# Change to backend directory
cd apps/backend

# Check and install dependencies
echo "📦 Checking dependencies..."
if [ ! -f "requirements-no-db.txt" ]; then
    echo "❌ requirements-no-db.txt not found"
    exit 1
fi

# Install dependencies (silent)
pip install -r requirements-no-db.txt > /dev/null 2>&1

# Start the backend
echo "🔧 Starting backend server..."
echo "📍 Backend will be available at: http://localhost:8000"
echo "📖 API Documentation: http://localhost:8000/docs"
echo "💬 WebSocket: ws://localhost:8000/ws/chat"
echo ""
echo "📝 To use the chat interface:"
echo "   Open simple-chat.html in your browser"
echo ""
echo "⏹️  Press Ctrl+C to stop the server"
echo "=================================================="

# Start the server
python main-no-db.py