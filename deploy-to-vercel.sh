#!/bin/bash

# PISQUI - Vercel Deployment Script
# This script guides you through deploying PISQUI to Vercel

set -e  # Exit on error

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║   PISQUI - Vercel Deployment Setup                       ║"
echo "║   Multi-Agent AI Consulting Platform                      ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check prerequisites
echo "Checking prerequisites..."

# Check if Vercel CLI is installed
if ! command -v vercel &> /dev/null; then
    echo -e "${YELLOW}Vercel CLI not found. Installing...${NC}"
    npm install -g vercel
else
    echo -e "${GREEN}✓ Vercel CLI installed${NC}"
fi

# Check if git is installed
if ! command -v git &> /dev/null; then
    echo -e "${RED}✗ Git is required but not installed${NC}"
    exit 1
else
    echo -e "${GREEN}✓ Git installed${NC}"
fi

# Check if Python 3.11+ is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}✗ Python 3.11+ is required${NC}"
    exit 1
else
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
    echo -e "${GREEN}✓ Python $PYTHON_VERSION installed${NC}"
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 1: Create vercel.json configuration"
echo "════════════════════════════════════════════════════════════"

# Create vercel.json if it doesn't exist
if [ ! -f "vercel.json" ]; then
    echo "Creating vercel.json..."
    cat > vercel.json << 'EOF'
{
  "version": 2,
  "builds": [
    {
      "src": "backend/app/main.py",
      "use": "@vercel/python"
    },
    {
      "src": "frontend/package.json",
      "use": "@vercel/static-build",
      "config": {
        "distDir": "dist"
      }
    }
  ],
  "routes": [
    {
      "src": "/api/(.*)",
      "dest": "backend/app/main.py"
    },
    {
      "src": "/analysis/(.*)",
      "dest": "backend/app/main.py"
    },
    {
      "src": "/health",
      "dest": "backend/app/main.py"
    },
    {
      "src": "/(.*)",
      "dest": "frontend/$1"
    }
  ],
  "env": {
    "PYTHON_VERSION": "3.11"
  }
}
EOF
    echo -e "${GREEN}✓ vercel.json created${NC}"
else
    echo -e "${YELLOW}vercel.json already exists${NC}"
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 2: Create Vercel entry point"
echo "════════════════════════════════════════════════════════════"

# Create vercel_app.py entry point
if [ ! -f "backend/vercel_app.py" ]; then
    echo "Creating backend/vercel_app.py..."
    cat > backend/vercel_app.py << 'EOF'
"""
Vercel entry point for FastAPI app.
Vercel expects 'app' or 'application' variable in the root.
"""
from app.main import app

# Vercel looks for these variable names
application = app
EOF
    echo -e "${GREEN}✓ backend/vercel_app.py created${NC}"
else
    echo -e "${YELLOW}backend/vercel_app.py already exists${NC}"
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 3: Environment Variables Setup"
echo "════════════════════════════════════════════════════════════"

echo ""
echo -e "${YELLOW}⚠️  IMPORTANT: You need to set up the following services:${NC}"
echo ""
echo "1. Neon PostgreSQL Database"
echo "   → Go to: https://console.neon.tech"
echo "   → Create free account and database"
echo "   → Get connection string"
echo ""
echo "2. Qdrant Cloud Vector Database"
echo "   → Go to: https://cloud.qdrant.io"
echo "   → Create free cluster (1GB)"
echo "   → Get API key and URL"
echo ""
echo "3. OpenAI API Key"
echo "   → Go to: https://platform.openai.com/api-keys"
echo "   → Create API key with credits"
echo ""
echo "4. Tavily API Key (optional for web research)"
echo "   → Go to: https://tavily.com"
echo "   → Sign up and get API key"
echo ""

read -p "Have you completed these setups? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo -e "${YELLOW}Please complete the setup above and run this script again.${NC}"
    echo ""
    echo "Quick links:"
    echo "  Neon: https://console.neon.tech"
    echo "  Qdrant: https://cloud.qdrant.io"
    echo "  OpenAI: https://platform.openai.com/api-keys"
    echo "  Tavily: https://tavily.com"
    exit 0
fi

echo ""
echo "Let's collect your environment variables..."
echo ""

