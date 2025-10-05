# 🚀 NASA Earth Dashboard Deployment Guide

This guide covers deployment options for the NASA Earth Dashboard application, from local development to production environments.

## 📋 Table of Contents

- [Prerequisites](#prerequisites)
- [Environment Configuration](#environment-configuration)
- [Local Development](#local-development)
- [Docker Deployment](#docker-deployment)
- [Production Deployment](#production-deployment)
- [Cloud Deployment](#cloud-deployment)
- [Monitoring and Maintenance](#monitoring-and-maintenance)
- [Troubleshooting](#troubleshooting)

## 🔧 Prerequisites

### System Requirements

- **Docker** 20.10+ and Docker Compose 2.0+
- **Node.js** 18+ and npm (for local development)
- **Python** 3.11+ (for local development)
- **Git** for version control

### API Keys Required

1. **NASA API Key** (Free)
   - Visit: https://api.nasa.gov/
   - Sign up and generate an API key
   - No cost, but has rate limits

2. **Google Gemini API Key** (Free tier available)
   - Visit: https://makersuite.google.com/
   - Create a project and enable Gemini API
   - Generate an API key

3. **Firebase Project** (Optional, for user data)
   - Visit: https://console.firebase.google.com/
   - Create a new project
   - Enable Firestore database

## ⚙️ Environment Configuration

### 1. Backend Configuration

Copy the example environment file:
```bash
cp .env.example .env
```

Edit `.env` with your API keys:
```env
# Required
NASA_API_KEY=your_nasa_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here

# Optional
FIREBASE_PROJECT_ID=your_firebase_project_id
ENVIRONMENT=development
LOG_LEVEL=INFO
```

### 2. Frontend Configuration

```bash
cd frontend
cp .env.example .env.local
```

Edit `.env.local`:
```env
REACT_APP_API_BASE_URL=http://localhost:8000/api
REACT_APP_ENVIRONMENT=development
```

## 🏠 Local Development

### Option 1: Native Development

#### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Setup
```bash
cd frontend
npm install
npm start
```

### Option 2: Docker Development

```bash
# Start all services
docker-compose up --build

# Or run in background
docker-compose up -d --build
```

Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## 🐳 Docker Deployment

### Development Environment

```bash
# Build and start services
docker-compose up --build -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Production Environment

```bash
# Create production environment file
cp .env.production.example .env.production
# Edit .env.production with your production values

# Deploy to production
docker-compose -f docker-compose.prod.yml up --build -d
```

### Using the Deployment Script

The included deployment script automates the process:

```bash
# Development deployment
./deploy.sh

# Production deployment
./deploy.sh -e production

# Build only (no start)
./deploy.sh -e production -b

# Force rebuild all images
./deploy.sh -f

# Skip tests
./deploy.sh -s
```

## 🌐 Production Deployment

### 1. Server Setup

#### Minimum Requirements
- **CPU**: 2 cores
- **RAM**: 4GB
- **Storage**: 20GB SSD
- **OS**: Ubuntu 20.04+ or similar Linux distribution

#### Install Dependencies
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 2. Application Deployment

```bash
# Clone repository
git clone https://github.com/your-username/nasa-earth-dashboard.git
cd nasa-earth-dashboard

# Configure production environment
cp .env.production.example .env.production
nano .env.production  # Edit with your values

# Deploy
./deploy.sh -e production
```

### 3. SSL/HTTPS Setup

#### Using Let's Encrypt (Recommended)

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Auto-renewal (add to crontab)
echo "0 12 * * * /usr/bin/certbot renew --quiet" | sudo crontab -
```

#### Manual SSL Certificate

1. Place your SSL certificate files in `nginx/ssl/`
2. Update `docker-compose.prod.yml` to mount the SSL directory
3. Configure nginx to use HTTPS

### 4. Reverse Proxy Configuration

Create `nginx/nginx.conf` for production:

```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;

    location / {
        proxy_pass http://frontend:80;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /api/ {
        proxy_pass http://backend:8000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## ☁️ Cloud Deployment

### AWS Deployment

#### Using AWS ECS

1. **Create ECS Cluster**
```bash
aws ecs create-cluster --cluster-name nasa-dashboard
```

2. **Build and Push Images**
```bash
# Build images
docker build -t nasa-dashboard-backend ./backend
docker build -t nasa-dashboard-frontend ./frontend

# Tag for ECR
docker tag nasa-dashboard-backend:latest 123456789012.dkr.ecr.us-east-1.amazonaws.com/nasa-dashboard-backend:latest
docker tag nasa-dashboard-frontend:latest 123456789012.dkr.ecr.us-east-1.amazonaws.com/nasa-dashboard-frontend:latest

# Push to ECR
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/nasa-dashboard-backend:latest
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/nasa-dashboard-frontend:latest
```

3. **Create Task Definition**
```json
{
  "family": "nasa-dashboard",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "123456789012.dkr.ecr.us-east-1.amazonaws.com/nasa-dashboard-backend:latest",
      "portMappings": [{"containerPort": 8000}],
      "environment": [
        {"name": "NASA_API_KEY", "value": "your-key"},
        {"name": "GEMINI_API_KEY", "value": "your-key"}
      ]
    }
  ]
}
```

#### Using AWS App Runner

1. **Create apprunner.yaml**
```yaml
version: 1.0
runtime: docker
build:
  commands:
    build:
      - echo "Building NASA Dashboard"
run:
  runtime-version: latest
  command: gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
  network:
    port: 8000
    env: PORT
  env:
    - name: NASA_API_KEY
      value: "your-nasa-api-key"
    - name: GEMINI_API_KEY
      value: "your-gemini-api-key"
```

### Google Cloud Platform

#### Using Cloud Run

```bash
# Build and deploy backend
gcloud builds submit --tag gcr.io/PROJECT-ID/nasa-dashboard-backend ./backend
gcloud run deploy nasa-dashboard-backend --image gcr.io/PROJECT-ID/nasa-dashboard-backend --platform managed

# Build and deploy frontend
gcloud builds submit --tag gcr.io/PROJECT-ID/nasa-dashboard-frontend ./frontend
gcloud run deploy nasa-dashboard-frontend --image gcr.io/PROJECT-ID/nasa-dashboard-frontend --platform managed
```

### Digital Ocean

#### Using App Platform

Create `.do/app.yaml`:
```yaml
name: nasa-dashboard
services:
- name: backend
  source_dir: /backend
  github:
    repo: your-username/nasa-earth-dashboard
    branch: main
  run_command: gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
  environment_slug: python
  instance_count: 1
  instance_size_slug: basic-xxs
  envs:
  - key: NASA_API_KEY
    value: your-nasa-api-key
  - key: GEMINI_API_KEY
    value: your-gemini-api-key

- name: frontend
  source_dir: /frontend
  github:
    repo: your-username/nasa-earth-dashboard
    branch: main
  build_command: npm run build
  run_command: npx serve -s build -l $PORT
  environment_slug: node-js
  instance_count: 1
  instance_size_slug: basic-xxs
```

## 📊 Monitoring and Maintenance

### Health Checks

The application includes built-in health check endpoints:

- **Backend**: `GET /health`
- **Frontend**: `GET /health`

### Logging

Logs are available through Docker:

```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f frontend

# View logs with timestamps
docker-compose logs -f -t
```

### Monitoring Setup

#### Using Prometheus and Grafana

1. **Add monitoring to docker-compose.yml**
```yaml
services:
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml

  grafana:
    image: grafana/grafana
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
```

2. **Configure Prometheus** (`monitoring/prometheus.yml`)
```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'nasa-dashboard-backend'
    static_configs:
      - targets: ['backend:8000']
```

### Backup Strategy

#### Database Backups (if using external database)
```bash
# PostgreSQL backup
docker exec postgres_container pg_dump -U username dbname > backup.sql

# Restore
docker exec -i postgres_container psql -U username dbname < backup.sql
```

#### Application Data Backups
```bash
# Backup logs and data
docker run --rm -v nasa-dashboard_backend_logs:/data -v $(pwd):/backup alpine tar czf /backup/logs-backup.tar.gz /data
```

### Updates and Maintenance

#### Rolling Updates
```bash
# Pull latest images
docker-compose pull

# Restart services one by one
docker-compose up -d --no-deps backend
docker-compose up -d --no-deps frontend
```

#### Database Migrations (if applicable)
```bash
# Run migrations
docker-compose exec backend python -m alembic upgrade head
```

## 🔧 Troubleshooting

### Common Issues

#### 1. API Keys Not Working
```bash
# Check environment variables
docker-compose exec backend env | grep API_KEY

# Test NASA API directly
curl "https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M&community=RE&longitude=-95.5&latitude=29.8&start=20220101&end=20220102&format=JSON&header=true&time-standard=LST"
```

#### 2. Services Not Starting
```bash
# Check service status
docker-compose ps

# View detailed logs
docker-compose logs backend
docker-compose logs frontend

# Check resource usage
docker stats
```

#### 3. Network Issues
```bash
# Check network connectivity
docker-compose exec backend ping frontend
docker-compose exec frontend ping backend

# Inspect networks
docker network ls
docker network inspect nasa-dashboard-network
```

#### 4. SSL Certificate Issues
```bash
# Check certificate validity
openssl x509 -in /path/to/cert.pem -text -noout

# Test SSL configuration
curl -I https://yourdomain.com
```

### Performance Optimization

#### 1. Enable Caching
```nginx
# Add to nginx configuration
location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg)$ {
    expires 1y;
    add_header Cache-Control "public, immutable";
}
```

#### 2. Database Optimization
```sql
-- Add indexes for frequently queried fields
CREATE INDEX idx_weather_data_location ON weather_data(latitude, longitude);
CREATE INDEX idx_weather_data_date ON weather_data(date);
```

#### 3. Resource Limits
```yaml
# Add to docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 1G
        reservations:
          cpus: '0.5'
          memory: 512M
```

### Getting Help

- **Documentation**: Check this guide and API documentation
- **Logs**: Always check application logs first
- **Health Checks**: Use `/health` endpoints to verify service status
- **Community**: Open an issue on GitHub for bugs or feature requests

## 📚 Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [React Deployment](https://create-react-app.dev/docs/deployment/)
- [Nginx Configuration](https://nginx.org/en/docs/)
- [Let's Encrypt](https://letsencrypt.org/getting-started/)

---

For more detailed information about specific deployment scenarios or troubleshooting, please refer to the individual service documentation or open an issue on GitHub.