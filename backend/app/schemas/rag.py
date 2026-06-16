"""
Pydantic schemas for RAG operations.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid


class RAGQuery(BaseModel):
    """Schema for RAG query."""
    query: str = Field(..., min_length=1, max_length=5000, description="Search query")
    top_k: int = Field(5, ge=1, le=20, description="Number of results to retrieve")
    similarity_threshold: float = Field(0.7, ge=0, le=1, description="Minimum similarity score")
    document_ids: Optional[List[uuid.UUID]] = Field(None, description="Filter by specific documents")
    include_context: bool = Field(True, description="Include context in response")
    model: Optional[str] = Field(None, description="LLM model to use for response generation")
    temperature: Optional[float] = Field(None, ge=0, le=1, description="Sampling temperature")


class RetrievedChunk(BaseModel):
    """Schema for retrieved document chunk."""
    chunk_id: str
    document_id: uuid.UUID
    content: str
    score: float
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        from_attributes = True


class RAGResponse(BaseModel):
    """Schema for RAG response."""
    query: str
    answer: str
    retrieved_chunks: List[RetrievedChunk]
    model: str
    total_tokens: int
    retrieval_time: float
    generation_time: float
    citations: List[Dict[str, Any]] = Field(default_factory=list)


class DocumentUploadRequest(BaseModel):
    """Schema for document upload metadata."""
    tags: Optional[List[str]] = Field(None, description="Document tags")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class DocumentResponse(BaseModel):
    """Schema for document response."""
    id: uuid.UUID
    filename: str
    file_type: str
    file_size: int
    status: str
    chunk_count: Optional[int] = None
    total_tokens: Optional[int] = None
    created_at: datetime
    processed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Schema for document list response."""
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int


class DocumentChunkResponse(BaseModel):
    """Schema for document chunk."""
    chunk_id: str
    content: str
    chunk_index: int
    tokens: int
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DocumentProcessingStatus(BaseModel):
    """Schema for document processing status."""
    document_id: uuid.UUID
    status: str
    progress: float = Field(..., ge=0, le=100, description="Processing progress percentage")
    message: str
    chunks_processed: int
    total_chunks: Optional[int] = None


class SearchRequest(BaseModel):
    """Schema for document search."""
    query: str = Field(..., min_length=1, max_length=500)
    filters: Optional[Dict[str, Any]] = None
    top_k: int = Field(10, ge=1, le=50)
    similarity_threshold: float = Field(0.5, ge=0, le=1)


class SearchResult(BaseModel):
    """Schema for search result."""
    document_id: uuid.UUID
    filename: str
    chunk_content: str
    score: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    """Schema for search response."""
    query: str
    results: List[SearchResult]
    total_results: int
    search_time: float