# Collect environment variables
read -p "Enter your DATABASE_URL (Neon PostgreSQL): " DATABASE_URL
read -p "Enter your OPENAI_API_KEY: " OPENAI_API_KEY
read -p "Enter your QDRANT_CLOUD_URL: " QDRANT_CLOUD_URL
read -p "Enter your QDRANT_API_KEY: " QDRANT_API_KEY
read -p "Enter your TAVILY_API_KEY (or press Enter to skip): " TAVILY_API_KEY

# Save to .env.production for reference (NOT committed to git)
cat > .env.production << EOF
# Production Environment Variables
# DO NOT COMMIT THIS FILE - Add to .gitignore

DATABASE_URL=$DATABASE_URL
OPENAI_API_KEY=$OPENAI_API_KEY
QDRANT_CLOUD_URL=$QDRANT_CLOUD_URL
QDRANT_API_KEY=$QDRANT_API_KEY
TAVILY_API_KEY=$TAVILY_API_KEY

ENABLE_RAG=true
ENABLE_WEB_RESEARCH=true
ENABLE_OCR=true
DEBUG=false

MAX_UPLOAD_SIZE=10485760
MAX_SEARCH_QUERIES=5
MIN_SOURCE_CREDIBILITY=0.6
EOF

echo -e "${GREEN}✓ Environment variables saved to .env.production${NC}"
echo -e "${YELLOW}⚠️  Make sure .env.production is in .gitignore!${NC}"

# Ensure .env.production is in .gitignore
if ! grep -q ".env.production" .gitignore 2>/dev/null; then
    echo ".env.production" >> .gitignore
    echo -e "${GREEN}✓ Added .env.production to .gitignore${NC}"
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 4: Initialize Database Schema"
echo "════════════════════════════════════════════════════════════"

echo ""
echo "Initializing database schema on Neon..."

# Set DATABASE_URL temporarily
export DATABASE_URL=$DATABASE_URL

# Run database initialization
if python3 -c "
import asyncio
import sys
sys.path.insert(0, 'backend')
from app.database import init_db
asyncio.run(init_db())
print('Database initialized successfully')
" 2>&1; then
    echo -e "${GREEN}✓ Database schema created${NC}"
else
    echo -e "${RED}✗ Database initialization failed${NC}"
    echo "You may need to initialize manually later."
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 5: Build Frontend"
echo "════════════════════════════════════════════════════════════"

echo ""
echo "Building frontend for production..."

cd frontend

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    npm install
fi

# Build
echo "Building frontend..."
if npm run build; then
    echo -e "${GREEN}✓ Frontend built successfully${NC}"
else
    echo -e "${RED}✗ Frontend build failed${NC}"
    exit 1
fi

cd ..

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 6: Deploy to Vercel"
echo "════════════════════════════════════════════════════════════"

echo ""
echo "Logging into Vercel..."
vercel login

echo ""
echo "Deploying to Vercel..."
echo ""

# Deploy to production
vercel --prod \
  --yes \
  --env DATABASE_URL="$DATABASE_URL" \
  --env OPENAI_API_KEY="$OPENAI_API_KEY" \
  --env QDRANT_CLOUD_URL="$QDRANT_CLOUD_URL" \
  --env QDRANT_API_KEY="$QDRANT_API_KEY" \
  --env TAVILY_API_KEY="$TAVILY_API_KEY" \
  --env ENABLE_RAG="true" \
  --env ENABLE_WEB_RESEARCH="true" \
  --env ENABLE_OCR="true" \
  --env DEBUG="false" \
  --env MAX_UPLOAD_SIZE="10485760"

DEPLOYMENT_URL=$(vercel --prod --url)

echo ""
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║               DEPLOYMENT SUCCESSFUL! 🎉                   ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""
echo "Your PISQUI application is now live at:"
echo ""
echo -e "${GREEN}$DEPLOYMENT_URL${NC}"
echo ""
echo "Next steps:"
echo ""
echo "1. Test the deployment:"
echo "   curl $DEPLOYMENT_URL/health"
echo ""
echo "2. Visit the frontend:"
echo "   open $DEPLOYMENT_URL"
echo ""
echo "3. Monitor logs:"
echo "   vercel logs"
echo ""
echo "4. Update environment variables:"
echo "   vercel env add VARIABLE_NAME"
echo ""
echo "5. Redeploy:"
echo "   vercel --prod"
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "Documentation:"
echo "  → Technical Review: ./TECHNICAL_REVIEW_AND_DEPLOYMENT.md"
echo "  → Implementation Plan: ~/.claude/plans/jiggly-yawning-mango.md"
echo "═══════════════════════════════════════════════════════════"
echo ""
