"""
Intelligent document chunking for RAG.
Supports semantic chunking, recursive splitting, and token management.
"""
from typing import List, Dict, Any, Optional
import re
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    """Document chunk with metadata."""
    text: str
    start_char: int
    end_char: int
    tokens: int
    page_number: Optional[int] = None
    section: Optional[str] = None


class DocumentChunker:
    """
    Advanced document chunker with multiple strategies:
    - Fixed-size chunking with overlap
    - Semantic chunking (paragraph/sentence aware)
    - Recursive chunking
    - Token-aware chunking
    """
    
    def __init__(self, token_estimator: Optional[callable] = None):
        """
        Initialize chunker.
        
        Args:
            token_estimator: Function to estimate token count (defaults to word-based)
        """
        self.token_estimator = token_estimator or self._estimate_tokens
    
    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count (rough approximation)."""
        # Rough estimate: 1 token ≈ 0.75 words
        return int(len(text.split()) * 1.3)
    
    def chunk_text(
        self,
        text: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        strategy: str = "semantic"
    ) -> List[Dict[str, Any]]:
        """
        Chunk text using specified strategy.
        
        Args:
            text: Text to chunk
            chunk_size: Target chunk size in characters
            chunk_overlap: Overlap between chunks
            strategy: Chunking strategy (semantic, fixed, recursive)
        
        Returns:
            List of chunk dictionaries
        """
        if strategy == "semantic":
            return self._chunk_semantic(text, chunk_size, chunk_overlap)
        elif strategy == "fixed":
            return self._chunk_fixed(text, chunk_size, chunk_overlap)
        elif strategy == "recursive":
            return self._chunk_recursive(text, chunk_size, chunk_overlap)
        else:
            raise ValueError(f"Unknown chunking strategy: {strategy}")
    
    def _chunk_semantic(
        self,
        text: str,
        chunk_size: int,
        chunk_overlap: int
    ) -> List[Dict[str, Any]]:
        """
        Semantic chunking that respects natural boundaries.
        Prioritizes: paragraphs > sentences > words
        """
        chunks = []
        
        # Split into paragraphs
        paragraphs = re.split(r'\n\s*\n', text)
        
        current_chunk = ""
        current_start = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # If adding this paragraph exceeds chunk size
            if len(current_chunk) + len(para) > chunk_size and current_chunk:
                # Save current chunk
                chunks.append({
                    "text": current_chunk.strip(),
                    "start_char": current_start,
                    "end_char": current_start + len(current_chunk),
                    "tokens": self._estimate_tokens(current_chunk)
                })
                
                # Start new chunk with overlap
                overlap_text = self._get_overlap_text(current_chunk, chunk_overlap)
                current_chunk = overlap_text + "\n\n" + para
                current_start = current_start + len(current_chunk) - len(overlap_text)
            else:
                if current_chunk:
                    current_chunk += "\n\n" + para
                else:
                    current_chunk = para
        
        # Add final chunk
        if current_chunk:
            chunks.append({
                "text": current_chunk.strip(),
                "start_char": current_start,
                "end_char": current_start + len(current_chunk),
                "tokens": self._estimate_tokens(current_chunk)
            })
        
        return chunks
    
    def _chunk_fixed(
        self,
        text: str,
        chunk_size: int,
        chunk_overlap: int
    ) -> List[Dict[str, Any]]:
        """Fixed-size chunking with overlap."""
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + chunk_size
            
            # Get chunk
            chunk_text = text[start:end]
            
            chunks.append({
                "text": chunk_text.strip(),
                "start_char": start,
                "end_char": min(end, text_length),
                "tokens": self._estimate_tokens(chunk_text)
            })
            
            # Move start position with overlap
            start = end - chunk_overlap
            
            # Prevent infinite loop
            if start >= text_length:
                break
        
        return chunks
    
    def _chunk_recursive(
        self,
        text: str,
        chunk_size: int,
        chunk_overlap: int,
        separators: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Recursive chunking that tries multiple separators.
        Inspired by LangChain's RecursiveCharacterTextSplitter.
        """
        if separators is None:
            separators = ["\n\n", "\n", ". ", " ", ""]
        
        def _split_text(text: str, separator: str) -> List[str]:
            """Split text by separator."""
            if separator:
                return text.split(separator)
            else:
                return list(text)
        
        def _merge_splits(splits: List[str], separator: str) -> List[str]:
            """Merge splits into chunks of appropriate size."""
            merged = []
            current_chunk = []
            current_length = 0
            
            for split in splits:
                split_length = len(split)
                
                if current_length + split_length > chunk_size and current_chunk:
                    # Join and save current chunk
                    merged.append(separator.join(current_chunk))
                    
                    # Start new chunk with overlap
                    overlap_splits = self._get_overlap_splits(
                        current_chunk, chunk_overlap, separator
                    )
                    current_chunk = overlap_splits + [split]
                    current_length = sum(len(s) for s in current_chunk)
                else:
                    current_chunk.append(split)
                    current_length += split_length
            
            # Add final chunk
            if current_chunk:
                merged.append(separator.join(current_chunk))
            
            return merged
        
        # Try separators in order
        for separator in separators:
            splits = _split_text(text, separator)
            
            # If any split is too large, try next separator
            if any(len(split) > chunk_size for split in splits):
                continue
            
            # Merge splits into chunks
            merged = _merge_splits(splits, separator)
            
            # Convert to chunk format
            chunks = []
            current_pos = 0
            for chunk_text in merged:
                start_pos = text.find(chunk_text, current_pos)
                if start_pos == -1:
                    start_pos = current_pos
                
                chunks.append({
                    "text": chunk_text.strip(),
                    "start_char": start_pos,
                    "end_char": start_pos + len(chunk_text),
                    "tokens": self._estimate_tokens(chunk_text)
                })
                
                current_pos = start_pos + len(chunk_text)
            
            return chunks
        
        # Fallback to fixed chunking
        return self._chunk_fixed(text, chunk_size, chunk_overlap)
    
    def _get_overlap_text(self, text: str, overlap_size: int) -> str:
        """Get overlap text from end of current chunk."""
        if len(text) <= overlap_size:
            return text
        
        # Try to find sentence boundary
        overlap_text = text[-overlap_size:]
        sentence_end = max(
            overlap_text.rfind(". "),
            overlap_text.rfind("! "),
            overlap_text.rfind("? ")
        )
        
        if sentence_end != -1:
            return overlap_text[sentence_end + 2:]
        
        return overlap_text
    
    def _get_overlap_splits(
        self,
        splits: List[str],
        overlap_size: int,
        separator: str
    ) -> List[str]:
        """Get overlap splits from end of current chunk."""
        overlap_splits = []
        current_length = 0
        
        for split in reversed(splits):
            if current_length + len(split) > overlap_size:
                break
            overlap_splits.insert(0, split)
            current_length += len(split) + len(separator)
        
        return overlap_splits
    
    def chunk_with_metadata(
        self,
        text: str,
        metadata: Dict[str, Any],
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[Chunk]:
        """
        Chunk text and attach metadata.
        
        Args:
            text: Text to chunk
            metadata: Metadata to attach to each chunk
            chunk_size: Target chunk size
            chunk_overlap: Overlap between chunks
        
        Returns:
            List of Chunk objects
        """
        raw_chunks = self.chunk_text(text, chunk_size, chunk_overlap)
        
        chunks = []
        for chunk_dict in raw_chunks:
            chunk = Chunk(
                text=chunk_dict["text"],
                start_char=chunk_dict["start_char"],
                end_char=chunk_dict["end_char"],
                tokens=chunk_dict["tokens"],
                page_number=metadata.get("page_number"),
                section=metadata.get("section")
            )
            chunks.append(chunk)
        
        return chunks


def chunk_by_tokens(
    text: str,
    max_tokens: int,
    token_counter: callable,
    overlap_tokens: int = 0
) -> List[str]:
    """
    Chunk text by token count.
    
    Args:
        text: Text to chunk
        max_tokens: Maximum tokens per chunk
        token_counter: Function to count tokens
        overlap_tokens: Overlap in tokens
    
    Returns:
        List of text chunks
    """
    chunks = []
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    current_chunk = []
    current_tokens = 0
    
    for sentence in sentences:
        sentence_tokens = token_counter(sentence)
        
        if current_tokens + sentence_tokens > max_tokens and current_chunk:
            # Save current chunk
            chunks.append(" ".join(current_chunk))
            
            # Start new chunk with overlap
            if overlap_tokens > 0:
                overlap_sentences = []
                overlap_token_count = 0
                for s in reversed(current_chunk):
                    s_tokens = token_counter(s)
                    if overlap_token_count + s_tokens > overlap_tokens:
                        break
                    overlap_sentences.insert(0, s)
                    overlap_token_count += s_tokens
                current_chunk = overlap_sentences
                current_tokens = overlap_token_count
            else:
                current_chunk = []
                current_tokens = 0
        
        current_chunk.append(sentence)
        current_tokens += sentence_tokens
    
    # Add final chunk
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    
    return chunks
