#!/bin/bash

# AI Interview Feedback System - Local Test Script
# Tests the application with production-like configuration

echo "🚀 AI Interview Feedback System - Deployment Test"
echo "=================================================="

# Check Python version
echo "✓ Checking Python version..."
python3 --version

# Check if pip packages are installed
echo "✓ Checking dependencies..."
python3 -c "import flask; import torch; import sentence_transformers; print('  ✓ All main dependencies available')" 2>/dev/null || echo "  ✗ Missing dependencies, run: pip install -r requirements.txt"

# Create uploads directory if not exists
mkdir -p uploads

# Run with gunicorn (production server)
echo ""
echo "🔧 Starting production server with Gunicorn..."
echo "📍 Access at: http://localhost:5000"
echo "Press CTRL+C to stop"
echo ""

# Determine Python executable
PYTHON=$(which python3)

# Install gunicorn if not present
if ! command -v gunicorn &> /dev/null; then
    echo "Installing gunicorn..."
    pip install gunicorn
fi

# Run app with gunicorn
export FLASK_ENV=production
gunicorn app:app --bind 0.0.0.0:5000 --workers 4 --timeout 120 --access-logfile - --error-logfile -
