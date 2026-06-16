# System Architecture

## Overview

The NVIDIA AI Platform is a production-ready, microservices-based architecture designed for scalability, reliability, and security. The system leverages NVIDIA Nemotron as the primary LLM with comprehensive RAG capabilities.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Client Layer                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ Web Frontend │  │ Mobile App   │  │ API Clients  │          │
│  │  (React)     │  │  (Future)    │  │  (SDKs)      │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     API Gateway / Load Balancer                  │
│                         (Nginx / Kong)                           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Application Layer                           │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              FastAPI Backend (Python 3.11)               │   │
│  │  ┌───────────┐  ┌───────────┐  ┌────────────┐          │   │
│  │  │  Chat API │  │  RAG API  │  │  Admin API │          │   │
│  │  └───────────┘  └───────────┘  └────────────┘          │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│  Service Layer   │ │  Service Layer   │ │  Service Layer   │
│                  │ │                  │ │                  │
│ ┌──────────────┐ │ │ ┌──────────────┐ │ │ ┌──────────────┐ │
│ │ LLM Service  │ │ │ │ RAG Service  │ │ │ │Agent Service │ │
│ │  (Nemotron)  │ │ │ │(Embeddings)  │ │ │ │   (Tools)    │ │
│ └──────────────┘ │ │ └──────────────┘ │ │ └──────────────┘ │
│ ┌──────────────┐ │ │ ┌──────────────┐ │ │ ┌──────────────┐ │
│ │   Streaming  │ │ │ │  Chunking    │ │ │ │ Web Search   │ │
│ └──────────────┘ │ │ └──────────────┘ │ │ └──────────────┘ │
│ ┌──────────────┐ │ │ ┌──────────────┐ │ │ ┌──────────────┐ │
│ │ Rate Limit   │ │ │ │  Retrieval   │ │ │ │ Calculator   │ │
│ └──────────────┘ │ │ └──────────────┘ │ │ └──────────────┘ │
└──────────────────┘ └──────────────────┘ └──────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│   PostgreSQL     │ │   Qdrant         │ │      Redis       │
│  (Primary DB)    │ │  (Vector DB)     │ │   (Cache/Queue)  │
│                  │ │                  │ │                  │
│ • Users          │ │ • Document       │ │ • Sessions       │
│ • Conversations  │ │   Embeddings     │ │ • Rate Limits    │
│ • Documents      │ │ • Metadata       │ │ • Task Queue     │
│ • Analytics      │ │ • Similarity     │ │ • Pub/Sub        │
└──────────────────┘ └──────────────────┘ └──────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│   Monitoring     │ │     Tracing      │ │     Logging      │
│  (Prometheus)    │ │    (Jaeger)      │ │   (ELK Stack)    │
└──────────────────┘ └──────────────────┘ └──────────────────┘
```

## Component Details

### 1. API Gateway

**Technology**: Nginx / Kong

**Responsibilities**:
- Load balancing across backend instances
- SSL/TLS termination
- Rate limiting (first line)
- Request routing
- CORS handling
- API versioning support

**Configuration**:
- Health check endpoints monitoring
- Automatic failover
- Connection pooling
- Request/response transformation

### 2. FastAPI Backend

**Technology**: Python 3.11, FastAPI, Async I/O

**Core Components**:

#### 2.1 Authentication & Authorization
- JWT token-based authentication
- Role-Based Access Control (RBAC)
- Permission system
- API key support
- OAuth2 integration ready

#### 2.2 API Endpoints
- `/api/v1/auth` - Authentication
- `/api/v1/chat` - Chat completions
- `/api/v1/rag` - RAG queries
- `/api/v1/documents` - Document management
- `/api/v1/conversations` - Conversation history
- `/api/v1/users` - User management
- `/api/v1/analytics` - Usage analytics

#### 2.3 Middleware Stack
1. CORS middleware
2. GZip compression
3. Request timing
4. Prometheus metrics collection
5. Error handling
6. Security headers

### 3. LLM Service Layer

**Technology**: NVIDIA Nemotron via OpenAI-compatible API

**Features**:
- Multiple model support (Nemotron 340B, Mini 4B)
- Streaming and non-streaming responses
- Automatic retry with exponential backoff
- Rate limiting per user/API key
- Token counting and cost tracking
- Request/response logging
- Error handling and fallback strategies

**Models Supported**:
- `nvidia/nemotron-4-340b-instruct` - Main production model
- `nvidia/nemotron-mini-4b-instruct` - Faster, smaller model
- `meta/llama-3.1-70b-instruct` - Alternative model

### 4. RAG System

#### 4.1 Document Processing Pipeline

```
Document Upload → Validation → Parsing → Chunking → Embedding → Vector Storage
```

**Supported Formats**:
- PDF (via pypdf)
- DOCX (via python-docx)
- TXT (plain text)
- CSV (tabular data)

**Chunking Strategies**:
- Semantic chunking (paragraph-aware)
- Fixed-size with overlap
- Recursive chunking
- Token-aware chunking

**Chunk Size**: 1000 characters (configurable)
**Overlap**: 200 characters (configurable)

#### 4.2 Embedding Generation

**Model**: `nvidia/nv-embed-v1`
**Vector Size**: 1024 dimensions
**Batch Processing**: Up to 32 texts per request
**Caching**: In-memory with Redis backup

#### 4.3 Retrieval System

**Strategy**: Hybrid search
- Vector similarity (cosine)
- Keyword matching (optional)
- Metadata filtering

**Re-ranking**: Cross-encoder scoring
**Top-K**: 5 results (configurable)
**Similarity Threshold**: 0.7 (configurable)

### 5. Vector Database (Qdrant)

**Features**:
- High-performance vector similarity search
- HNSW indexing
- Metadata filtering
- Batch operations
- Persistent storage

**Collections**:
- `documents` - Main document embeddings
- `conversations` - Conversation embeddings (future)

### 6. Primary Database (PostgreSQL)

**Schema**:

```sql
-- Users Table
users (
    id UUID PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) DEFAULT 'user',
    permissions JSONB,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
)

