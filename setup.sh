#!/bin/bash

# WhatsApp News Bot - Quick Setup Script
# This script automates the initial setup process

set -e  # Exit on error

echo "🤖 WhatsApp News Bot - Setup Script"
echo "===================================="
echo ""

# Check Python version
echo "📌 Checking Python version..."
python_version=$(python3 --version 2>&1 | grep -oP '(?<=Python )\d+\.\d+')
if (( $(echo "$python_version < 3.9" | bc -l) )); then
    echo "❌ Python 3.9+ is required. Current version: $python_version"
    exit 1
fi
echo "✅ Python $python_version detected"
echo ""

# Check if MongoDB is installed
echo "📌 Checking MongoDB..."
if ! command -v mongod &> /dev/null; then
    echo "⚠️  MongoDB not found. Install it manually or use MongoDB Atlas."
    echo "   Visit: https://www.mongodb.com/docs/manual/installation/"
else
    echo "✅ MongoDB found"
fi
echo ""

# Create virtual environment
echo "📌 Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "✅ Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "📌 Activating virtual environment..."
source venv/bin/activate

# Install Python dependencies
echo "📌 Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ Dependencies installed"
echo ""

# Create .env file if it doesn't exist
echo "📌 Setting up configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✅ Created .env file from template"
    echo "⚠️  Please edit .env and add your API keys!"
else
    echo "✅ .env file already exists"
fi
echo ""

# Create necessary directories
echo "📌 Creating directories..."
mkdir -p whatsapp_session
mkdir -p logs
echo "✅ Directories created"
echo ""

# Check Node.js for WhatsApp bridge
echo "📌 Checking Node.js (for WhatsApp integration)..."
if ! command -v node &> /dev/null; then
    echo "⚠️  Node.js not found. Install it for WhatsApp integration:"
    echo "   Visit: https://nodejs.org/"
else
    node_version=$(node --version)
    echo "✅ Node.js $node_version found"
    
    # Install WhatsApp bridge dependencies
    if [ ! -d "node_modules" ]; then
        echo "📌 Installing WhatsApp bridge dependencies..."
        npm install whatsapp-web.js qrcode-terminal express
        echo "✅ Node.js dependencies installed"
    fi
fi
echo ""

# Display next steps
echo "✨ Setup Complete!"
echo "=================="
echo ""
echo "Next Steps:"
echo "1. Edit .env file with your API keys:"
echo "   nano .env"
echo ""
echo "2. Get API keys:"
echo "   - NewsAPI: https://newsapi.org/"
echo "   - The Guardian: https://open-platform.theguardian.com/"
echo "   - (Optional) Anthropic: https://console.anthropic.com/"
echo "   - (Optional) OpenAI: https://platform.openai.com/"
echo ""
echo "3. Start MongoDB (if using local):"
echo "   sudo systemctl start mongodb"
echo ""
echo "4. (Optional) Setup WhatsApp bridge:"
echo "   node whatsapp_bridge.js"
echo ""
echo "5. Run the bot:"
echo "   source venv/bin/activate"
echo "   python -m src.main"
echo ""
echo "6. Or use Docker:"
echo "   docker-compose up -d"
echo ""
echo "📚 See README.md for detailed instructions"
echo ""
echo "Happy news aggregating! 📰🤖"