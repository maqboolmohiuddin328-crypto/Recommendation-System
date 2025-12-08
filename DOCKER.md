# Docker Deployment Guide

Complete guide for deploying the Recommendation System using Docker and Docker Compose.

## 📋 Prerequisites

- **Docker Desktop** (Windows/Mac) or **Docker Engine** (Linux)
- **Docker Compose** (included with Docker Desktop)
- **Git** (optional, for cloning)

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│           Nginx (Optional)              │
│         Reverse Proxy + SSL             │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│      FastAPI Application                │
│  - Recommendation Engine                │
│  - REST API Endpoints                   │
│  - Health Checks                        │
└──────────┬──────────────────┬───────────┘
           │                  │
    ┌──────▼──────┐    ┌─────▼─────┐
    │   Redis     │    │ Supabase  │
    │   Cache     │    │ (External)│
    └─────────────┘    └───────────┘
```

## 📦 Docker Files Overview

| File | Purpose |
|------|---------|
| `Dockerfile` | Development image definition |
| `Dockerfile.prod` | Production-optimized image |
| `docker-compose.yml` | Development services configuration |
| `docker-compose.prod.yml` | Production services with Nginx |
| `.dockerignore` | Files excluded from Docker build |
| `redis.conf` | Redis production configuration |
| `nginx.conf` | Nginx reverse proxy configuration |
| `deploy.sh` | Linux/Mac deployment script |
| `deploy.bat` | Windows deployment script |

## 🚀 Quick Start

### Windows

```powershell
# 1. Configure environment
copy .env.example .env
# Edit .env with your Supabase credentials

# 2. Start services
.\deploy.bat development up

# 3. Access application
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
```

### Linux/Mac

```bash
# 1. Make deploy script executable
chmod +x deploy.sh

# 2. Configure environment
cp .env.example .env
# Edit .env with your Supabase credentials

# 3. Start services
./deploy.sh development up

# 4. Access application
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
```

## 🔧 Configuration

### Environment Variables (.env)

```env
# Supabase Configuration (Required)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-anon-key

# Redis Configuration
REDIS_URL=redis://redis:6379

# Production Settings (Optional)
ENVIRONMENT=production
LOG_LEVEL=info
```

### Redis Configuration (redis.conf)

Key settings for production:

```conf
maxmemory 256mb              # Maximum memory usage
maxmemory-policy allkeys-lru # Eviction policy
appendonly yes               # Persistence enabled
requirepass YOUR_PASSWORD    # Set password (uncomment)
```

## 🎯 Development Deployment

### Using Docker Compose

**Start all services:**
```bash
docker-compose up -d
```

**View logs:**
```bash
docker-compose logs -f
```

**Stop services:**
```bash
docker-compose down
```

### Using Deployment Scripts

**Windows:**
```powershell
.\deploy.bat development up      # Start services
.\deploy.bat development logs    # View logs
.\deploy.bat development health  # Check health
.\deploy.bat development down    # Stop services
```

**Linux/Mac:**
```bash
./deploy.sh development up      # Start services
./deploy.sh development logs    # View logs
./deploy.sh development health  # Check health
./deploy.sh development down    # Stop services
```

## 🏭 Production Deployment

### Using Docker Compose

**Start production services:**
```bash
docker-compose -f docker-compose.prod.yml up -d
```

### Using Deployment Scripts

**Windows:**
```powershell
.\deploy.bat production build  # Build images
.\deploy.bat production up     # Start services
```

**Linux/Mac:**
```bash
./deploy.sh production build  # Build images
./deploy.sh production up     # Start services
```

### Production Features

The production setup includes:

- ✅ **Multi-stage builds** for smaller images
- ✅ **Non-root user** for security
- ✅ **Nginx reverse proxy** with rate limiting
- ✅ **Resource limits** (CPU/Memory)
- ✅ **Health checks** for all services
- ✅ **Logging configuration**
- ✅ **Redis persistence** with AOF
- ✅ **Security headers**

## 📊 Monitoring & Management

### Check Service Health

**Windows:**
```powershell
.\deploy.bat development health
```

**Linux/Mac:**
```bash
./deploy.sh development health
```

**Manual checks:**
```bash
# Application health
curl http://localhost:8000/api/v1/health

# Cache statistics
curl http://localhost:8000/api/v1/cache/stats

# Redis ping
docker-compose exec redis redis-cli ping
```

### View Logs

**All services:**
```bash
docker-compose logs -f
```

**Specific service:**
```bash
docker-compose logs -f app
docker-compose logs -f redis
```

**Last 100 lines:**
```bash
docker-compose logs --tail=100 app
```

### Access Container Shell

**Application container:**
```bash
docker-compose exec app /bin/bash
```

**Redis CLI:**
```bash
docker-compose exec redis redis-cli
```

### Service Status

```bash
docker-compose ps
```

## 🔄 Common Operations

### Restart Services

```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart app
docker-compose restart redis
```

### Rebuild Images

```bash
# Rebuild without cache
docker-compose build --no-cache

# Rebuild and restart
docker-compose up -d --build
```

### Update Application

```bash
# 1. Pull latest code
git pull

# 2. Rebuild and restart
docker-compose up -d --build
```

### Backup Redis Data

**Using deploy script:**
```bash
./deploy.sh development backup
```

**Manual backup:**
```bash
# Trigger save
docker-compose exec redis redis-cli BGSAVE

# Copy dump file
docker cp $(docker-compose ps -q redis):/data/dump.rdb ./backup/
```

### Restore Redis Data

```bash
# 1. Stop Redis
docker-compose stop redis

# 2. Copy backup file
docker cp ./backup/dump.rdb $(docker-compose ps -q redis):/data/

