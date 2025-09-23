#!/bin/bash
# Test Frontend-Backend Integration Script

set -e

echo "🧪 Legal Sim Frontend-Backend Integration Test"
echo "=============================================="

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 is required but not installed."
    exit 1
fi

# Check if we can reach the API Gateway
echo "📡 Testing API Gateway connectivity..."
if curl -s -f http://localhost:8000/health > /dev/null; then
    echo "✅ API Gateway is reachable"
else
    echo "❌ API Gateway is not reachable. Make sure the backend services are running:"
    echo "   docker-compose up -d"
    exit 1
fi

# Run the integration test
echo "🧪 Running integration tests..."
cd /workspace
python3 test_frontend_integration.py

echo ""
echo "🎯 Next Steps:"
echo "1. If tests passed, start the frontend:"
echo "   cd web/case-dashboard"
echo "   npm install"
echo "   npm start"
echo ""
echo "2. Open your browser to: http://localhost:3002"
echo ""
echo "3. The frontend should now be able to connect to the backend API"