#!/bin/bash

# NASA Earth Dashboard Deployment Script
# This script handles deployment for different environments

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
ENVIRONMENT="development"
BUILD_ONLY=false
SKIP_TESTS=false
FORCE_REBUILD=false

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -e, --environment ENV    Set environment (development|production) [default: development]"
    echo "  -b, --build-only         Only build images, don't start services"
    echo "  -s, --skip-tests         Skip running tests before deployment"
    echo "  -f, --force-rebuild      Force rebuild of all images"
    echo "  -h, --help              Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                                    # Deploy development environment"
    echo "  $0 -e production                     # Deploy production environment"
    echo "  $0 -e production -b                  # Build production images only"
    echo "  $0 -f                                # Force rebuild all images"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -b|--build-only)
            BUILD_ONLY=true
            shift
            ;;
        -s|--skip-tests)
            SKIP_TESTS=true
            shift
            ;;
        -f|--force-rebuild)
            FORCE_REBUILD=true
            shift
            ;;
        -h|--help)
            show_usage
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Validate environment
if [[ "$ENVIRONMENT" != "development" && "$ENVIRONMENT" != "production" ]]; then
    print_error "Invalid environment: $ENVIRONMENT. Must be 'development' or 'production'"
    exit 1
fi

print_status "Starting deployment for $ENVIRONMENT environment..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    print_error "Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if required environment files exist
if [[ "$ENVIRONMENT" == "production" ]]; then
    if [[ ! -f ".env.production" ]]; then
        print_error "Production environment file (.env.production) not found!"
        print_warning "Please create .env.production with required API keys"
        exit 1
    fi
    ENV_FILE=".env.production"
else
    if [[ ! -f ".env" ]]; then
        print_warning "Development environment file (.env) not found!"
        print_warning "Using default values. Create .env file for custom configuration."
    fi
    ENV_FILE=".env"
fi

# Load environment variables
if [[ -f "$ENV_FILE" ]]; then
    print_status "Loading environment variables from $ENV_FILE"
    export $(grep -v '^#' "$ENV_FILE" | xargs)
fi

# Validate required environment variables for production
if [[ "$ENVIRONMENT" == "production" ]]; then
    required_vars=("NASA_API_KEY" "GEMINI_API_KEY")
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var}" ]]; then
            print_error "Required environment variable $var is not set!"
            exit 1
        fi
    done
fi

# Run tests unless skipped
if [[ "$SKIP_TESTS" == false ]]; then
    print_status "Running tests..."
    
    # Backend tests
    print_status "Running backend tests..."
    cd backend
    if command -v python3 &> /dev/null; then
        python3 -m pytest tests/ -v --tb=short
    else
        print_warning "Python3 not found, skipping backend tests"
    fi
    cd ..
    
    # Frontend tests
    print_status "Running frontend tests..."
    cd frontend
    if command -v npm &> /dev/null && [[ -f "package.json" ]]; then
        npm test -- --run --coverage
    else
        print_warning "npm not found or package.json missing, skipping frontend tests"
    fi
    cd ..
    
    print_success "All tests passed!"
fi

# Set Docker Compose file based on environment
if [[ "$ENVIRONMENT" == "production" ]]; then
    COMPOSE_FILE="docker-compose.prod.yml"
else
    COMPOSE_FILE="docker-compose.yml"
fi

# Build options
BUILD_ARGS=""
if [[ "$FORCE_REBUILD" == true ]]; then
    BUILD_ARGS="--no-cache"
fi

# Stop existing services
print_status "Stopping existing services..."
docker-compose -f "$COMPOSE_FILE" down

# Build images
print_status "Building Docker images..."
docker-compose -f "$COMPOSE_FILE" build $BUILD_ARGS

if [[ "$BUILD_ONLY" == true ]]; then
    print_success "Images built successfully!"
    print_status "To start services, run: docker-compose -f $COMPOSE_FILE up -d"
    exit 0
fi

# Start services
print_status "Starting services..."
docker-compose -f "$COMPOSE_FILE" up -d

# Wait for services to be healthy
print_status "Waiting for services to be healthy..."
sleep 10

# Check service health
print_status "Checking service health..."

# Check backend health
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    print_success "Backend service is healthy"
else
    print_error "Backend service health check failed"
    docker-compose -f "$COMPOSE_FILE" logs backend
    exit 1
fi

# Check frontend health (different port for dev vs prod)
if [[ "$ENVIRONMENT" == "production" ]]; then
    FRONTEND_PORT=80
else
    FRONTEND_PORT=3000
fi

if curl -f http://localhost:$FRONTEND_PORT/health > /dev/null 2>&1; then
    print_success "Frontend service is healthy"
else
    print_error "Frontend service health check failed"
    docker-compose -f "$COMPOSE_FILE" logs frontend
    exit 1
fi

# Show deployment summary
print_success "Deployment completed successfully!"
echo ""
echo "=== Deployment Summary ==="
echo "Environment: $ENVIRONMENT"
echo "Compose file: $COMPOSE_FILE"
echo ""
echo "=== Service URLs ==="
if [[ "$ENVIRONMENT" == "production" ]]; then
    echo "Frontend: http://localhost"
    echo "Backend API: http://localhost/api"
    echo "API Docs: http://localhost/api/docs"
else
    echo "Frontend: http://localhost:3000"
    echo "Backend API: http://localhost:8000/api"
    echo "API Docs: http://localhost:8000/docs"
fi
echo ""
echo "=== Useful Commands ==="
echo "View logs: docker-compose -f $COMPOSE_FILE logs -f"
echo "Stop services: docker-compose -f $COMPOSE_FILE down"
echo "Restart services: docker-compose -f $COMPOSE_FILE restart"
echo "View status: docker-compose -f $COMPOSE_FILE ps"
echo ""

# Show container status
print_status "Container status:"
docker-compose -f "$COMPOSE_FILE" ps