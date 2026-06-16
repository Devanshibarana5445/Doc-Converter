"""
NVIDIA Nemotron LLM Client with OpenAI-compatible API.
Supports streaming, retry logic, rate limiting, and comprehensive error handling.
"""
from typing import Optional, List, Dict, Any, AsyncGenerator, Union
from openai import AsyncOpenAI, OpenAIError
import asyncio
import logging
import time
from dataclasses import dataclass
from enum import Enum
import tiktoken

from app.core.config import settings
from app.core.exceptions import LLMError, RateLimitError, TokenLimitError

logger = logging.getLogger(__name__)


class ModelType(str, Enum):
    """Available NVIDIA Nemotron models."""
    NEMOTRON_340B = "nvidia/nemotron-4-340b-instruct"
    NEMOTRON_MINI = "nvidia/nemotron-mini-4b-instruct"
    LLAMA_70B = "meta/llama-3.1-70b-instruct"


@dataclass
class LLMMetrics:
    """Metrics for LLM requests."""
    request_id: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency: float
    cost: float
    timestamp: float


@dataclass
class ChatMessage:
    """Chat message structure."""
    role: str  # system, user, assistant
    content: str
    name: Optional[str] = None


@dataclass
class LLMResponse:
    """LLM response structure."""
    content: str
    model: str
    finish_reason: str
    usage: Dict[str, int]
    metrics: LLMMetrics


