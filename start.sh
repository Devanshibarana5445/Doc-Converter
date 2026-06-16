#!/bin/bash

# NVIDIA AI Platform - Quick Start Script
# This script helps you get the platform running quickly

set -e

echo "=========================================="
echo "  NVIDIA AI Platform - Quick Start"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check prerequisites
echo "Checking prerequisites..."

# Check Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}✗ Docker is not installed${NC}"
    echo "Please install Docker: https://docs.docker.com/get-docker/"
    exit 1
fi
echo -e "${GREEN}✓ Docker is installed${NC}"

# Check Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}✗ Docker Compose is not installed${NC}"
    echo "Please install Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi
echo -e "${GREEN}✓ Docker Compose is installed${NC}"

echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠ .env file not found. Creating from template...${NC}"
    cp .env.example .env
    echo -e "${GREEN}✓ Created .env file${NC}"
    echo ""
    echo -e "${YELLOW}⚠ IMPORTANT: Please edit .env and add your NVIDIA_API_KEY${NC}"
    echo ""
    read -p "Press Enter to open .env in your default editor..."
    
    # Try to open in editor
    if command -v nano &> /dev/null; then
        nano .env
    elif command -v vim &> /dev/null; then
        vim .env
    elif command -v vi &> /dev/null; then
        vi .env
    else
        echo "Please edit .env manually and add your NVIDIA_API_KEY"
        echo "Get your API key from: https://build.nvidia.com/"
        read -p "Press Enter when ready to continue..."
    fi
fi

# Check if NVIDIA_API_KEY is set
if grep -q "your_nvidia_api_key_here" .env; then
    echo -e "${RED}✗ NVIDIA_API_KEY is not configured in .env${NC}"
    echo "Please get your API key from: https://build.nvidia.com/"
    exit 1
fi

echo -e "${GREEN}✓ Environment configured${NC}"
echo ""

# Create uploads directory
echo "Creating directories..."
mkdir -p backend/uploads
mkdir -p infrastructure/monitoring
echo -e "${GREEN}✓ Directories created${NC}"
echo ""

# Ask user what to do
echo "What would you like to do?"
echo "1) Start all services (Full stack)"
echo "2) Start only databases (PostgreSQL, Qdrant, Redis)"
echo "3) Start backend only"
echo "4) Start frontend only"
echo "5) View logs"
echo "6) Stop all services"
echo "7) Clean up (remove all containers and volumes)"
echo ""
read -p "Enter your choice (1-7): " choice

case $choice in
    1)
        echo ""
        echo "Starting all services..."
        docker-compose up -d
        echo ""
        echo -e "${GREEN}✓ All services started${NC}"
        echo ""
        echo "Services are now running:"
        echo "  • Backend API:     http://localhost:8000"
        echo "  • API Docs:        http://localhost:8000/docs"
        echo "  • Frontend:        http://localhost:3000"
        echo "  • Prometheus:      http://localhost:9090"
        echo "  • Grafana:         http://localhost:3001 (admin/admin)"
        echo "  • Jaeger:          http://localhost:16686"
        echo "  • Flower (Celery): http://localhost:5555"
        echo ""
        echo "Waiting for services to be healthy..."
        sleep 10
        
        # Check health
        if curl -f http://localhost:8000/health > /dev/null 2>&1; then
            echo -e "${GREEN}✓ Backend is healthy${NC}"
        else
            echo -e "${YELLOW}⚠ Backend is starting up, please wait...${NC}"
        fi
        ;;
        
    2)
        echo ""
        echo "Starting databases..."
        docker-compose up -d postgres qdrant redis
        echo -e "${GREEN}✓ Databases started${NC}"
        ;;
        
    3)
        echo ""
        echo "Starting backend..."
        docker-compose up -d postgres qdrant redis
        sleep 5
        docker-compose up -d backend
        echo -e "${GREEN}✓ Backend started${NC}"
        echo "Backend API: http://localhost:8000"
        ;;
        
    4)
        echo ""
        echo "Starting frontend..."
        docker-compose up -d frontend
        echo -e "${GREEN}✓ Frontend started${NC}"
        echo "Frontend: http://localhost:3000"
        ;;
        
    5)
        echo ""
        echo "Showing logs (Ctrl+C to exit)..."
        docker-compose logs -f
        ;;
        
    6)
        echo ""
        echo "Stopping all services..."
        docker-compose down
        echo -e "${GREEN}✓ All services stopped${NC}"
        ;;
        
    7)
        echo ""
        read -p "⚠ This will remove all containers and volumes. Are you sure? (yes/no): " confirm
        if [ "$confirm" = "yes" ]; then
            echo "Cleaning up..."
            docker-compose down -v
            echo -e "${GREEN}✓ Cleanup complete${NC}"
        else
            echo "Cleanup cancelled"
        fi
        ;;
        
    *)
        echo -e "${RED}Invalid choice${NC}"
        exit 1
        ;;
esac

echo ""
echo "=========================================="

# If services were started, provide helpful commands
if [ "$choice" -eq 1 ] || [ "$choice" -eq 3 ]; then
    echo ""
    echo "Useful commands:"
    echo "  • View logs:          docker-compose logs -f backend"
    echo "  • Check status:       docker-compose ps"
    echo "  • Restart service:    docker-compose restart backend"
    echo "  • Stop all:           docker-compose down"
    echo "  • Update code:        git pull && docker-compose up -d --build"
    echo ""
    echo "Test the API:"
    echo "  curl http://localhost:8000/health"
    echo ""
    echo "Or visit the interactive docs:"
    echo "  http://localhost:8000/docs"
    echo ""
fi

echo "For more information, see:"
echo "  • README.md"
echo "  • docs/DEPLOYMENT.md"
echo "  • PROJECT_SUMMARY.md"
echo ""