-- Conversations Table
conversations (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    title VARCHAR(500),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB
)

-- Messages Table
messages (
    id UUID PRIMARY KEY,
    conversation_id UUID REFERENCES conversations(id),
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    tokens INTEGER,
    model VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB
)

-- Documents Table
documents (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    filename VARCHAR(500) NOT NULL,
    file_type VARCHAR(20) NOT NULL,
    file_size INTEGER NOT NULL,
    file_hash VARCHAR(64) UNIQUE,
    status VARCHAR(50) DEFAULT 'processing',
    chunk_count INTEGER,
    created_at TIMESTAMP DEFAULT NOW(),
    processed_at TIMESTAMP,
    metadata JSONB
)
```

### 7. Cache Layer (Redis)

**Use Cases**:
- Session storage
- Rate limiting counters
- Embedding cache
- Task queue (Celery)
- Pub/Sub for real-time updates

**Data Structures**:
- Strings: Simple key-value cache
- Hashes: Session data
- Sorted Sets: Rate limit windows
- Lists: Task queues
- Pub/Sub: Real-time notifications

### 8. Background Workers (Celery)

**Tasks**:
- Document processing
- Batch embedding generation
- Email notifications
- Analytics aggregation
- Cleanup tasks

**Configuration**:
- Redis as broker and result backend
- 4 worker processes
- Task retry on failure
- Task result expiration

### 9. Memory System

#### 9.1 Session Memory
- Short-term context (current conversation)
- Redis-backed, TTL: 1 hour
- Automatic cleanup

#### 9.2 Conversation Memory
- Message history per conversation
- PostgreSQL-backed
- Summarization after 10 messages
- Token window management

#### 9.3 Long-term Memory
- User preferences
- Frequently accessed information
- Learning from interactions

### 10. Agent Framework

**Architecture**:
```
User Query → Agent Planner → Tool Selection → Execution → Response
```

**Available Tools**:
- Web search (Bing/Google API)
- Calculator (Python eval sandbox)
- Database query (SQL generation)
- File analyzer
- Custom tool interface

**Workflow**:
1. Parse user intent
2. Select appropriate tools
3. Execute tools sequentially/parallel
4. Aggregate results
5. Generate final response

### 11. Monitoring & Observability

#### 11.1 Metrics (Prometheus)
- Request count by endpoint
- Response times (p50, p95, p99)
- Error rates
- LLM usage (tokens, cost)
- Database query performance
- Cache hit rates

#### 11.2 Tracing (Jaeger)
- Distributed request tracing
- Service dependencies
- Bottleneck identification
- Error propagation tracking

#### 11.3 Logging (ELK Stack)
- Structured JSON logging
- Log aggregation
- Full-text search
- Alert on error patterns

## Data Flow

### Chat Request Flow

```
1. Client sends POST /api/v1/chat
2. API Gateway routes to backend
3. JWT verification (security layer)
4. Rate limit check (Redis)
5. LLM service processes request
6. NVIDIA API call with retry logic
7. Response streaming (if enabled)
8. Store message in PostgreSQL
9. Update analytics in background
10. Return response to client
```

### RAG Query Flow

```
1. Client sends POST /api/v1/rag/query
2. Extract query and parameters
3. Generate query embedding (NVIDIA)
4. Vector search in Qdrant
   - Similarity search
   - Apply metadata filters
   - Re-rank results
