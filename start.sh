#!/bin/bash

# HexArchive - Quick Start Script for Linux

set -e

echo "==================================="
echo "  HexArchive - Quick Start"
echo "==================================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    echo "Install with: sudo apt install python3 python3-pip python3-venv"
    exit 1
fi

# Check Node.js (optional)
HAS_NODE=false
if command -v node &> /dev/null; then
    HAS_NODE=true
    NODE_VERSION=$(node --version | cut -d'v' -f2 | cut -d'.' -f1)
    if [ "$NODE_VERSION" -lt 18 ]; then
        echo "Warning: Node.js 18+ recommended (found v$NODE_VERSION)"
    fi
fi

# Setup Python virtual environment
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -q -r requirements.txt

echo ""
echo "==================================="
echo "  Starting HexArchive"
echo "==================================="
echo ""

# Start backend server
echo "Starting backend server on http://localhost:8000..."
python server.py &
BACKEND_PID=$!

# Wait for backend to start
sleep 2

# Start frontend if Node.js is available
if [ "$HAS_NODE" = true ]; then
    if [ ! -d "node_modules" ]; then
        echo "Installing frontend dependencies..."
        npm install --silent
    fi
    
    echo "Starting frontend on http://localhost:3000..."
    npm run dev &
    FRONTEND_PID=$!
    
    echo ""
    echo "==================================="
    echo "  HexArchive is running!"
    echo "==================================="
    echo ""
    echo "  Frontend:  http://localhost:3000"
    echo "  Backend:   http://localhost:8000"
    echo "  API Docs:  http://localhost:8000/docs"
    echo ""
    echo "Press Ctrl+C to stop all services"
    echo ""
    
    # Wait for user interrupt
    trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
    wait
else
    echo ""
    echo "==================================="
    echo "  Backend server is running!"
    echo "==================================="
    echo ""
    echo "  Backend:   http://localhost:8000"
    echo "  API Docs:  http://localhost:8000/docs"
    echo ""
    echo "  For web interface, install Node.js 18+ and run:"
    echo "    npm install && npm run dev"
    echo ""
    echo "  Or use CLI:"
    echo "    python -m hexarchive encode <file> -o ./output/"
    echo "    python -m hexarchive decode <scan> -o ./restored/"
    echo ""
    echo "Press Ctrl+C to stop the server"
    echo ""
    
    # Wait for user interrupt
    trap "kill $BACKEND_PID 2>/dev/null; exit" INT TERM
    wait
fi
