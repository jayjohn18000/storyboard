#!/usr/bin/env bash
set -euo pipefail

# Smoke test script for Legal Sim services
# Tests basic connectivity and health of all services

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default timeout for health checks
TIMEOUT=${TIMEOUT:-30}
RETRY_INTERVAL=${RETRY_INTERVAL:-2}

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Wait for a service to be healthy
wait_for_service() {
    local service_name="$1"
    local url="$2"
    local max_attempts=$((TIMEOUT / RETRY_INTERVAL))
    local attempt=1

    log_info "Waiting for $service_name to be healthy at $url"
    
    while [ $attempt -le $max_attempts ]; do
        if curl -sf "$url" >/dev/null 2>&1; then
            log_success "$service_name is healthy"
            return 0
        fi
        
        log_info "Attempt $attempt/$max_attempts: $service_name not ready yet, waiting ${RETRY_INTERVAL}s..."
        sleep $RETRY_INTERVAL
        ((attempt++))
    done
    
    log_error "$service_name failed to become healthy within ${TIMEOUT}s"
    return 1
}

# Wait for Docker service to be healthy via docker-compose
wait_for_docker_service() {
    local service_name="$1"
    local max_attempts=$((TIMEOUT / RETRY_INTERVAL))
    local attempt=1

    log_info "Waiting for Docker service $service_name to be healthy"
    
    while [ $attempt -le $max_attempts ]; do
        local health_status=$(docker-compose ps --format json | jq -r ".[] | select(.Service==\"$service_name\") | .Health")
        
        if [ "$health_status" = "healthy" ]; then
            log_success "Docker service $service_name is healthy"
            return 0
        fi
        
        log_info "Attempt $attempt/$max_attempts: $service_name health status: $health_status, waiting ${RETRY_INTERVAL}s..."
        sleep $RETRY_INTERVAL
        ((attempt++))
    done
    
    log_error "Docker service $service_name failed to become healthy within ${TIMEOUT}s"
    return 1
}

# Test an endpoint and check response
test_endpoint() {
    local name="$1"
    local url="$2"
    local expected_status="${3:-200}"
    
    log_info "Testing $name endpoint: $url"
    
    local response
    local status_code
    
    if response=$(curl -s -w "%{http_code}" "$url" 2>/dev/null); then
        status_code="${response: -3}"
        response_body="${response%???}"
        
        if [ "$status_code" = "$expected_status" ]; then
            log_success "$name endpoint responded with $status_code"
            return 0
        else
            log_error "$name endpoint responded with $status_code (expected $expected_status)"
            echo "Response body: $response_body"
            return 1
        fi
    else
        log_error "Failed to connect to $name endpoint"
        return 1
    fi
}

# Main smoke test function
run_smoke_tests() {
    local failed_tests=0
    local total_tests=0
    
    log_info "Starting smoke tests for Legal Sim services..."
    
    # Change to project root
    cd "$PROJECT_ROOT"
    
    # Test infrastructure services first
    log_info "=== Testing Infrastructure Services ==="
    
    ((total_tests++))
    if wait_for_docker_service "postgres"; then
        log_success "Postgres infrastructure check passed"
    else
        log_error "Postgres infrastructure check failed"
        ((failed_tests++))
    fi
    
    ((total_tests++))
    if wait_for_docker_service "redis"; then
        log_success "Redis infrastructure check passed"
    else
        log_error "Redis infrastructure check failed"
        ((failed_tests++))
    fi
    
    ((total_tests++))
    if wait_for_docker_service "minio"; then
        log_success "MinIO infrastructure check passed"
    else
        log_error "MinIO infrastructure check failed"
        ((failed_tests++))
    fi
    
    ((total_tests++))
    if wait_for_docker_service "temporal"; then
        log_success "Temporal infrastructure check passed"
    else
        log_error "Temporal infrastructure check failed"
        ((failed_tests++))
    fi
    
    # Test application services
    log_info "=== Testing Application Services ==="
    
    # API Gateway health
    ((total_tests++))
    if test_endpoint "API Gateway Health" "http://localhost:8000/health"; then
        log_success "API Gateway health check passed"
    else
        log_error "API Gateway health check failed"
        ((failed_tests++))
    fi
    
    # API Gateway readiness
    ((total_tests++))
    if test_endpoint "API Gateway Readiness" "http://localhost:8000/ready" "200"; then
        log_success "API Gateway readiness check passed"
    else
        log_warning "API Gateway readiness check failed (may be expected if upstreams are down)"
        # Don't increment failed_tests for readiness since upstreams may be down
    fi
    
    # Evidence Processor health
    ((total_tests++))
    if test_endpoint "Evidence Processor Health" "http://localhost:8001/health"; then
        log_success "Evidence Processor health check passed"
    else
        log_error "Evidence Processor health check failed"
        ((failed_tests++))
    fi
    
    # Storyboard Service health
    ((total_tests++))
    if test_endpoint "Storyboard Service Health" "http://localhost:8002/health"; then
        log_success "Storyboard Service health check passed"
    else
        log_error "Storyboard Service health check failed"
        ((failed_tests++))
    fi
    
    # Timeline Compiler health
    ((total_tests++))
    if test_endpoint "Timeline Compiler Health" "http://localhost:8003/health"; then
        log_success "Timeline Compiler health check passed"
    else
        log_error "Timeline Compiler health check failed"
        ((failed_tests++))
    fi
    
    # Test key API endpoints (basic connectivity)
    log_info "=== Testing API Endpoints ==="
    
    ((total_tests++))
    if test_endpoint "API Gateway Root" "http://localhost:8000/"; then
        log_success "API Gateway root endpoint check passed"
    else
        log_error "API Gateway root endpoint check failed"
        ((failed_tests++))
    fi
    
    ((total_tests++))
    if test_endpoint "API Docs" "http://localhost:8000/docs"; then
        log_success "API documentation endpoint check passed"
    else
        log_error "API documentation endpoint check failed"
        ((failed_tests++))
    fi
    
    # Summary
    log_info "=== Smoke Test Summary ==="
    log_info "Total tests: $total_tests"
    log_info "Failed tests: $failed_tests"
    log_info "Passed tests: $((total_tests - failed_tests))"
    
    if [ $failed_tests -eq 0 ]; then
        log_success "All smoke tests passed! 🎉"
        return 0
    else
        log_error "$failed_tests out of $total_tests tests failed"
        return 1
    fi
}

# Script usage
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -t, --timeout SECONDS    Timeout for health checks (default: 30)"
    echo "  -i, --interval SECONDS   Retry interval (default: 2)"
    echo "  -h, --help              Show this help message"
    echo ""
    echo "Environment variables:"
    echo "  TIMEOUT                 Same as --timeout"
    echo "  RETRY_INTERVAL          Same as --interval"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -t|--timeout)
            TIMEOUT="$2"
            shift 2
            ;;
        -i|--interval)
            RETRY_INTERVAL="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            usage
            exit 1
            ;;
    esac
done

# Check dependencies
if ! command -v curl >/dev/null 2>&1; then
    log_error "curl is required but not installed"
    exit 1
fi

if ! command -v docker-compose >/dev/null 2>&1; then
    log_error "docker-compose is required but not installed"
    exit 1
fi

if ! command -v jq >/dev/null 2>&1; then
    log_warning "jq is not installed - some checks may be less reliable"
fi

# Run the smoke tests
run_smoke_tests
