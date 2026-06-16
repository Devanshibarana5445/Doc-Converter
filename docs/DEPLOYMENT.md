# Deployment Guide

## Prerequisites

### System Requirements

**Minimum (Development)**:
- CPU: 4 cores
- RAM: 8 GB
- Storage: 50 GB SSD
- OS: Linux (Ubuntu 22.04 LTS recommended) / macOS / Windows with WSL2

**Recommended (Production)**:
- CPU: 16+ cores
- RAM: 32+ GB
- Storage: 500 GB SSD
- OS: Linux (Ubuntu 22.04 LTS)

### Required Software

1. **Docker** (v24.0+)
   ```bash
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   ```

2. **Docker Compose** (v2.20+)
   ```bash
   sudo apt-get update
   sudo apt-get install docker-compose-plugin
   ```

3. **Kubernetes** (for production, v1.28+)
   - kubectl
   - helm (v3.12+)

4. **Python** (v3.11+)
   ```bash
   sudo apt-get install python3.11 python3.11-venv python3-pip
   ```

5. **Node.js** (v18+)
   ```bash
   curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
   sudo apt-get install -y nodejs
   ```

### API Keys

1. **NVIDIA API Key** (Required)
   - Register at: https://build.nvidia.com/
   - Get API key from: https://build.nvidia.com/explore/discover
   - Store securely

2. **Optional APIs**:
   - Web search API (Bing/Google)
   - Email service (SendGrid/AWS SES)
   - Monitoring (Sentry DSN)

## Local Development Setup

### 1. Clone Repository

```bash
git clone https://github.com/your-org/nvidia-ai-platform.git
cd nvidia-ai-platform
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your configuration:
```bash
# Required
NVIDIA_API_KEY=your_nvidia_api_key_here
SECRET_KEY=your_secret_key_here_min_32_chars
JWT_SECRET_KEY=your_jwt_secret_key_here_min_32_chars

# Database passwords
POSTGRES_PASSWORD=your_postgres_password
REDIS_PASSWORD=your_redis_password
```

Generate secure keys:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3. Start Services with Docker Compose

```bash
# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f backend

# Check health
curl http://localhost:8000/health
```

### 4. Initialize Database

```bash
# Run migrations
docker-compose exec backend alembic upgrade head

# Create admin user
docker-compose exec backend python -m app.scripts.create_admin
```

### 5. Access Services

- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Frontend**: http://localhost:3000
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3001 (admin/admin)
- **Jaeger**: http://localhost:16686
- **Flower (Celery)**: http://localhost:5555

## Production Deployment

### Option 1: Docker Compose (Small Scale)

#### 1. Prepare Production Server

```bash
# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo apt-get install docker-compose-plugin

# Setup firewall
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

#### 2. Configure Production Environment

```bash
# Clone repository
git clone https://github.com/your-org/nvidia-ai-platform.git
cd nvidia-ai-platform

# Create production .env
cp .env.example .env
nano .env  # Edit with production values
```

**Key Production Settings**:
```bash
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# Use strong passwords
POSTGRES_PASSWORD=<strong_random_password>
REDIS_PASSWORD=<strong_random_password>
SECRET_KEY=<strong_random_key>
JWT_SECRET_KEY=<strong_random_key>

# CORS
BACKEND_CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Database
POSTGRES_SERVER=postgres
DATABASE_POOL_SIZE=50
DATABASE_MAX_OVERFLOW=20

# Monitoring
SENTRY_DSN=your_sentry_dsn
PROMETHEUS_ENABLED=true
```

#### 3. SSL/TLS Setup

```bash
# Install Certbot
sudo apt-get install certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot certonly --standalone -d yourdomain.com -d www.yourdomain.com

# Copy certificates
sudo cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem ./infrastructure/nginx/ssl/
sudo cp /etc/letsencrypt/live/yourdomain.com/privkey.pem ./infrastructure/nginx/ssl/
```

#### 4. Start Production Stack

```bash
# Build and start
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

#### 5. Setup Auto-restart

```bash
# Create systemd service
sudo nano /etc/systemd/system/ai-platform.service
```

```ini
[Unit]
Description=NVIDIA AI Platform
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/nvidia-ai-platform
ExecStart=/usr/bin/docker-compose up -d
ExecStop=/usr/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start
sudo systemctl enable ai-platform
sudo systemctl start ai-platform
```

### Option 2: Kubernetes (Enterprise Scale)

#### 1. Prepare Kubernetes Cluster

**Using Cloud Provider**:
- AWS: EKS
- GCP: GKE
- Azure: AKS

**Or self-managed**:
```bash
# Install kubeadm, kubelet, kubectl
curl -s https://packages.cloud.google.com/apt/doc/apt-key.gpg | sudo apt-key add -
echo "deb https://apt.kubernetes.io/ kubernetes-xenial main" | sudo tee /etc/apt/sources.list.d/kubernetes.list
sudo apt-get update
sudo apt-get install -y kubelet kubeadm kubectl
```

#### 2. Install Helm

```bash
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
```

#### 3. Create Kubernetes Secrets

```bash
# Create namespace
kubectl create namespace ai-platform

