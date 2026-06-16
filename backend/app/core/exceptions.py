"""
Custom exceptions for the AI platform.
Provides structured error handling across all services.
"""
from typing import Any, Dict, Optional
from fastapi import HTTPException, status


class BaseAPIException(HTTPException):
    """Base exception for API errors."""
    
    def __init__(
        self,
        status_code: int,
        detail: str,
        headers: Optional[Dict[str, Any]] = None
    ):
        super().__init__(status_code=status_code, detail=detail, headers=headers)


# Authentication & Authorization
class AuthenticationError(BaseAPIException):
    """Authentication failed."""
    def __init__(self, detail: str = "Authentication failed"):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


class AuthorizationError(BaseAPIException):
    """Authorization failed."""
    def __init__(self, detail: str = "Insufficient permissions"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class InvalidCredentialsError(AuthenticationError):
    """Invalid credentials provided."""
    def __init__(self):
        super().__init__(detail="Invalid email or password")


class TokenExpiredError(AuthenticationError):
    """JWT token has expired."""
    def __init__(self):
        super().__init__(detail="Token has expired")


class InvalidTokenError(AuthenticationError):
    """Invalid JWT token."""
    def __init__(self):
        super().__init__(detail="Invalid token")


# LLM Errors
class LLMError(BaseAPIException):
    """Base LLM error."""
    def __init__(self, detail: str = "LLM service error"):
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


class RateLimitError(BaseAPIException):
    """Rate limit exceeded."""
    def __init__(self, detail: str = "Rate limit exceeded"):
        super().__init__(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=detail)


class TokenLimitError(BaseAPIException):
    """Token limit exceeded."""
    def __init__(self, detail: str = "Token limit exceeded"):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class ModelNotAvailableError(LLMError):
    """Requested model is not available."""
    def __init__(self, model: str):
        super().__init__(detail=f"Model '{model}' is not available")


# RAG Errors
class RAGError(BaseAPIException):
    """Base RAG error."""
    def __init__(self, detail: str = "RAG service error"):
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


class DocumentProcessingError(RAGError):
    """Document processing failed."""
    def __init__(self, detail: str = "Failed to process document"):
        super().__init__(detail=detail)


class EmbeddingError(RAGError):
    """Embedding generation failed."""
    def __init__(self, detail: str = "Failed to generate embeddings"):
        super().__init__(detail=detail)


class RetrievalError(RAGError):
    """Document retrieval failed."""
    def __init__(self, detail: str = "Failed to retrieve documents"):
        super().__init__(detail=detail)


class VectorDBError(RAGError):
    """Vector database error."""
    def __init__(self, detail: str = "Vector database error"):
        super().__init__(detail=detail)


# Document Errors
class DocumentNotFoundError(BaseAPIException):
    """Document not found."""
    def __init__(self, document_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found"
        )


class InvalidDocumentTypeError(BaseAPIException):
    """Invalid document type."""
    def __init__(self, file_type: str, allowed_types: list):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type '{file_type}'. Allowed types: {', '.join(allowed_types)}"
        )


class DocumentTooLargeError(BaseAPIException):
    """Document exceeds size limit."""
    def __init__(self, size: int, max_size: int):
        super().__init__(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Document size ({size} bytes) exceeds maximum ({max_size} bytes)"
        )


# User Errors
class UserNotFoundError(BaseAPIException):
    """User not found."""
    def __init__(self, user_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User '{user_id}' not found"
        )


class UserAlreadyExistsError(BaseAPIException):
    """User already exists."""
    def __init__(self, email: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User with email '{email}' already exists"
        )


class WeakPasswordError(BaseAPIException):
    """Password does not meet security requirements."""
    def __init__(self, reason: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Password is too weak: {reason}"
        )


# Conversation Errors
class ConversationNotFoundError(BaseAPIException):
    """Conversation not found."""
    def __init__(self, conversation_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation '{conversation_id}' not found"
        )


# Validation Errors
class ValidationError(BaseAPIException):
    """Input validation failed."""
    def __init__(self, detail: str):
        super().__init__(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)


class PromptInjectionDetectedError(BaseAPIException):
    """Potential prompt injection detected."""
    def __init__(self, reason: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Suspicious input detected: {reason}"
        )


# Database Errors
class DatabaseError(BaseAPIException):
    """Database operation failed."""
    def __init__(self, detail: str = "Database error"):
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


class DatabaseConnectionError(DatabaseError):
    """Failed to connect to database."""
    def __init__(self):
        super().__init__(detail="Failed to connect to database")


# Agent Errors
class AgentError(BaseAPIException):
    """Agent execution error."""
    def __init__(self, detail: str = "Agent execution failed"):
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


class ToolExecutionError(AgentError):
    """Tool execution failed."""
    def __init__(self, tool_name: str, reason: str):
        super().__init__(detail=f"Tool '{tool_name}' failed: {reason}")


class AgentTimeoutError(AgentError):
    """Agent execution timed out."""
    def __init__(self):
        super().__init__(detail="Agent execution timed out")


# Cache Errors
class CacheError(BaseAPIException):
    """Cache operation failed."""
    def __init__(self, detail: str = "Cache error"):
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
