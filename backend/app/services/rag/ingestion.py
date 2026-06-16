"""
Document ingestion pipeline for RAG system.
Supports PDF, DOCX, TXT, CSV with intelligent chunking and metadata extraction.
"""
from typing import List, Dict, Any, Optional, BinaryIO
from pathlib import Path
import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
import hashlib
import mimetypes

# Document parsers
from pypdf import PdfReader
from docx import Document as DocxDocument
import pandas as pd
import aiofiles

from app.core.config import settings
from app.core.exceptions import (
    DocumentProcessingError,
    InvalidDocumentTypeError,
    DocumentTooLargeError
)
from app.services.rag.chunking import DocumentChunker
from app.services.rag.embeddings import EmbeddingService

logger = logging.getLogger(__name__)


@dataclass
class DocumentMetadata:
    """Metadata extracted from document."""
    filename: str
    file_type: str
    file_size: int
    page_count: Optional[int] = None
    author: Optional[str] = None
    title: Optional[str] = None
    created_date: Optional[datetime] = None
    modified_date: Optional[datetime] = None
    language: Optional[str] = None
    keywords: List[str] = None
    file_hash: Optional[str] = None
    
    def __post_init__(self):
        if self.keywords is None:
            self.keywords = []


@dataclass
class ProcessedChunk:
    """Processed document chunk with embeddings."""
    chunk_id: str
    document_id: str
    content: str
    chunk_index: int
    start_char: int
    end_char: int
    tokens: int
    embedding: Optional[List[float]] = None
    metadata: Optional[Dict[str, Any]] = None


