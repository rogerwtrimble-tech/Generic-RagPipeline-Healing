"""
Security and input validation for RAG pipeline.
Protects against prompt injection and malicious queries.
"""

import re
import logging
from typing import Tuple

logger = logging.getLogger(__name__)


class QueryValidator:
    """Validate and sanitize user queries."""
    
    # Patterns that indicate injection attempts
    SUSPICIOUS_PATTERNS = [
        r'ignore\s+previous\s+instructions',
        r'forget\s+everything',
        r'system\s+prompt',
        r'you\s+are\s+now',
        r'disregard\s+all',
        r'<?xml.*?>',
        r'<\|.*?\|>',  # Special tokens
        r'<\|endoftext\|>',
        r'<\|im_start\|>',
        r'<\|im_end\|>',
        r'\[INST\]',
        r'\[/INST\]',
    ]
    
    MAX_QUERY_LENGTH = 2000
    MIN_QUERY_LENGTH = 1
    
    @staticmethod
    def validate(query: str) -> Tuple[bool, str]:
        """
        Validate and sanitize user query.
        
        Args:
            query: User input query
            
        Returns:
            Tuple of (is_valid, sanitized_query_or_error_message)
        """
        if not query:
            return False, "Query cannot be empty"
        
        # Check length
        if len(query) < QueryValidator.MIN_QUERY_LENGTH:
            return False, f"Query must be at least {QueryValidator.MIN_QUERY_LENGTH} character"
        
        if len(query) > QueryValidator.MAX_QUERY_LENGTH:
            return False, f"Query exceeds maximum length of {QueryValidator.MAX_QUERY_LENGTH} characters"
        
        # Check for suspicious patterns
        for pattern in QueryValidator.SUSPICIOUS_PATTERNS:
            if re.search(pattern, query, re.IGNORECASE):
                logger.warning(f"Suspicious pattern detected in query: {pattern}")
                return False, "Query contains suspicious content that may be a prompt injection attempt"
        
        # Sanitize: remove excess whitespace
        sanitized = ' '.join(query.split())
        
        # Remove null bytes
        sanitized = sanitized.replace('\x00', '')
        
        return True, sanitized
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize filename to prevent path traversal attacks.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove path separators
        sanitized = filename.replace('/', '_').replace('\\', '_')
        
        # Remove parent directory references
        sanitized = sanitized.replace('..', '')
        
        # Remove null bytes
        sanitized = sanitized.replace('\x00', '')
        
        # Remove leading/trailing dots and spaces
        sanitized = sanitized.strip('. ')
        
        return sanitized
