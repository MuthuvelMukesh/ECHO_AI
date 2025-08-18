#!/bin/bash

# Echo AI Setup Script
echo "🚀 Welcome to Echo AI Setup!"
echo "============================="

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1)
if [[ $python_version == *"Python 3."* ]]; then
    echo "✅ Python 3 found: $python_version"
else
    echo "❌ Python 3 not found. Please install Python 3.8 or higher."
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies..."
if pip install -r requirements.txt; then
    echo "✅ Dependencies installed successfully"
else
    echo "❌ Failed to install dependencies"
    exit 1
fi

# Set up environment
echo "🔧 Setting up environment..."
if [ ! -f backend/.env ]; then
    cp .env.example backend/.env
    echo "✅ Environment file created at backend/.env"
    echo "📝 Please edit backend/.env with your API keys:"
    echo "   - GEMINI_API_KEY: Get from https://aistudio.google.com/app/apikey"
    echo "   - JWT_SECRET: Any random string"
else
    echo "⚠️  Environment file already exists"
fi

# Make the script executable
chmod +x setup.sh

echo ""
echo "🎉 Setup complete!"
echo "📋 Next steps:"
echo "   1. Edit backend/.env with your API keys"
echo "   2. Run: cd backend && python app.py"
echo "   3. Open browser to http://localhost:5000"
echo ""
echo "Need help? Check README.md or QUICKSTART.md"
echo "Happy content creation! 🎯"
