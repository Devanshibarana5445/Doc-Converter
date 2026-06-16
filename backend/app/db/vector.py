"""
Qdrant vector database integration for RAG system.
"""
from typing import List, Dict, Any, Optional
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    SearchRequest
)
import logging
import uuid

from app.core.config import settings
from app.core.exceptions import VectorDBError

logger = logging.getLogger(__name__)


class QdrantVectorDB:
    """
    Qdrant vector database client for document embeddings.
    Handles collection management, upserting, and similarity search.
    """
    
    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        api_key: Optional[str] = None,
        collection_name: Optional[str] = None
    ):
        """Initialize Qdrant client."""
        self.host = host or settings.QDRANT_HOST
        self.port = port or settings.QDRANT_PORT
        self.api_key = api_key or settings.QDRANT_API_KEY
        self.collection_name = collection_name or settings.QDRANT_COLLECTION_NAME
        self.vector_size = settings.QDRANT_VECTOR_SIZE
        
        # Initialize client
        self.client = AsyncQdrantClient(
            host=self.host,
            port=self.port,
            api_key=self.api_key
        )
    
    async def initialize(self):
        """Initialize collection if it doesn't exist."""
        try:
            collections = await self.client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.collection_name not in collection_names:
                await self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_size,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self.collection_name}")
            else:
                logger.info(f"Collection already exists: {self.collection_name}")
        
        except Exception as e:
            logger.error(f"Failed to initialize vector DB: {str(e)}")
            raise VectorDBError(f"Initialization failed: {str(e)}")
    
    async def upsert_vectors(
        self,
        vectors: List[List[float]],
        payloads: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        Upsert vectors with metadata.
        
        Args:
            vectors: List of embedding vectors
            payloads: List of metadata dictionaries
            ids: Optional list of IDs (generated if not provided)
        
        Returns:
            List of point IDs
        """
        try:
            if ids is None:
                ids = [str(uuid.uuid4()) for _ in range(len(vectors))]
            
            points = [
                PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload
                )
                for point_id, vector, payload in zip(ids, vectors, payloads)
            ]
            
            await self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            
            logger.info(f"Upserted {len(points)} vectors")
            return ids
        
        except Exception as e:
            logger.error(f"Failed to upsert vectors: {str(e)}")
            raise VectorDBError(f"Upsert failed: {str(e)}")
    
    async def search(
        self,
        query_vector: List[float],
        limit: int = 5,
        score_threshold: Optional[float] = None,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar vectors.
        
        Args:
            query_vector: Query embedding vector
            limit: Maximum number of results
            score_threshold: Minimum similarity score
            filter_conditions: Metadata filters
        
        Returns:
            List of search results with scores and metadata
        """
        try:
            # Build filter
            query_filter = None
            if filter_conditions:
                query_filter = self._build_filter(filter_conditions)
            
            # Perform search
            results = await self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=query_filter
            )
            
            # Format results
            formatted_results = [
                {
                    "id": result.id,
                    "score": result.score,
                    "payload": result.payload
                }
                for result in results
            ]
            
            logger.info(f"Search returned {len(formatted_results)} results")
            return formatted_results
        
        except Exception as e:
            logger.error(f"Search failed: {str(e)}")
            raise VectorDBError(f"Search failed: {str(e)}")
    
    def _build_filter(self, conditions: Dict[str, Any]) -> Filter:
        """Build Qdrant filter from conditions."""
        field_conditions = []
        
        for key, value in conditions.items():
            field_conditions.append(
                FieldCondition(
                    key=key,
                    match=MatchValue(value=value)
                )
            )
        
        return Filter(must=field_conditions)
    
    async def delete_by_filter(self, filter_conditions: Dict[str, Any]):
        """Delete vectors matching filter conditions."""
        try:
            query_filter = self._build_filter(filter_conditions)
            
            await self.client.delete(
                collection_name=self.collection_name,
                points_selector=query_filter
            )
            
            logger.info(f"Deleted vectors matching filter: {filter_conditions}")
        
        except Exception as e:
            logger.error(f"Delete failed: {str(e)}")
            raise VectorDBError(f"Delete failed: {str(e)}")
    
    async def delete_by_ids(self, ids: List[str]):
        """Delete vectors by IDs."""
        try:
            await self.client.delete(
                collection_name=self.collection_name,
                points_selector=ids
            )
            
            logger.info(f"Deleted {len(ids)} vectors")
        
        except Exception as e:
            logger.error(f"Delete failed: {str(e)}")
            raise VectorDBError(f"Delete failed: {str(e)}")
    
    async def get_collection_info(self) -> Dict[str, Any]:
        """Get collection information."""
        try:
            info = await self.client.get_collection(self.collection_name)
            return {
                "name": info.config.collection_name,
                "vector_size": info.config.params.vectors.size,
                "distance": info.config.params.vectors.distance,
                "points_count": info.points_count
            }
        except Exception as e:
            logger.error(f"Failed to get collection info: {str(e)}")
            raise VectorDBError(f"Get collection info failed: {str(e)}")
    
    async def health_check(self) -> bool:
        """Check if vector database is healthy."""
        try:
            await self.client.get_collections()
            return True
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return False


# Global vector DB instance
_vector_db: Optional[QdrantVectorDB] = None


def get_vector_db() -> QdrantVectorDB:
    """Get or create global vector DB instance."""
    global _vector_db
    if _vector_db is None:
        _vector_db = QdrantVectorDB()
    return _vector_db
