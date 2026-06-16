"""
Chat endpoints for LLM interactions.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional, AsyncGenerator
import logging

from app.services.llm.nemotron_client import get_llm_client, ChatMessage, NemotronClient
from app.core.security import get_current_user, TokenPayload
from app.core.exceptions import LLMError

logger = logging.getLogger(__name__)

router = APIRouter()


class ChatMessageSchema(BaseModel):
    """Chat message schema."""
    role: str = Field(..., description="Message role: user, assistant, or system")
    content: str = Field(..., description="Message content")


class ChatRequest(BaseModel):
    """Chat request schema."""
    messages: List[ChatMessageSchema] = Field(..., description="Conversation messages")
    model: Optional[str] = Field(None, description="Model to use")
    temperature: Optional[float] = Field(None, ge=0, le=1, description="Sampling temperature")
    max_tokens: Optional[int] = Field(None, gt=0, description="Maximum tokens to generate")
    stream: bool = Field(False, description="Enable streaming")


class ChatResponse(BaseModel):
    """Chat response schema."""
    content: str = Field(..., description="Generated response")
    model: str = Field(..., description="Model used")
    finish_reason: str = Field(..., description="Completion finish reason")
    usage: dict = Field(..., description="Token usage statistics")


class ModelInfo(BaseModel):
    """Model information schema."""
    id: str
    name: str
    description: str
    context_length: int
    supports_streaming: bool


@router.post("/", response_model=ChatResponse)
async def chat_completion(
    request: ChatRequest,
    current_user: TokenPayload = Depends(get_current_user),
    llm_client: NemotronClient = Depends(get_llm_client)
):
    """
    Generate chat completion.
    
    - **messages**: List of conversation messages
    - **model**: Optional model override
    - **temperature**: Sampling temperature (0-1)
    - **max_tokens**: Maximum tokens to generate
    - **stream**: Enable streaming (use /chat/stream endpoint instead)
    """
    try:
        # Convert to ChatMessage objects
        chat_messages = [
            ChatMessage(role=msg.role, content=msg.content)
            for msg in request.messages
        ]
        
        # Generate response
        response = await llm_client.chat_completion(
            messages=chat_messages,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            stream=False
        )
        
        return ChatResponse(
            content=response.content,
            model=response.model,
            finish_reason=response.finish_reason,
            usage=response.usage
        )
    
    except LLMError as e:
        logger.error(f"Chat completion failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/stream")
async def chat_completion_stream(
    request: ChatRequest,
    current_user: TokenPayload = Depends(get_current_user),
    llm_client: NemotronClient = Depends(get_llm_client)
):
    """
    Generate streaming chat completion.
    
    Returns Server-Sent Events (SSE) stream of tokens.
    """
    try:
        # Convert to ChatMessage objects
        chat_messages = [
            ChatMessage(role=msg.role, content=msg.content)
            for msg in request.messages
        ]
        
        # Generate streaming response
        async def generate_stream() -> AsyncGenerator[str, None]:
            stream = await llm_client.chat_completion(
                messages=chat_messages,
                model=request.model,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                stream=True
            )
            
            async for chunk in stream:
                yield f"data: {chunk}\n\n"
            
            yield "data: [DONE]\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream"
        )
    
    except LLMError as e:
        logger.error(f"Streaming chat failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/models", response_model=List[ModelInfo])
async def list_models(
    current_user: TokenPayload = Depends(get_current_user)
):
    """
    List available LLM models.
    """
    models = [
        ModelInfo(
            id="nvidia/nemotron-4-340b-instruct",
            name="Nemotron 4 340B Instruct",
            description="NVIDIA's flagship instruction-tuned LLM",
            context_length=32768,
            supports_streaming=True
        ),
        ModelInfo(
            id="nvidia/nemotron-mini-4b-instruct",
            name="Nemotron Mini 4B Instruct",
            description="Compact efficient instruction-tuned model",
            context_length=8192,
            supports_streaming=True
        ),
        ModelInfo(
            id="meta/llama-3.1-70b-instruct",
            name="Llama 3.1 70B Instruct",
            description="Meta's Llama 3.1 instruction-tuned model",
            context_length=128000,
            supports_streaming=True
        )
    ]
    
    return models
