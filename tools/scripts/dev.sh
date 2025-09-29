#!/bin/bash

# Development server start script
# Starts both frontend and backend in development mode

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

# Function to handle cleanup on exit
cleanup() {
    print_status "Stopping development servers..."
    # Kill all background processes
    jobs -p | xargs -r kill
    exit 0
}

# Trap cleanup function on script exit
trap cleanup EXIT INT TERM

print_status "Starting Maps Chatbot development environment..."

# Start backend
print_status "Starting backend server..."
cd apps/backend
if [ -d "venv" ]; then
    source venv/bin/activate
fi
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ../..

# Wait a moment for backend to start
sleep 2

# Start frontend
print_status "Starting frontend server..."
cd apps/frontend
npm run dev &
FRONTEND_PID=$!
cd ../..

print_success "Development servers started!"
echo
echo "🌐 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo
echo "Press Ctrl+C to stop all servers"

# Wait for user to stop
wait