# 3. Start Redis
docker-compose start redis
```

### Clean Up

**Stop and remove containers:**
```bash
docker-compose down
```

**Remove volumes too:**
```bash
docker-compose down -v
```

**Remove everything (including images):**
```bash
docker-compose down -v --rmi all
```

**Using deploy script:**
```bash
./deploy.sh development clean
```

## 🔐 Security Best Practices

### 1. Use Secrets for Sensitive Data

**Docker Swarm secrets:**
```yaml
secrets:
  supabase_key:
    external: true

services:
  app:
    secrets:
      - supabase_key
```

### 2. Enable Redis Authentication

Edit `redis.conf`:
```conf
requirepass your_strong_password_here
```

Update `.env`:
```env
REDIS_URL=redis://:your_strong_password_here@redis:6379
```

### 3. Use HTTPS in Production

1. Obtain SSL certificates (Let's Encrypt)
2. Update `nginx.conf` with SSL configuration
3. Mount certificates as volumes

### 4. Network Security

```yaml
services:
  redis:
    networks:
      - backend  # Internal network only
  
  app:
    networks:
      - backend
      - frontend
```

### 5. Resource Limits

Already configured in `docker-compose.prod.yml`:
```yaml
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 4G
```

## 📈 Performance Tuning

### Redis Optimization

**Memory-optimized:**
```conf
maxmemory 256mb
maxmemory-policy allkeys-lru
```

**Performance-optimized:**
```conf
maxmemory 1gb
maxmemory-policy allkeys-lru
save ""  # Disable RDB for pure cache
```

### Application Scaling

**Horizontal scaling:**
```bash
docker-compose up -d --scale app=3
```

**Production with workers:**
```dockerfile
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### Nginx Caching

Already configured in `nginx.conf`:
- Proxy cache for static responses
- 5-minute cache for titles/recommendations
- Rate limiting (10 req/s per IP)

## 🐛 Troubleshooting

### Application won't start

**Check logs:**
```bash
docker-compose logs app
```

**Common issues:**
- Missing `.env` file
- Invalid Supabase credentials
- Port 8000 already in use

**Solutions:**
```bash
# Check if port is in use
netstat -ano | findstr :8000  # Windows
lsof -i :8000                 # Linux/Mac

# Use different port
docker-compose -f docker-compose.yml -f docker-compose.override.yml up -d
```

### Redis connection failed

**Check Redis status:**
```bash
docker-compose exec redis redis-cli ping
```

**Check Redis logs:**
```bash
docker-compose logs redis
```

**Verify connection string:**
```env
REDIS_URL=redis://redis:6379  # Use service name, not localhost
```

### Container keeps restarting

**Check health:**
```bash
docker-compose ps
docker inspect <container_id>
```

**View health check logs:**
```bash
docker inspect <container_id> | grep -A 10 Health
```

### Out of memory

**Check container memory:**
```bash
docker stats
```

**Increase limits in docker-compose.prod.yml:**
```yaml
deploy:
  resources:
    limits:
      memory: 8G  # Increase as needed
```

### Slow performance

**Check Redis hit rate:**
```bash
curl http://localhost:8000/api/v1/cache/stats
```

**Monitor resources:**
```bash
docker stats --no-stream
```

**Optimize Redis:**
- Increase maxmemory
- Review cache TTL settings
- Check for cache invalidation issues

## 🧪 Testing

### Run tests in container

```bash
# Run all tests
docker-compose exec app pytest

# Run specific test file
docker-compose exec app pytest tests/test_api.py

# With coverage
docker-compose exec app pytest --cov=.
```

### Load testing

```bash
# Using Apache Bench
ab -n 1000 -c 10 http://localhost:8000/api/v1/health

# Using wrk
wrk -t12 -c400 -d30s http://localhost:8000/api/v1/recommendations/profile123
```

## 🔄 CI/CD Integration

### GitHub Actions Example

```yaml
name: Docker Build and Deploy

on:
  push:
    branches: [main]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Build Docker image
        run: docker build -t recommendation-system .
      
      - name: Run tests
        run: docker-compose -f docker-compose.test.yml up --abort-on-container-exit
      
      - name: Push to registry
        run: |
          echo ${{ secrets.DOCKER_PASSWORD }} | docker login -u ${{ secrets.DOCKER_USERNAME }} --password-stdin
          docker push recommendation-system
```

## 📚 Additional Resources

### Docker Commands Reference

```bash
# Build
docker-compose build [service]
docker-compose build --no-cache

# Start
docker-compose up -d
docker-compose up -d --scale app=3

# Stop
docker-compose stop
docker-compose down
docker-compose down -v

# Logs
docker-compose logs -f [service]
docker-compose logs --tail=100

# Execute
docker-compose exec [service] [command]
docker-compose exec app /bin/bash

# Inspect
docker-compose ps
docker-compose top
docker stats
```

### Useful Docker Commands

```bash
# Remove unused images
docker image prune -a

# Remove unused volumes
docker volume prune

# System cleanup
docker system prune -a

# View disk usage
docker system df
```

## 🆘 Support

### Get Help

1. Check logs: `docker-compose logs`
2. Verify health: `curl http://localhost:8000/api/v1/cache/health`
3. Inspect containers: `docker-compose ps`
4. Check resources: `docker stats`

### Reporting Issues

Include in your report:
- Docker version: `docker --version`
- Compose version: `docker-compose --version`
- Service logs: `docker-compose logs`
- Environment: Development/Production

## 📖 Related Documentation

- [QUICKSTART.md](./QUICKSTART.md) - Redis caching quick start
- [REDIS_CACHING.md](./REDIS_CACHING.md) - Detailed caching documentation
- [.env.example](./.env.example) - Environment configuration

---

**Note:** Always test in development before deploying to production!
