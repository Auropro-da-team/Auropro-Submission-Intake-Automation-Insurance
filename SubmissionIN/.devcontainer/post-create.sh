#!/bin/bash

set -e

echo "🚀 Running post-create setup..."

# Fix permissions for .local directory
echo "🔧 Fixing permissions..."
sudo chown -R vscode:vscode /home/vscode/.local || true
mkdir -p /home/vscode/.local/lib /home/vscode/.local/bin
chmod -R 755 /home/vscode/.local

# Create necessary directories
sudo mkdir -p /tmp/uploads3
sudo chmod 777 /tmp/uploads3

# Upgrade pip first
echo "⬆️  Upgrading pip..."
python -m pip install --upgrade pip --user

# Backend setup
echo "📦 Installing Python dependencies..."
cd /workspace/backend/requirements
python -m pip install --user -r requirements.txt

# Frontend setup
echo "📦 Installing Node.js dependencies..."
cd /workspace/frontend
npm install

# Create .env file from .env.example if it doesn't exist
if [ ! -f /workspace/backend/.env ]; then
    if [ -f /workspace/backend/.env.example ]; then
        echo "📝 Creating .env file from .env.example..."
        cp /workspace/backend/.env.example /workspace/backend/.env
        echo "⚠️  Please update .env file with your actual credentials"
    else
        echo "📝 Creating default .env file..."
        cat > /workspace/backend/.env <<EOF
GOOGLE_API_KEY=your_google_api_key_here
SENDER_EMAIL=your_email@example.com
SENDER_NAME=Your Name
SENDER_PASSKEY=your_app_password_here
UPLOAD_DIR=/tmp/uploads3
EOF
        echo "⚠️  Please update .env file with your actual credentials"
    fi
fi

# Create frontend .env file
if [ ! -f /workspace/frontend/.env ]; then
    echo "📝 Creating frontend .env file..."
    cat > /workspace/frontend/.env <<EOF
VITE_API_URL=http://localhost:8080
EOF
fi

# Set up Git configuration (optional)
echo "🔧 Configuring Git..."
git config --global --add safe.directory /workspace

# Display helpful information
echo ""
echo "✅ Setup complete!"
echo ""
echo "📚 Quick Start Commands:"
echo "  Backend:  cd /workspace/backend/document-processor && python main.py"
echo "  Frontend: cd /workspace/frontend && npm run dev"
echo ""
echo "🌐 Services:"
echo "  Backend API:        http://localhost:8080"
echo "  Frontend Dev:       http://localhost:5173"
echo "  API Health Check:   http://localhost:8080/health"
echo ""
echo "⚠️  Remember to update /workspace/backend/.env with your API keys!"
echo ""