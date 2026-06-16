"""
Embedding generation service for RAG using NVIDIA embedding models.
Supports batch processing, caching, and error handling.
"""
from typing import List, Optional, Dict
import asyncio
import logging
from openai import AsyncOpenAI
import numpy as np
from functools import lru_cache
import hashlib
import json

from app.core.config import settings
from app.core.exceptions import EmbeddingError

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Production-grade embedding service with:
    - Batch processing
    - Caching
    - Rate limiting
    - Error handling
    - Multiple model support
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        cache_enabled: bool = True
    ):
        """Initialize embedding service."""
        self.api_key = api_key or settings.NVIDIA_API_KEY
        self.model = model or settings.NVIDIA_EMBEDDING_MODEL
        self.cache_enabled = cache_enabled
        
        # Initialize OpenAI client for NVIDIA embeddings
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=settings.NVIDIA_BASE_URL
        )
        
        # Cache for embeddings
        self._cache: Dict[str, List[float]] = {}
        
        # Batch processing settings
        self.max_batch_size = 32
        self.max_concurrent_batches = 3
    
    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for text."""
        content = f"{self.model}:{text}"
        return hashlib.sha256(content.encode()).hexdigest()
    
    def _get_cached_embedding(self, text: str) -> Optional[List[float]]:
        """Get cached embedding if available."""
        if not self.cache_enabled:
            return None
        
        cache_key = self._get_cache_key(text)
        return self._cache.get(cache_key)
    
    def _cache_embedding(self, text: str, embedding: List[float]):
        """Cache embedding."""
        if not self.cache_enabled:
            return
        
        cache_key = self._get_cache_key(text)
        self._cache[cache_key] = embedding
    
    async def embed_single(self, text: str) -> List[float]:
        """
        Generate embedding for single text.
        
        Args:
            text: Text to embed
        
        Returns:
            Embedding vector
        """
        # Check cache
        cached = self._get_cached_embedding(text)
        if cached is not None:
            logger.debug(f"Cache hit for text: {text[:50]}...")
            return cached
        
        try:
            response = await self.client.embeddings.create(
                model=self.model,
                input=text
            )
            
            embedding = response.data[0].embedding
            
            # Cache result
            self._cache_embedding(text, embedding)
            
            return embedding
        
        except Exception as e:
            logger.error(f"Embedding generation failed: {str(e)}")
            raise EmbeddingError(f"Failed to generate embedding: {str(e)}")
    
    async def embed_batch(
        self,
        texts: List[str],
        show_progress: bool = False
    ) -> List[List[float]]:
        """
        Generate embeddings for batch of texts.
        
        Args:
            texts: List of texts to embed
            show_progress: Whether to log progress
        
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        # Check cache for all texts
        embeddings = []
        texts_to_embed = []
        text_indices = []
        
        for i, text in enumerate(texts):
            cached = self._get_cached_embedding(text)
            if cached is not None:
                embeddings.append(cached)
            else:
                embeddings.append(None)  # Placeholder
                texts_to_embed.append(text)
                text_indices.append(i)
        
        if not texts_to_embed:
            logger.info(f"All {len(texts)} embeddings found in cache")
            return embeddings
        
        logger.info(
            f"Generating embeddings for {len(texts_to_embed)}/{len(texts)} texts"
        )
        
        # Process in batches
        semaphore = asyncio.Semaphore(self.max_concurrent_batches)
        
        async def _embed_batch_chunk(batch: List[str]):
            async with semaphore:
                try:
                    response = await self.client.embeddings.create(
                        model=self.model,
                        input=batch
                    )
                    return [item.embedding for item in response.data]
                except Exception as e:
                    logger.error(f"Batch embedding failed: {str(e)}")
                    # Fallback to individual embeddings
                    results = []
                    for text in batch:
                        try:
                            emb = await self.embed_single(text)
                            results.append(emb)
                        except:
                            # Return zero vector as last resort
                            results.append([0.0] * 1024)
                    return results
        
        # Split into batches
        batches = [
            texts_to_embed[i:i + self.max_batch_size]
            for i in range(0, len(texts_to_embed), self.max_batch_size)
        ]
        
        # Process batches concurrently
        batch_results = await asyncio.gather(
            *[_embed_batch_chunk(batch) for batch in batches]
        )
        
        # Flatten results
        new_embeddings = [emb for batch in batch_results for emb in batch]
        
        # Cache new embeddings and insert into results
        for i, (text, embedding) in enumerate(zip(texts_to_embed, new_embeddings)):
            self._cache_embedding(text, embedding)
            embeddings[text_indices[i]] = embedding
        
        logger.info(f"Generated {len(new_embeddings)} new embeddings")
        
        return embeddings
    
    @staticmethod
    def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        vec1_np = np.array(vec1)
        vec2_np = np.array(vec2)
        
        dot_product = np.dot(vec1_np, vec2_np)
        norm1 = np.linalg.norm(vec1_np)
        norm2 = np.linalg.norm(vec2_np)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    @staticmethod
    def euclidean_distance(vec1: List[float], vec2: List[float]) -> float:
        """Calculate Euclidean distance between two vectors."""
        vec1_np = np.array(vec1)
        vec2_np = np.array(vec2)
        return float(np.linalg.norm(vec1_np - vec2_np))
    
    def clear_cache(self):
        """Clear embedding cache."""
        self._cache.clear()
        logger.info("Embedding cache cleared")
    
    def get_cache_stats(self) -> Dict[str, int]:
        """Get cache statistics."""
        return {
            "cache_size": len(self._cache),
            "cache_enabled": self.cache_enabled
        }


# Global embedding service instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """Get or create global embedding service instance."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
