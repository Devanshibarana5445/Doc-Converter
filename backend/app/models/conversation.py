"""
Conversation and Message models for chat history.
"""
from sqlalchemy import String, Text, Integer, JSON, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional, TYPE_CHECKING
import uuid

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.user import User


class Conversation(Base, UUIDMixin, TimestampMixin):
    """Conversation model for grouping messages."""
    
    __tablename__ = "conversations"
    
    # User relationship
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Conversation details
    title: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True
    )
    
    # Metadata (model, settings, etc.)
    metadata: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )
    
    # Statistics
    message_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )
    
    total_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )
    
    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="conversations"
    )
    
    messages: Mapped[list["Message"]] = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at"
    )
    
    __table_args__ = (
        Index("ix_conversations_user_created", "user_id", "created_at"),
    )
    
    def __repr__(self) -> str:
        return f"<Conversation {self.id} - {self.title}>"
    
    def add_message(self, role: str, content: str, **kwargs):
        """Add message to conversation."""
        self.message_count += 1
        if "tokens" in kwargs:
            self.total_tokens += kwargs["tokens"]


class Message(Base, UUIDMixin, TimestampMixin):
    """Message model for individual chat messages."""
    
    __tablename__ = "messages"
    
    # Conversation relationship
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Message content
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )  # system, user, assistant
    
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    
    # Metadata
    tokens: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )
    
    model: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    
    finish_reason: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    
    # Additional metadata (tool calls, citations, etc.)
    metadata: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )
    
    # Relationships
    conversation: Mapped["Conversation"] = relationship(
        "Conversation",
        back_populates="messages"
    )
    
    __table_args__ = (
        Index("ix_messages_conversation_created", "conversation_id", "created_at"),
    )
    
    def __repr__(self) -> str:
        return f"<Message {self.id} - {self.role}>"