5. Retrieve top-K chunks
6. Build context prompt
7. LLM completion with context
8. Format response with citations
9. Return to client
```

### Document Upload Flow

```
1. Client uploads document
2. Validate file (type, size)
3. Save to storage (local/S3)
4. Queue processing task (Celery)
5. Background worker:
   - Parse document (PDF/DOCX/etc)
   - Extract text and metadata
   - Chunk text (semantic/fixed)
   - Generate embeddings (batch)
   - Store in Qdrant
   - Update document status
6. Notify client (WebSocket/polling)
```

## Security Architecture

### Defense in Depth

**Layer 1: Network**
- TLS/SSL encryption
- Firewall rules
- DDoS protection
- Rate limiting

**Layer 2: Application**
- Input validation
- Output sanitization
- Prompt injection detection
- SQL injection prevention

**Layer 3: Authentication**
- JWT tokens (short-lived)
- Refresh tokens (long-lived)
- API keys (optional)
- OAuth2 support

**Layer 4: Authorization**
- Role-Based Access Control
- Permission checks
- Resource ownership validation

**Layer 5: Data**
- Password hashing (bcrypt)
- Encryption at rest
- Encryption in transit
- Secrets management (Vault)

**Layer 6: Monitoring**
- Audit logging
- Anomaly detection
- Alert on suspicious activity
- Security metrics

## Scalability Strategy

### Horizontal Scaling

**Backend Services**:
- Stateless design
- Multiple replicas (K8s)
- Load balancing
- Auto-scaling based on CPU/memory

**Databases**:
- PostgreSQL: Read replicas
- Qdrant: Sharding support
- Redis: Cluster mode

### Vertical Scaling

**When to use**:
- Database primary instance
- Vector database for large datasets
- High-memory caching

### Performance Optimization

**Caching Strategy**:
- L1: In-memory (Python)
- L2: Redis
- L3: Database query cache

**Connection Pooling**:
- PostgreSQL: 20-50 connections
- Redis: 10-20 connections
- HTTP: Keep-alive enabled

**Async I/O**:
- FastAPI async endpoints
- AsyncIO for I/O operations
- Concurrent request handling

## Disaster Recovery

### Backup Strategy

**PostgreSQL**:
- Daily full backups
- Continuous WAL archiving
- Point-in-time recovery
- Retention: 30 days

**Qdrant**:
- Snapshot backups (daily)
- Stored in object storage
- Retention: 30 days

**Redis**:
- RDB snapshots (hourly)
- AOF for durability
- Not critical (can rebuild)

### High Availability

**Database**:
- Primary-replica setup
- Automatic failover
- Health checks

**Application**:
- Multiple replicas
- Readiness probes
- Liveness probes
- Rolling updates

## Cost Optimization

### LLM Usage
- Token counting
- Cost tracking per request
- User quotas
- Model selection based on complexity

### Infrastructure
- Auto-scaling (scale down during low traffic)
- Spot instances for workers
- Reserved instances for stable workloads
- CDN for static assets

### Storage
- Lifecycle policies (archive old data)
- Compression
- Deduplication (file hashes)

## Future Enhancements

1. **Multi-tenancy**: Isolated data per organization
2. **Fine-tuning**: Custom model training
3. **Advanced Agents**: Multi-agent collaboration
4. **Real-time collaboration**: WebSocket-based chat
5. **Mobile apps**: iOS and Android
6. **Voice interface**: Speech-to-text integration
7. **Advanced analytics**: ML-powered insights
8. **Plugin system**: Third-party integrations