class NemotronClient:
    """
    Production-grade NVIDIA Nemotron client with advanced features:
    - Automatic retries with exponential backoff
    - Rate limiting
    - Token counting and management
    - Streaming support
    - Cost tracking
    - Error handling
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        max_retries: int = 3,
        timeout: int = 60,
    ):
        """Initialize Nemotron client."""
        self.api_key = api_key or settings.NVIDIA_API_KEY
        self.base_url = base_url or settings.NVIDIA_BASE_URL
        self.model = model or settings.NVIDIA_MODEL
        self.max_retries = max_retries or settings.NVIDIA_MAX_RETRIES
        self.timeout = timeout or settings.NVIDIA_TIMEOUT
        
        # Initialize OpenAI client with NVIDIA endpoint
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout,
            max_retries=0  # We handle retries manually
        )
        
        # Token encoder
        try:
            self.encoder = tiktoken.get_encoding("cl100k_base")
        except Exception:
            self.encoder = None
            logger.warning("Could not load token encoder")
        
        # Rate limiting
        self.request_count = 0
        self.last_request_time = time.time()
        self.rate_limit_per_minute = settings.RATE_LIMIT_PER_MINUTE
        
        # Cost tracking (example rates - adjust based on actual pricing)
        self.cost_per_1k_tokens = {
            ModelType.NEMOTRON_340B: {"input": 0.003, "output": 0.006},
            ModelType.NEMOTRON_MINI: {"input": 0.001, "output": 0.002},
        }
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        if self.encoder:
            return len(self.encoder.encode(text))
        else:
            # Fallback: rough estimate
            return len(text.split()) * 1.3
    
    def count_messages_tokens(self, messages: List[ChatMessage]) -> int:
        """Count tokens in message list."""
        total = 0
        for message in messages:
            total += self.count_tokens(message.content)
            total += 4  # Message formatting overhead
        total += 2  # Conversation formatting
        return int(total)
    
    def calculate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost for token usage."""
        rates = self.cost_per_1k_tokens.get(model, {"input": 0.003, "output": 0.006})
        input_cost = (input_tokens / 1000) * rates["input"]
        output_cost = (output_tokens / 1000) * rates["output"]
        return input_cost + output_cost
    
    async def _check_rate_limit(self):
        """Check and enforce rate limiting."""
        current_time = time.time()
        time_diff = current_time - self.last_request_time
        
        if time_diff < 60:  # Within same minute
            if self.request_count >= self.rate_limit_per_minute:
                wait_time = 60 - time_diff
                logger.warning(f"Rate limit reached. Waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
                self.request_count = 0
                self.last_request_time = time.time()
        else:
            self.request_count = 0
            self.last_request_time = current_time
        
        self.request_count += 1
    
    async def _retry_with_backoff(self, func, *args, **kwargs):
        """Retry function with exponential backoff."""
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                return await func(*args, **kwargs)
            
            except OpenAIError as e:
                last_exception = e
                
                # Don't retry on certain errors
                if "invalid" in str(e).lower() or "unauthorized" in str(e).lower():
                    raise LLMError(f"LLM API error: {str(e)}")
                
                if attempt < self.max_retries - 1:
                    wait_time = (2 ** attempt) + (asyncio.get_event_loop().time() % 1)
                    logger.warning(
                        f"LLM request failed (attempt {attempt + 1}/{self.max_retries}). "
                        f"Retrying in {wait_time:.2f}s. Error: {str(e)}"
                    )
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"LLM request failed after {self.max_retries} attempts")
        
        raise LLMError(f"Max retries exceeded: {str(last_exception)}")
    
    async def chat_completion(
        self,
        messages: List[ChatMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        model: Optional[str] = None,
        stream: bool = False,
        **kwargs
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        """
        Create chat completion.
        
        Args:
            messages: List of chat messages
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            model: Model to use
            stream: Whether to stream response
            **kwargs: Additional parameters
        
        Returns:
            LLMResponse or async generator for streaming
        """
        # Check rate limit
        await self._check_rate_limit()
        
        # Use provided values or defaults
        model = model or self.model
        temperature = temperature if temperature is not None else settings.NVIDIA_TEMPERATURE
        max_tokens = max_tokens or settings.NVIDIA_MAX_TOKENS
        
        # Validate token count
        input_tokens = self.count_messages_tokens(messages)
        if input_tokens + max_tokens > 32000:  # Model context limit
            raise TokenLimitError(
                f"Total tokens ({input_tokens + max_tokens}) exceeds model limit"
            )
        
        # Convert messages to OpenAI format
        formatted_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
        
        # Add system message if not present
        if not any(msg["role"] == "system" for msg in formatted_messages):
            formatted_messages.insert(0, {
                "role": "system",
                "content": "You are a helpful AI assistant powered by NVIDIA Nemotron."
            })
        
        start_time = time.time()
        request_id = f"req_{int(start_time * 1000)}"
        
        try:
            if stream:
                return self._stream_completion(
                    formatted_messages,
                    model,
                    temperature,
                    max_tokens,
                    request_id,
                    start_time,
                    **kwargs
                )
            else:
                return await self._complete(
                    formatted_messages,
                    model,
                    temperature,
                    max_tokens,
                    request_id,
                    start_time,
                    **kwargs
                )
        
        except Exception as e:
            logger.error(f"Chat completion failed: {str(e)}")
            raise LLMError(f"Chat completion error: {str(e)}")
    
    async def _complete(
        self,
        messages: List[Dict],
        model: str,
        temperature: float,
        max_tokens: int,
        request_id: str,
        start_time: float,
        **kwargs
    ) -> LLMResponse:
        """Non-streaming completion."""
        
        async def _make_request():
            return await self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
        
        response = await self._retry_with_backoff(_make_request)
        
        # Calculate metrics
        latency = time.time() - start_time
        usage = response.usage.model_dump() if response.usage else {}
        
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", prompt_tokens + completion_tokens)
        
        cost = self.calculate_cost(model, prompt_tokens, completion_tokens)
        
        metrics = LLMMetrics(
            request_id=request_id,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency=latency,
            cost=cost,
            timestamp=time.time()
        )
        
        # Log metrics
        logger.info(
            f"LLM Request: {request_id} | Model: {model} | "
            f"Tokens: {total_tokens} | Latency: {latency:.2f}s | Cost: ${cost:.4f}"
        )
        
        return LLMResponse(
            content=response.choices[0].message.content,
            model=response.model,
            finish_reason=response.choices[0].finish_reason,
            usage=usage,
            metrics=metrics
        )
    
    async def _stream_completion(
        self,
        messages: List[Dict],
        model: str,
        temperature: float,
        max_tokens: int,
        request_id: str,
        start_time: float,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Streaming completion generator."""
        
        async def _make_stream_request():
            return await self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs
            )
        
        stream = await self._retry_with_backoff(_make_stream_request)
        
        full_content = ""
        
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                full_content += content
                yield content
        
        # Log metrics after streaming completes
        latency = time.time() - start_time
        completion_tokens = self.count_tokens(full_content)
        prompt_tokens = sum(self.count_tokens(msg["content"]) for msg in messages)
        total_tokens = prompt_tokens + completion_tokens
        cost = self.calculate_cost(model, prompt_tokens, completion_tokens)
        
        logger.info(
            f"LLM Stream: {request_id} | Model: {model} | "
            f"Tokens: {total_tokens} | Latency: {latency:.2f}s | Cost: ${cost:.4f}"
        )


# Global client instance
_client: Optional[NemotronClient] = None


def get_llm_client() -> NemotronClient:
    """Get or create global LLM client instance."""
    global _client
    if _client is None:
        _client = NemotronClient()
    return _client
