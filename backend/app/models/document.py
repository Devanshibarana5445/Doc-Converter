"""
Document model for RAG system.
"""
from sqlalchemy import String, Integer, JSON, ForeignKey, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional, TYPE_CHECKING
from datetime import datetime
import uuid

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.user import User


class Document(Base, UUIDMixin, TimestampMixin):
    """Document model for uploaded files."""
    
    __tablename__ = "documents"
    
    # User relationship
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # File information
    filename: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )
    
    file_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )
    
    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    
    file_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        index=True,
        nullable=False
    )
    
    upload_path: Mapped[str] = mapped_column(
        String(1000),
        nullable=False
    )
    
    # Processing status
    status: Mapped[str] = mapped_column(
        String(50),
        default="processing",
        nullable=False
    )  # processing, completed, failed
    
    # Processing details
    chunk_count: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )
    
    processed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    
    error_message: Mapped[Optional[str]] = mapped_column(
        String(1000),
        nullable=True
    )
    
    # Metadata (extracted from document)
    metadata: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )
    
    # Statistics
    total_tokens: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )
    
    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="documents"
    )
    
    __table_args__ = (
        Index("ix_documents_user_created", "user_id", "created_at"),
        Index("ix_documents_status", "status"),
    )
    
    def __repr__(self) -> str:
        return f"<Document {self.id} - {self.filename}>"
    
    def mark_completed(self, chunk_count: int, total_tokens: int):
        """Mark document processing as completed."""
        self.status = "completed"
        self.chunk_count = chunk_count
        self.total_tokens = total_tokens
        self.processed_at = datetime.utcnow()
    
    def mark_failed(self, error: str):
        """Mark document processing as failed."""
        self.status = "failed"
        self.error_message = error
        self.processed_at = datetime.utcnow()