# Create secrets
kubectl create secret generic api-secrets \
  --from-literal=nvidia-api-key=$NVIDIA_API_KEY \
  --from-literal=secret-key=$SECRET_KEY \
  --from-literal=jwt-secret-key=$JWT_SECRET_KEY \
  --namespace=ai-platform

kubectl create secret generic db-secrets \
  --from-literal=postgres-password=$POSTGRES_PASSWORD \
  --from-literal=redis-password=$REDIS_PASSWORD \
  --namespace=ai-platform
```

#### 4. Deploy Infrastructure

```bash
cd infrastructure/kubernetes

# Deploy PostgreSQL
kubectl apply -f postgres-statefulset.yaml
kubectl apply -f postgres-service.yaml

# Deploy Qdrant
kubectl apply -f qdrant-statefulset.yaml
kubectl apply -f qdrant-service.yaml

# Deploy Redis
kubectl apply -f redis-deployment.yaml
kubectl apply -f redis-service.yaml

# Wait for databases to be ready
kubectl wait --for=condition=ready pod -l app=postgres -n ai-platform --timeout=300s
```

#### 5. Deploy Application

```bash
# Deploy backend
kubectl apply -f backend-deployment.yaml
kubectl apply -f backend-service.yaml

# Deploy frontend
kubectl apply -f frontend-deployment.yaml
kubectl apply -f frontend-service.yaml

# Deploy ingress
kubectl apply -f ingress.yaml

# Check status
kubectl get pods -n ai-platform
kubectl get services -n ai-platform
```

#### 6. Setup Auto-scaling

```bash
# Horizontal Pod Autoscaler
kubectl apply -f hpa.yaml

# Verify HPA
kubectl get hpa -n ai-platform
```

#### 7. Configure Monitoring

```bash
# Install Prometheus Operator
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace

# Install Grafana dashboards
kubectl apply -f infrastructure/monitoring/grafana-dashboards/
```

## Database Management

### Migrations

```bash
# Create new migration
docker-compose exec backend alembic revision --autogenerate -m "description"

# Apply migrations
docker-compose exec backend alembic upgrade head

# Rollback one version
docker-compose exec backend alembic downgrade -1

# View migration history
docker-compose exec backend alembic history
```

### Backups

#### PostgreSQL Backup

```bash
# Manual backup
docker-compose exec postgres pg_dump -U postgres ai_platform > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore
docker-compose exec -T postgres psql -U postgres ai_platform < backup.sql

# Automated backup script
cat > backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/backups/postgres"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR
docker-compose exec -T postgres pg_dump -U postgres ai_platform | gzip > $BACKUP_DIR/backup_$TIMESTAMP.sql.gz
find $BACKUP_DIR -mtime +30 -delete
EOF

chmod +x backup.sh

# Add to cron (daily at 2 AM)
echo "0 2 * * * /path/to/backup.sh" | crontab -
```

#### Qdrant Backup

```bash
# Create snapshot
curl -X POST "http://localhost:6333/collections/documents/snapshots"

# Download snapshot
curl "http://localhost:6333/collections/documents/snapshots/{snapshot-name}" --output snapshot.tar

# Restore snapshot
curl -X PUT "http://localhost:6333/collections/documents/snapshots/upload" \
  --form "snapshot=@snapshot.tar"
```

## Monitoring & Alerts

### Setup Prometheus Alerts

Edit `infrastructure/monitoring/prometheus-alerts.yml`:

```yaml
groups:
  - name: ai_platform_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        annotations:
          summary: "High error rate detected"
          
      - alert: HighLatency
        expr: histogram_quantile(0.95, http_request_duration_seconds) > 2
        for: 5m
        annotations:
          summary: "High API latency detected"
          
      - alert: LLMCostSpike
        expr: rate(llm_cost_total[1h]) > 100
        for: 10m
        annotations:
          summary: "Unusual LLM cost increase"
```

### Setup Grafana Dashboards

```bash
# Import dashboards
curl -X POST http://admin:admin@localhost:3001/api/dashboards/db \
  -H "Content-Type: application/json" \
  -d @infrastructure/monitoring/grafana-dashboards/api-dashboard.json
