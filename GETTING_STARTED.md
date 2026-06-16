# Getting Started with NVIDIA AI Platform

Welcome! This guide will help you get the platform running in **under 10 minutes**.

## 🎯 What You'll Have Running

After completing this guide:
- ✅ Complete AI platform with NVIDIA Nemotron LLM
- ✅ REST API with authentication
- ✅ Document processing and RAG
- ✅ Web interface
- ✅ Monitoring dashboards
- ✅ Vector database for embeddings

## 📋 Prerequisites

### Required (5 minutes to install)

1. **Docker Desktop** (v24.0+)
   - Windows: https://docs.docker.com/desktop/install/windows-install/
   - Mac: https://docs.docker.com/desktop/install/mac-install/
   - Linux: https://docs.docker.com/engine/install/

2. **NVIDIA API Key** (Free - 2 minutes to get)
   - Visit: https://build.nvidia.com/
   - Sign in with NVIDIA account (or create one)
   - Click "Get API Key"
   - Copy your key (starts with `nvapi-`)

### Optional
- Git (for cloning the repo)
- Text editor (VS Code recommended)

## 🚀 Quick Start (5 minutes)

### Step 1: Get the Code

**Option A: Clone with Git**
```bash
git clone https://github.com/your-org/nvidia-ai-platform.git
cd nvidia-ai-platform
```

**Option B: Download ZIP**
1. Download the project ZIP
2. Extract to a folder
3. Open terminal in that folder

### Step 2: Configure Environment

**On Windows:**
```cmd
copy .env.example .env
notepad .env
```

**On Mac/Linux:**
```bash
cp .env.example .env
nano .env
```

**Edit the .env file:**
1. Find the line: `NVIDIA_API_KEY=your_nvidia_api_key_here`
2. Replace `your_nvidia_api_key_here` with your actual API key
3. Save and close (Ctrl+O, Enter, Ctrl+X in nano)

**That's it!** All other defaults are fine for getting started.

### Step 3: Start the Platform

**Option A: Using the Start Script (Recommended)**
```bash
# On Mac/Linux
chmod +x start.sh
./start.sh

# On Windows (Git Bash)
bash start.sh
```

Follow the interactive menu (choose option 1).

**Option B: Using Docker Compose**
```bash
docker-compose up -d
```

**Option C: Using Make**
```bash
make quick-start
```

### Step 4: Wait for Services (2-3 minutes)

The platform will:
1. Download Docker images (first time only)
2. Start PostgreSQL, Qdrant, Redis
3. Start backend API
4. Start frontend
5. Initialize databases

Watch the startup:
```bash
docker-compose logs -f backend
```

Wait for: `Application startup complete`

### Step 5: Verify It's Working

**Check Health:**
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "development"
}
```

## 🎉 You're Done! Now What?

### Access Your Platform

Open these URLs in your browser:

| Service | URL | Purpose |
|---------|-----|---------|
| 🌐 **Frontend** | http://localhost:3000 | Web interface |
| 🔧 **API Docs** | http://localhost:8000/docs | Interactive API documentation |
| 📊 **Grafana** | http://localhost:3001 | Monitoring dashboards (admin/admin) |
| 📈 **Prometheus** | http://localhost:9090 | Metrics |
| 🔍 **Jaeger** | http://localhost:16686 | Request tracing |

### Try Your First API Call

#### 1. Register a User
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "demo@example.com",
    "password": "Demo123!@#",
    "full_name": "Demo User"
  }'
```

#### 2. Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "demo@example.com",
    "password": "Demo123!@#"
  }'
```

Copy the `access_token` from the response.

#### 3. Send a Chat Message
```bash
curl -X POST http://localhost:8000/api/v1/chat/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "Explain quantum computing in simple terms"}
    ]
  }'
```

**🎊 Congratulations!** You just used NVIDIA Nemotron through your own AI platform!

## 📚 Next Steps

### Learn the Platform

1. **Explore the API**
   - Open http://localhost:8000/docs
   - Try different endpoints interactively
   - See request/response examples

2. **Read the Documentation**
   - [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - What's been built
   - [ARCHITECTURE.md](docs/ARCHITECTURE.md) - How it works
   - [INDEX.md](INDEX.md) - Find any file quickly

3. **Understand the Code**
   - Start with `backend/app/main.py` - Main application
   - Check `backend/app/api/v1/endpoints/chat.py` - Chat endpoint
   - Review `backend/app/services/llm/nemotron_client.py` - LLM client

### Try Advanced Features

#### Upload a Document
```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@/path/to/document.pdf"
```

#### Query with RAG
```bash
curl -X POST http://localhost:8000/api/v1/rag/query \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What does the document say about X?",
    "top_k": 5
  }'
```

#### Stream Responses
```bash
curl -X POST http://localhost:8000/api/v1/chat/stream \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "Write a short story"}
    ]
  }'
```

### Develop Your Own Features

1. **Add a Custom Endpoint**
   - Create file: `backend/app/api/v1/endpoints/myendpoint.py`
   - Add schema: `backend/app/schemas/myschema.py`
   - Register in: `backend/app/api/v1/api.py`

2. **Create a Frontend Component**
   - Add component: `frontend/src/components/MyComponent.tsx`
   - Add route in: `frontend/src/App.tsx`

3. **Add a Database Model**
   - Create model: `backend/app/models/mymodel.py`
   - Generate migration: `make db-migration MSG="add_my_table"`
   - Apply migration: `make db-migrate`

## 🛠️ Common Commands

### Daily Use
```bash
# Start services
make start

