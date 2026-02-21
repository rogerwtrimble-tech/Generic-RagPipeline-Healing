"""
Error analysis for self-healing agent.
Uses LLM to analyze errors and generate structured fixes.
"""

import json
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class ErrorAnalyzer:
    """Analyze code errors and generate fixes using LLM."""
    
    @staticmethod
    def create_error_analysis_prompt(
        code: str,
        error_message: str,
        error_type: str,
        previous_attempts: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        Create a prompt for LLM to analyze an error.
        
        Args:
            code: Code that produced the error
            error_message: Error message from execution
            error_type: Type of error (e.g., "SyntaxError", "NameError")
            previous_attempts: List of previous fix attempts
            
        Returns:
            Formatted prompt for LLM
        """
        prompt = f"""You are a Python expert debugging assistant. Analyze the following error and provide a fix.

**Current Code:**
```python
{code}
```

**Error Type:** {error_type}

**Error Message:**
{error_message}
"""
        
        if previous_attempts:
            prompt += f"\n**Previous Fix Attempts ({len(previous_attempts)}):**\n"
            for i, attempt in enumerate(previous_attempts, 1):
                prompt += f"{i}. {attempt.get('description', 'Unknown fix')}\n"
        
        prompt += """
**Instructions:**
1. Identify the root cause of the error
2. Provide a complete fixed version of the code
3. Explain what was wrong and how you fixed it
4. Rate your confidence in the fix (0.0 to 1.0)

**Respond in JSON format:**
{
    "root_cause": "description of the problem",
    "fixed_code": "complete corrected code",
    "explanation": "what you changed and why",
    "confidence": 0.85
}
"""
        return prompt
    
    @staticmethod
    def parse_llm_response(response: str) -> Dict[str, Any]:
        """
        Parse LLM response into structured format.
        
        Args:
            response: LLM response (should be JSON)
            
        Returns:
            Dictionary with parsed fields
        """
        try:
            # Try to parse as JSON
            parsed = json.loads(response)
            
            # Validate required fields
            required_fields = ['root_cause', 'fixed_code', 'explanation', 'confidence']
            for field in required_fields:
                if field not in parsed:
                    logger.warning(f"Missing field in LLM response: {field}")
                    parsed[field] = ""
            
            # Ensure confidence is a float between 0 and 1
            try:
                confidence = float(parsed['confidence'])
                parsed['confidence'] = max(0.0, min(1.0, confidence))
            except (ValueError, TypeError):
                parsed['confidence'] = 0.5
            
            return parsed
            
        except json.JSONDecodeError:
            # Fallback: try to extract code blocks
            logger.warning("LLM response is not valid JSON, attempting fallback parsing")
            return ErrorAnalyzer._fallback_parse(response)
    
    @staticmethod
    def _fallback_parse(response: str) -> Dict[str, Any]:
        """
        Fallback parser for non-JSON responses.
        
        Args:
            response: Raw LLM response
            
        Returns:
            Dictionary with extracted information
        """
        result = {
            'root_cause': 'Unable to parse root cause',
            'fixed_code': '',
            'explanation': response[:500],  # First 500 chars
            'confidence': 0.3
        }
        
        # Try to extract code block
        if '```python' in response:
            start = response.find('```python') + 9
            end = response.find('```', start)
            if end > start:
                result['fixed_code'] = response[start:end].strip()
        elif '```' in response:
            start = response.find('```') + 3
            end = response.find('```', start)
            if end > start:
                result['fixed_code'] = response[start:end].strip()
        
        return result
    
    @staticmethod
    def categorize_error(error_message: str) -> str:
        """
        Categorize error type from error message.
        
        Args:
            error_message: Error message string
            
        Returns:
            Error category
        """
        error_message_lower = error_message.lower()
        
        if 'syntaxerror' in error_message_lower or 'invalid syntax' in error_message_lower:
            return 'SyntaxError'
        elif 'nameerror' in error_message_lower or 'not defined' in error_message_lower:
            return 'NameError'
        elif 'typeerror' in error_message_lower:
            return 'TypeError'
        elif 'attributeerror' in error_message_lower:
            return 'AttributeError'
        elif 'importerror' in error_message_lower or 'modulenotfounderror' in error_message_lower:
            return 'ImportError'
        elif 'indexerror' in error_message_lower:
            return 'IndexError'
        elif 'keyerror' in error_message_lower:
            return 'KeyError'
        elif 'valueerror' in error_message_lower:
            return 'ValueError'
        elif 'zerodivisionerror' in error_message_lower:
            return 'ZeroDivisionError'
        else:
            return 'UnknownError'
