"""
Unified exception hierarchy for the RAG pipeline.
All custom exceptions inherit from RAGException for easy catching.
"""

class RAGException(Exception):
    """Base exception for all RAG operations."""
    pass


class LLMError(RAGException):
    """Raised when LLM generation fails."""
    
    def __init__(self, message: str, provider: str = None, retryable: bool = False):
        """
        Initialize LLM error.
        
        Args:
            message: Error description
            provider: LLM provider name (ollama, openai, gemini)
            retryable: Whether this error can be retried
        """
        self.provider = provider
        self.retryable = retryable
        super().__init__(message)


class VectorStoreError(RAGException):
    """Raised when vector database operations fail."""
    
    def __init__(self, message: str, retryable: bool = False):
        """
        Initialize vector store error.
        
        Args:
            message: Error description
            retryable: Whether this error can be retried
        """
        self.retryable = retryable
        super().__init__(message)


class EmbeddingError(RAGException):
    """Raised when embedding generation fails."""
    
    def __init__(self, message: str, retryable: bool = False):
        """
        Initialize embedding error.
        
        Args:
            message: Error description
            retryable: Whether this error can be retried
        """
        self.retryable = retryable
        super().__init__(message)


class ConfigError(RAGException):
    """Raised when configuration loading or validation fails."""
    pass


class IngestionError(RAGException):
    """Raised when document ingestion fails."""
    pass


class RerankerError(RAGException):
    """Raised when reranking operations fail."""
    
    def __init__(self, message: str, retryable: bool = False):
        """
        Initialize reranker error.
        
        Args:
            message: Error description
            retryable: Whether this error can be retried
        """
        self.retryable = retryable
        super().__init__(message)


class SecurityError(RAGException):
    """Raised when security validation fails (e.g., prompt injection detected)."""
    pass


class ValidationError(RAGException):
    """Raised when data validation fails."""
    pass
