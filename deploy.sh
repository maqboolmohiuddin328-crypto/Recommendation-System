#!/bin/bash

# Docker Deployment Script for Recommendation System

set -e

echo "🚀 Recommendation System - Docker Deployment"
echo "=============================================="

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check if .env file exists
if [ ! -f .env ]; then
    print_warning ".env file not found!"
    print_info "Creating .env from .env.example..."
    
    if [ -f .env.example ]; then
        cp .env.example .env
        print_success ".env file created"
        print_warning "Please update .env file with your configuration before proceeding"
        exit 1
    else
        print_error ".env.example not found!"
        exit 1
    fi
fi

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Determine compose command
if docker compose version &> /dev/null; then
    COMPOSE_CMD="docker compose"
else
    COMPOSE_CMD="docker-compose"
fi

# Parse command line arguments
ENVIRONMENT=${1:-development}
COMMAND=${2:-up}

print_info "Environment: $ENVIRONMENT"
print_info "Command: $COMMAND"

# Set compose file based on environment
if [ "$ENVIRONMENT" == "production" ]; then
    COMPOSE_FILE="docker-compose.prod.yml"
else
    COMPOSE_FILE="docker-compose.yml"
fi

case $COMMAND in
    up)
        print_info "Starting services..."
        $COMPOSE_CMD -f $COMPOSE_FILE up -d
        print_success "Services started!"
        echo ""
        print_info "Application: http://localhost:8000"
        print_info "API Docs: http://localhost:8000/docs"
        print_info "Redis: localhost:6379"
        echo ""
        print_info "View logs: ./deploy.sh $ENVIRONMENT logs"
        ;;
        
    down)
        print_info "Stopping services..."
        $COMPOSE_CMD -f $COMPOSE_FILE down
        print_success "Services stopped!"
        ;;
        
    restart)
        print_info "Restarting services..."
        $COMPOSE_CMD -f $COMPOSE_FILE restart
        print_success "Services restarted!"
        ;;
        
    logs)
        print_info "Viewing logs (Ctrl+C to exit)..."
        $COMPOSE_CMD -f $COMPOSE_FILE logs -f
        ;;
        
    build)
        print_info "Building images..."
        $COMPOSE_CMD -f $COMPOSE_FILE build --no-cache
        print_success "Images built!"
        ;;
        
    ps)
        print_info "Service status:"
        $COMPOSE_CMD -f $COMPOSE_FILE ps
        ;;
        
    clean)
        print_warning "This will remove all containers, volumes, and images"
        read -p "Are you sure? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            print_info "Cleaning up..."
            $COMPOSE_CMD -f $COMPOSE_FILE down -v --rmi all
            print_success "Cleanup complete!"
        else
            print_info "Cleanup cancelled"
        fi
        ;;
        
    shell)
        print_info "Opening shell in app container..."
        $COMPOSE_CMD -f $COMPOSE_FILE exec app /bin/bash
        ;;
        
    redis-cli)
        print_info "Opening Redis CLI..."
        $COMPOSE_CMD -f $COMPOSE_FILE exec redis redis-cli
        ;;
        
    health)
        print_info "Checking service health..."
        echo ""
        
        # Check Redis
        if $COMPOSE_CMD -f $COMPOSE_FILE exec -T redis redis-cli ping &> /dev/null; then
            print_success "Redis is healthy"
        else
            print_error "Redis is unhealthy"
        fi
        
        # Check App
        if curl -f http://localhost:8000/api/v1/health &> /dev/null; then
            print_success "Application is healthy"
        else
            print_error "Application is unhealthy"
        fi
        
        # Check Cache
        echo ""
        print_info "Cache statistics:"
        curl -s http://localhost:8000/api/v1/cache/stats | python3 -m json.tool 2>/dev/null || print_warning "Unable to fetch cache stats"
        ;;
        
    backup)
        print_info "Creating backup..."
        BACKUP_DIR="backups/$(date +%Y%m%d_%H%M%S)"
        mkdir -p $BACKUP_DIR
        
        # Backup Redis data
        $COMPOSE_CMD -f $COMPOSE_FILE exec -T redis redis-cli BGSAVE
        sleep 2
        docker cp $($COMPOSE_CMD -f $COMPOSE_FILE ps -q redis):/data/dump.rdb $BACKUP_DIR/
        
        print_success "Backup created in $BACKUP_DIR"
        ;;
        
    *)
        echo "Usage: ./deploy.sh [environment] [command]"
        echo ""
        echo "Environments:"
        echo "  development (default) - Use docker-compose.yml"
        echo "  production           - Use docker-compose.prod.yml"
        echo ""
        echo "Commands:"
        echo "  up        - Start services (default)"
        echo "  down      - Stop services"
        echo "  restart   - Restart services"
        echo "  logs      - View logs"
        echo "  build     - Build images"
        echo "  ps        - Show service status"
        echo "  clean     - Remove all containers, volumes, and images"
        echo "  shell     - Open shell in app container"
        echo "  redis-cli - Open Redis CLI"
        echo "  health    - Check service health"
        echo "  backup    - Backup Redis data"
        echo ""
        echo "Examples:"
        echo "  ./deploy.sh development up"
        echo "  ./deploy.sh production build"
        echo "  ./deploy.sh development logs"
        ;;
esac
