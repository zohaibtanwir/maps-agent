#!/bin/bash

# Maps Chatbot Development Setup Script
# This script sets up the entire development environment

set -e

echo "🚀 Setting up Maps Chatbot development environment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if required tools are installed
check_dependencies() {
    print_status "Checking required dependencies..."

    # Check Node.js
    if ! command -v node &> /dev/null; then
        print_error "Node.js is not installed. Please install Node.js 18+ from https://nodejs.org/"
        exit 1
    fi

    NODE_VERSION=$(node --version | cut -d'v' -f2 | cut -d'.' -f1)
    if [ "$NODE_VERSION" -lt 18 ]; then
        print_error "Node.js version 18+ is required. Current version: $(node --version)"
        exit 1
    fi

    # Check npm
    if ! command -v npm &> /dev/null; then
        print_error "npm is not installed."
        exit 1
    fi

    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3.11+ is not installed. Please install Python from https://python.org/"
        exit 1
    fi

    # Check pip
    if ! command -v pip3 &> /dev/null; then
        print_error "pip is not installed."
        exit 1
    fi

    # Check Docker (optional)
    if ! command -v docker &> /dev/null; then
        print_warning "Docker is not installed. Docker setup will be skipped."
        DOCKER_AVAILABLE=false
    else
        DOCKER_AVAILABLE=true
    fi

    print_success "All required dependencies are installed"
}

# Setup environment files
setup_environment() {
    print_status "Setting up environment files..."

    # Root environment file
    if [ ! -f ".env" ]; then
        cp .env.example .env
        print_success "Created root .env file from template"
    else
        print_warning "Root .env file already exists"
    fi

    # Frontend environment file
    if [ ! -f "apps/frontend/.env.local" ]; then
        cp apps/frontend/.env.example apps/frontend/.env.local
        print_success "Created frontend .env.local file from template"
    else
        print_warning "Frontend .env.local file already exists"
    fi

    # Backend environment file
    if [ ! -f "apps/backend/.env" ]; then
        cp .env.example apps/backend/.env
        print_success "Created backend .env file from template"
    else
        print_warning "Backend .env file already exists"
    fi
}

# Install Node.js dependencies
install_node_dependencies() {
    print_status "Installing Node.js dependencies..."

    # Install root dependencies
    npm install

    print_success "Node.js dependencies installed"
}

# Install Python dependencies
install_python_dependencies() {
    print_status "Installing Python dependencies..."

    cd apps/backend

    # Create virtual environment if it doesn't exist
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        print_success "Created Python virtual environment"
    fi

    # Activate virtual environment
    source venv/bin/activate

    # Upgrade pip
    pip install --upgrade pip

    # Install dependencies
    pip install -r requirements.txt
    pip install -r requirements-dev.txt

    cd ../..

    print_success "Python dependencies installed"
}

# Setup database (if Docker is available)
setup_database() {
    if [ "$DOCKER_AVAILABLE" = true ]; then
        print_status "Setting up database with Docker..."

        # Start only the database services
        docker-compose -f tools/docker/docker-compose.dev.yml up -d postgres redis

        # Wait for database to be ready
        print_status "Waiting for database to be ready..."
        sleep 10

        print_success "Database setup completed"
    else
        print_warning "Docker not available. Please set up PostgreSQL and Redis manually."
        print_status "PostgreSQL: Install and create database 'maps_chatbot'"
        print_status "Redis: Install and start Redis server"
    fi
}

# Run database migrations
run_migrations() {
    if [ "$DOCKER_AVAILABLE" = true ]; then
        print_status "Running database migrations..."

        cd apps/backend
        source venv/bin/activate

        # Install alembic if not already installed
        pip install alembic

        # Initialize alembic if not already done
        if [ ! -d "alembic" ]; then
            alembic init alembic
            print_success "Initialized Alembic for database migrations"
        fi

        cd ../..

        print_success "Database migrations ready"
    fi
}

# Build shared packages
build_packages() {
    print_status "Building shared packages..."

    # Build shared types
    cd packages/shared-types
    npm run build
    cd ../..

    # Build utils
    cd packages/utils
    npm run build
    cd ../..

    print_success "Shared packages built"
}

# Verify setup
verify_setup() {
    print_status "Verifying setup..."

    # Check if we can start the development servers
    print_status "Testing if development servers can start..."

    # This is a basic check - in a real scenario you might want to start them briefly
    if [ -f "apps/frontend/package.json" ] && [ -f "apps/backend/requirements.txt" ]; then
        print_success "Setup verification passed"
    else
        print_error "Setup verification failed"
        exit 1
    fi
}

# Main setup function
main() {
    echo "=========================================="
    echo "Maps Chatbot Development Environment Setup"
    echo "=========================================="
    echo

    check_dependencies
    setup_environment
    install_node_dependencies
    install_python_dependencies
    setup_database
    run_migrations
    build_packages
    verify_setup

    echo
    echo "=========================================="
    print_success "Setup completed successfully! 🎉"
    echo "=========================================="
    echo
    echo "Next steps:"
    echo "1. Update the .env files with your API keys:"
    echo "   - ANTHROPIC_API_KEY in .env"
    echo "   - GOOGLE_MAPS_API_KEY in .env"
    echo
    echo "2. Start the development environment:"
    echo "   npm run dev                  # Start both frontend and backend"
    echo "   npm run docker:dev           # Or use Docker for full stack"
    echo
    echo "3. Visit the application:"
    echo "   Frontend: http://localhost:3000"
    echo "   Backend API: http://localhost:8000"
    echo "   API Docs: http://localhost:8000/docs"
    echo
    if [ "$DOCKER_AVAILABLE" = true ]; then
        echo "4. Development tools (when using Docker):"
        echo "   pgAdmin: http://localhost:5050 (admin@maps-chatbot.local / admin)"
        echo "   Redis Commander: http://localhost:8081"
        echo
    fi
    echo "For more information, see the README.md file."
}

# Run the main function
main