class DocumentParser:
    """Parse documents of various formats."""
    
    @staticmethod
    async def parse_pdf(file_path: Path) -> tuple[str, DocumentMetadata]:
        """Parse PDF document."""
        try:
            reader = PdfReader(str(file_path))
            
            # Extract text
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n\n"
            
            # Extract metadata
            info = reader.metadata
            metadata = DocumentMetadata(
                filename=file_path.name,
                file_type="pdf",
                file_size=file_path.stat().st_size,
                page_count=len(reader.pages),
                author=info.get("/Author") if info else None,
                title=info.get("/Title") if info else None,
                file_hash=DocumentParser._calculate_hash(file_path)
            )
            
            return text.strip(), metadata
        
        except Exception as e:
            logger.error(f"Failed to parse PDF: {str(e)}")
            raise DocumentProcessingError(f"PDF parsing failed: {str(e)}")
    
    @staticmethod
    async def parse_docx(file_path: Path) -> tuple[str, DocumentMetadata]:
        """Parse DOCX document."""
        try:
            doc = DocxDocument(str(file_path))
            
            # Extract text
            text = "\n\n".join([para.text for para in doc.paragraphs if para.text.strip()])
            
            # Extract metadata
            core_props = doc.core_properties
            metadata = DocumentMetadata(
                filename=file_path.name,
                file_type="docx",
                file_size=file_path.stat().st_size,
                author=core_props.author,
                title=core_props.title,
                created_date=core_props.created,
                modified_date=core_props.modified,
                keywords=core_props.keywords.split(",") if core_props.keywords else [],
                file_hash=DocumentParser._calculate_hash(file_path)
            )
            
            return text.strip(), metadata
        
        except Exception as e:
            logger.error(f"Failed to parse DOCX: {str(e)}")
            raise DocumentProcessingError(f"DOCX parsing failed: {str(e)}")
    
    @staticmethod
    async def parse_txt(file_path: Path) -> tuple[str, DocumentMetadata]:
        """Parse TXT document."""
        try:
            async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
                text = await f.read()
            
            metadata = DocumentMetadata(
                filename=file_path.name,
                file_type="txt",
                file_size=file_path.stat().st_size,
                file_hash=DocumentParser._calculate_hash(file_path)
            )
            
            return text.strip(), metadata
        
        except Exception as e:
            logger.error(f"Failed to parse TXT: {str(e)}")
            raise DocumentProcessingError(f"TXT parsing failed: {str(e)}")
    
    @staticmethod
    async def parse_csv(file_path: Path) -> tuple[str, DocumentMetadata]:
        """Parse CSV document."""
        try:
            df = pd.read_csv(file_path)
            
            # Convert to text representation
            text = df.to_string(index=False)
            
            # Also create a structured representation
            structured_text = f"CSV Document: {file_path.name}\n\n"
            structured_text += f"Columns: {', '.join(df.columns)}\n"
            structured_text += f"Rows: {len(df)}\n\n"
            structured_text += text
            
            metadata = DocumentMetadata(
                filename=file_path.name,
                file_type="csv",
                file_size=file_path.stat().st_size,
                file_hash=DocumentParser._calculate_hash(file_path)
            )
            
            return structured_text.strip(), metadata
        
        except Exception as e:
            logger.error(f"Failed to parse CSV: {str(e)}")
            raise DocumentProcessingError(f"CSV parsing failed: {str(e)}")
    
    @staticmethod
    def _calculate_hash(file_path: Path) -> str:
        """Calculate SHA256 hash of file."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()


class DocumentIngestionPipeline:
    """
    Complete document ingestion pipeline.
    Handles parsing, chunking, embedding, and vector storage.
    """
    
    def __init__(self):
        self.parser = DocumentParser()
        self.chunker = DocumentChunker()
        self.embedding_service = EmbeddingService()
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
    
    def validate_document(self, filename: str, file_size: int) -> None:
        """Validate document before processing."""
        # Check file size
        if file_size > settings.MAX_UPLOAD_SIZE:
            raise DocumentTooLargeError(file_size, settings.MAX_UPLOAD_SIZE)
        
        # Check file extension
        ext = Path(filename).suffix.lower().lstrip(".")
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise InvalidDocumentTypeError(ext, settings.ALLOWED_EXTENSIONS)
    
    async def save_uploaded_file(
        self,
        file_content: BinaryIO,
        filename: str
    ) -> Path:
        """Save uploaded file to disk."""
        file_path = self.upload_dir / filename
        
        async with aiofiles.open(file_path, "wb") as f:
            content = file_content.read()
            await f.write(content)
        
        return file_path
    
    async def parse_document(
        self,
        file_path: Path
    ) -> tuple[str, DocumentMetadata]:
        """Parse document based on file type."""
        file_type = file_path.suffix.lower().lstrip(".")
        
        parser_map = {
            "pdf": self.parser.parse_pdf,
            "docx": self.parser.parse_docx,
            "txt": self.parser.parse_txt,
            "csv": self.parser.parse_csv,
        }
        
        parser = parser_map.get(file_type)
        if not parser:
            raise InvalidDocumentTypeError(file_type, list(parser_map.keys()))
        
        return await parser(file_path)
    
    async def process_document(
        self,
        document_id: str,
        file_path: Path,
        user_id: str,
        additional_metadata: Optional[Dict[str, Any]] = None
    ) -> List[ProcessedChunk]:
        """
        Process document through complete pipeline.
        
        Args:
            document_id: Unique document identifier
            file_path: Path to document file
            user_id: User who uploaded the document
            additional_metadata: Additional metadata to attach
        
        Returns:
            List of processed chunks with embeddings
        """
        logger.info(f"Processing document: {document_id} ({file_path.name})")
        
        try:
            # 1. Parse document
            text, metadata = await self.parse_document(file_path)
            
            if not text:
                raise DocumentProcessingError("Document contains no extractable text")
            
            logger.info(
                f"Parsed document: {len(text)} characters, "
                f"{metadata.page_count or 'N/A'} pages"
            )
            
            # 2. Chunk document
            chunks = self.chunker.chunk_text(
                text=text,
                chunk_size=settings.RAG_CHUNK_SIZE,
                chunk_overlap=settings.RAG_CHUNK_OVERLAP
            )
            
            logger.info(f"Created {len(chunks)} chunks")
            
            # 3. Generate embeddings for chunks
            chunk_texts = [chunk["text"] for chunk in chunks]
            embeddings = await self.embedding_service.embed_batch(chunk_texts)
            
            # 4. Create processed chunks
            processed_chunks = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_metadata = {
                    "document_id": document_id,
                    "user_id": user_id,
                    "filename": metadata.filename,
                    "file_type": metadata.file_type,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "page_number": chunk.get("page_number"),
                }
                
                # Add additional metadata if provided
                if additional_metadata:
                    chunk_metadata.update(additional_metadata)
                
                processed_chunk = ProcessedChunk(
                    chunk_id=f"{document_id}_chunk_{i}",
                    document_id=document_id,
                    content=chunk["text"],
                    chunk_index=i,
                    start_char=chunk["start_char"],
                    end_char=chunk["end_char"],
                    tokens=chunk["tokens"],
                    embedding=embedding,
                    metadata=chunk_metadata
                )
                
                processed_chunks.append(processed_chunk)
            
            logger.info(
                f"Document processing complete: {document_id}, "
                f"{len(processed_chunks)} chunks with embeddings"
            )
            
            return processed_chunks
        
        except Exception as e:
            logger.error(f"Document processing failed: {str(e)}")
            raise DocumentProcessingError(f"Processing failed: {str(e)}")
    
    async def process_batch(
        self,
        documents: List[tuple[str, Path, str]],
        max_concurrent: int = 5
    ) -> Dict[str, List[ProcessedChunk]]:
        """
        Process multiple documents concurrently.
        
        Args:
            documents: List of (document_id, file_path, user_id) tuples
            max_concurrent: Maximum concurrent processing tasks
        
        Returns:
            Dictionary mapping document_id to processed chunks
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def _process_with_semaphore(doc_id, file_path, user_id):
            async with semaphore:
                return doc_id, await self.process_document(doc_id, file_path, user_id)
        
        tasks = [
            _process_with_semaphore(doc_id, file_path, user_id)
            for doc_id, file_path, user_id in documents
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        processed = {}
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Batch processing error: {str(result)}")
                continue
            doc_id, chunks = result
            processed[doc_id] = chunks
        
        return processed


# Global pipeline instance
_pipeline: Optional[DocumentIngestionPipeline] = None


def get_ingestion_pipeline() -> DocumentIngestionPipeline:
    """Get or create global ingestion pipeline instance."""
    global _pipeline
    if _pipeline is None:
        _pipeline = DocumentIngestionPipeline()
    return _pipeline