# Stop services
make stop

# View logs
make logs

# Check status
make status

# Restart
make restart
```

### Development
```bash
# Run tests
make test

# Format code
make format

# Check code quality
make lint

# Open database shell
make db-shell
```

### Troubleshooting
```bash
# Check health
make health

# View backend logs
make logs-backend

# Restart a service
docker-compose restart backend

# Clean and restart
make clean
make start
```

## 🐛 Troubleshooting

### Issue: "Connection refused" errors

**Solution:**
```bash
# Wait a bit longer for services to start
docker-compose logs backend

# Or restart services
docker-compose restart backend
```

### Issue: "NVIDIA_API_KEY" error

**Solution:**
1. Check your `.env` file has the API key
2. Restart services:
   ```bash
   docker-compose down
   docker-compose up -d
   ```

### Issue: Port already in use

**Solution:**
```bash
# Stop the conflicting service or change ports in docker-compose.yml
# For example, to stop PostgreSQL on your system:
sudo systemctl stop postgresql
```

### Issue: Out of disk space

**Solution:**
```bash
# Clean up Docker
docker system prune -a --volumes

# Then restart
make start
```

### Issue: Services won't start

**Solution:**
```bash
# Check Docker is running
docker ps

# View all logs
docker-compose logs

# Clean start
docker-compose down -v
docker-compose up -d
```

## 💡 Tips for Success

### Performance Tips
1. **Allocate More Memory to Docker**
   - Docker Desktop → Settings → Resources
   - Recommended: 8GB RAM minimum

2. **Use SSD Storage**
   - Significantly faster for database operations

3. **Close Unnecessary Applications**
   - Free up system resources

### Development Tips
1. **Use the Interactive API Docs**
   - http://localhost:8000/docs
   - Try APIs without writing code

2. **Enable Hot Reload**
   - Backend: Automatic with Docker Compose
   - Frontend: `cd frontend && npm start`

3. **Monitor Resources**
   - `docker stats`
   - Grafana at http://localhost:3001

### Security Tips
1. **Change Default Passwords**
   - Update `.env` for production
   - Generate strong secrets: `openssl rand -base64 32`

2. **Don't Commit Secrets**
   - `.env` is in `.gitignore`
   - Never commit API keys

3. **Use Environment-Specific Configs**
   - `.env.development`
   - `.env.staging`
   - `.env.production`

## 📖 Learning Resources

### Official Documentation
- **NVIDIA API**: https://docs.api.nvidia.com/
- **FastAPI**: https://fastapi.tiangolo.com/
- **React**: https://react.dev/
- **Docker**: https://docs.docker.com/

### Project Documentation
- **Architecture**: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **Security**: [docs/SECURITY.md](docs/SECURITY.md)
- **Deployment**: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
- **Implementation Plan**: [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md)

### Tutorials in This Project
1. Backend: Check `backend/app/api/v1/endpoints/chat.py`
2. LLM Integration: See `backend/app/services/llm/nemotron_client.py`
3. RAG Pipeline: Review `backend/app/services/rag/ingestion.py`

## 🎯 What to Build Next

### Beginner Projects
1. **Custom Greeting Endpoint**
   - Add endpoint that returns personalized greeting
   - Use user's name from token

2. **Conversation History Page**
   - Frontend component to list conversations
   - Show messages for each conversation

3. **Document Upload UI**
   - Drag-and-drop component
   - Progress indicator

### Intermediate Projects
1. **RAG Enhancement**
   - Add metadata filters
   - Implement re-ranking
   - Add citation display

2. **Analytics Dashboard**
   - Token usage over time
   - Cost tracking
   - User activity

3. **Memory System**
   - Session memory
   - Conversation summarization
   - Long-term preferences

### Advanced Projects
1. **Agent Framework**
   - Tool calling system
   - Multi-step reasoning
   - Web search integration

2. **Fine-tuning Pipeline**
   - Data collection
   - Training scripts
   - Model deployment

3. **Multi-tenancy**
   - Organization isolation
   - Team management
   - Resource quotas

## 🤝 Getting Help

### When You're Stuck

1. **Check the Logs**
   ```bash
   make logs-backend
   ```

2. **Review Documentation**
   - Start with [INDEX.md](INDEX.md) to find relevant docs

3. **Check Health**
   ```bash
   make health
   ```

4. **Search the Code**
   - Use your IDE's search
   - Look for similar examples

### Common Questions

**Q: Can I use a different LLM?**
A: Yes! Modify `backend/app/services/llm/nemotron_client.py` to use any OpenAI-compatible API.

**Q: How do I add authentication to frontend?**
A: See `docs/IMPLEMENTATION_PLAN.md` Phase 7.2 for frontend auth pattern.

**Q: Can I deploy this to production?**
A: Yes! See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for production deployment guide.

**Q: How do I add more document types?**
A: Add parsers in `backend/app/services/rag/ingestion.py` and update `ALLOWED_EXTENSIONS` in config.

**Q: Is this production-ready?**
A: Core infrastructure is production-ready. Add remaining endpoints and tests for full production use.

## 🎉 Success!

You now have:
- ✅ A running AI platform
- ✅ Knowledge of how to use it
- ✅ Understanding of the architecture
- ✅ Resources to build more

**Next**: Open http://localhost:8000/docs and explore the API!

---

**Need More Help?**
- Documentation: [INDEX.md](INDEX.md)
- Commands: `make help`
- Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

**Ready to Build?**
- Implementation Plan: [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md)
- Code Examples: Check `backend/app/api/` for patterns

Happy Building! 🚀
