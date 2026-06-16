"""
API version 1 router aggregation.
"""
from fastapi import APIRouter

# Import routers (to be created)
# from app.api.v1.endpoints import auth, chat, rag, documents, conversations, users, analytics

api_router = APIRouter()

# Include all endpoint routers
# api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
# api_router.include_router(chat.router, prefix="/chat", tags=["Chat"])
# api_router.include_router(rag.router, prefix="/rag", tags=["RAG"])
# api_router.include_router(documents.router, prefix="/documents", tags=["Documents"])
# api_router.include_router(conversations.router, prefix="/conversations", tags=["Conversations"])
# api_router.include_router(users.router, prefix="/users", tags=["Users"])
# api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])

# Temporary root endpoint for testing
@api_router.get("/")
async def api_root():
    """API version 1 root endpoint."""
    return {
        "version": "1.0",
        "endpoints": {
            "auth": "/api/v1/auth",
            "chat": "/api/v1/chat",
            "rag": "/api/v1/rag",
            "documents": "/api/v1/documents",
            "conversations": "/api/v1/conversations",
            "users": "/api/v1/users",
            "analytics": "/api/v1/analytics"
        }
    }