```

## Performance Tuning

### Backend

1. **Worker Processes**:
   ```bash
   # In docker-compose.yml or K8s
   WORKERS=8  # CPU cores * 2
   ```

2. **Database Connection Pool**:
   ```bash
   DATABASE_POOL_SIZE=50
   DATABASE_MAX_OVERFLOW=20
   ```

3. **Redis Configuration**:
   ```bash
   # redis.conf
   maxmemory 4gb
   maxmemory-policy allkeys-lru
   ```

### Qdrant

```yaml
# In qdrant config
storage:
  storage_path: /qdrant/storage
  optimizers:
    memmap_threshold: 50000
  hnsw_config:
    m: 16
    ef_construct: 100
```

### PostgreSQL

```sql
-- postgresql.conf tuning
shared_buffers = 4GB
effective_cache_size = 12GB
maintenance_work_mem = 1GB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200
work_mem = 20MB
min_wal_size = 1GB
max_wal_size = 4GB
```

## Security Hardening

### 1. Network Security

```bash
# Configure firewall (UFW)
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### 2. Docker Security

```bash
# Run containers as non-root
# In Dockerfile
USER nonroot:nonroot

# Use secrets instead of environment variables
docker secret create nvidia_api_key nvidia_api_key.txt
```

### 3. SSL/TLS Configuration

```nginx
# nginx.conf
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers HIGH:!aNULL:!MD5;
ssl_prefer_server_ciphers on;
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
```

### 4. Rate Limiting

```python
# Adjust rate limits in .env
RATE_LIMIT_PER_MINUTE=100
RATE_LIMIT_PER_HOUR=5000
```

## Troubleshooting

### Common Issues

#### 1. Backend Won't Start

```bash
# Check logs
docker-compose logs backend

# Common causes:
# - Missing environment variables
# - Database connection failed
# - Port already in use

# Solutions:
docker-compose down
docker-compose up -d postgres qdrant redis
sleep 10
docker-compose up -d backend
```

#### 2. Database Connection Errors

```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Test connection
docker-compose exec postgres psql -U postgres -c "SELECT 1"

# Reset database
docker-compose down -v
docker-compose up -d
```

#### 3. Vector Database Not Responding

```bash
# Check Qdrant health
curl http://localhost:6333/health

# Restart Qdrant
docker-compose restart qdrant

# Check storage
df -h
```

#### 4. High Memory Usage

```bash
# Monitor containers
docker stats

# Adjust limits in docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
```

### Debug Mode

```bash
# Enable debug logging
export DEBUG=true
export LOG_LEVEL=DEBUG

# Restart services
docker-compose restart backend
```

## Upgrade Guide

### Minor Version Upgrade

```bash
# Pull latest code
git pull origin main

# Rebuild images
docker-compose build --no-cache

# Run migrations
docker-compose exec backend alembic upgrade head

# Restart services
docker-compose up -d
```

### Major Version Upgrade

```bash
# Backup databases first!
./backup.sh

# Read CHANGELOG.md for breaking changes

# Test in staging environment

# Apply to production
docker-compose down
git pull origin main
docker-compose build --no-cache
docker-compose up -d

# Verify
curl http://localhost:8000/health
```

## Rollback Procedure

```bash
# Identify previous version
git log --oneline

# Rollback code
git checkout <previous-commit>

# Rebuild
docker-compose build --no-cache

# Rollback database if needed
docker-compose exec backend alembic downgrade <revision>

# Restart
docker-compose up -d
```

## Health Checks

### Automated Monitoring

```bash
#!/bin/bash
# health-check.sh

ENDPOINTS=(
    "http://localhost:8000/health"
    "http://localhost:8000/health/ready"
    "http://localhost:6333/health"
)

for endpoint in "${ENDPOINTS[@]}"; do
    response=$(curl -s -o /dev/null -w "%{http_code}" $endpoint)
    if [ $response -ne 200 ]; then
        echo "ALERT: $endpoint is down (HTTP $response)"
        # Send alert (email, Slack, PagerDuty, etc.)
    fi
done
```

## Cost Optimization

### 1. Auto-scaling Policies

```yaml
# Kubernetes HPA
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: backend-hpa
spec:
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

### 2. Resource Requests/Limits

```yaml
resources:
  requests:
    cpu: 500m
    memory: 1Gi
  limits:
    cpu: 2000m
    memory: 4Gi
```

### 3. Database Connection Pooling

- Reuse connections
- Configure pool size based on load
- Use read replicas for queries

## Support

For issues and questions:
- GitHub Issues: https://github.com/your-org/nvidia-ai-platform/issues
- Documentation: https://docs.your-platform.com
- Email: support@your-platform.com

## Next Steps

After deployment:
1. ✅ Verify all services are healthy
2. ✅ Create admin user
3. ✅ Test API endpoints
4. ✅ Upload test documents
5. ✅ Configure monitoring alerts
6. ✅ Setup automated backups
7. ✅ Review security settings
8. ✅ Load testing
9. ✅ Document runbooks
10. ✅ Train operations team
