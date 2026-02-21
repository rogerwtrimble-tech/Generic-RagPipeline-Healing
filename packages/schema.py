"""
Unified metadata schema for document chunks.
Ensures consistency across ingestion, storage, and retrieval.
"""

from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any
from datetime import datetime


@dataclass
class ChunkMetadata:
    """Unified metadata schema for all chunks."""
    
    source: str  # Filename (e.g., "US7620655.pdf")
    section: str = "default"  # Document section/heading
    page: Optional[int] = None  # Page number in source document
    chunk_index: Optional[int] = None  # Index of chunk within document
    chunk_size: int = 512  # Size of chunk in characters
    overlap: int = 50  # Overlap with adjacent chunks
    ingested_at: Optional[str] = None  # ISO timestamp of ingestion
    
    def __post_init__(self):
        """Set ingested_at if not provided."""
        if self.ingested_at is None:
            self.ingested_at = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary.
        
        Returns:
            Dictionary representation
        """
        return asdict(self)
    
    @staticmethod
    def from_dict(d: Dict[str, Any]) -> 'ChunkMetadata':
        """
        Create ChunkMetadata from dictionary.
        
        Args:
            d: Dictionary with metadata fields
            
        Returns:
            ChunkMetadata instance
        """
        # Filter to only valid fields
        valid_fields = {
            'source', 'section', 'page', 'chunk_index', 
            'chunk_size', 'overlap', 'ingested_at'
        }
        filtered = {k: v for k, v in d.items() if k in valid_fields}
        return ChunkMetadata(**filtered)
    
    def validate(self) -> bool:
        """
        Validate metadata fields.
        
        Returns:
            True if valid
            
        Raises:
            ValueError: If validation fails
        """
        if not self.source:
            raise ValueError("source field is required")
        
        if self.chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        
        if self.overlap < 0:
            raise ValueError("overlap cannot be negative")
        
        if self.page is not None and self.page < 0:
            raise ValueError("page number cannot be negative")
        
        if self.chunk_index is not None and self.chunk_index < 0:
            raise ValueError("chunk_index cannot be negative")
        
        return True


def validate_metadata(meta: Dict[str, Any]) -> ChunkMetadata:
    """
    Convert and validate metadata dictionary.
    
    Args:
        meta: Metadata dictionary
        
    Returns:
        Validated ChunkMetadata instance
        
    Raises:
        ValueError: If validation fails
    """
    chunk_meta = ChunkMetadata.from_dict(meta)
    chunk_meta.validate()
    return chunk_meta


def create_chunk_id(source: str, chunk_index: int, section: str = None) -> str:
    """
    Create a unique chunk ID.
    
    Args:
        source: Source filename
        chunk_index: Index of chunk
        section: Optional section name
        
    Returns:
        Unique chunk ID
    """
    if section:
        return f"{source}::{section}::{chunk_index}"
    return f"{source}::{chunk_index}"
