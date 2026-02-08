#!/bin/bash

# PISQUI - Vercel Deployment Script
# Deploys both frontend (static) and backend (serverless Python) to Vercel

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

if ! command -v vercel &> /dev/null; then
    echo -e "${YELLOW}Vercel CLI not found. Installing...${NC}"
    npm install -g vercel
else
    echo -e "${GREEN}✓ Vercel CLI installed${NC}"
fi

if ! command -v git &> /dev/null; then
    echo -e "${RED}✗ Git is required but not installed${NC}"
    exit 1
else
    echo -e "${GREEN}✓ Git installed${NC}"
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Environment Variables (set in Vercel dashboard)"
echo "════════════════════════════════════════════════════════════"
echo ""
echo -e "${YELLOW}Required:${NC}"
echo "  OPENAI_API_KEY        → https://platform.openai.com/api-keys"
echo ""
echo -e "${YELLOW}Optional:${NC}"
echo "  TAVILY_API_KEY        → https://tavily.com (web research)"
echo "  ENABLE_WEB_RESEARCH   → true/false (default: true)"
echo ""
echo "Note: Database uses SQLite in /tmp on Vercel (ephemeral)."
echo "      No external database setup required."
echo ""

read -p "Have you set environment variables in Vercel dashboard? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo -e "${YELLOW}Set env vars at: Vercel Dashboard → Project → Settings → Environment Variables${NC}"
    exit 0
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Deploying to Vercel..."
echo "════════════════════════════════════════════════════════════"
echo ""

vercel --prod --yes

echo ""
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║               DEPLOYMENT COMPLETE! 🎉                     ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""
echo "Test:     curl https://your-app.vercel.app/health"
echo "Logs:     vercel logs"
echo "Redeploy: vercel --prod"
echo ""
