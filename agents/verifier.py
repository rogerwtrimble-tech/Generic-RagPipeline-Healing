"""
Solution verifier for self-healing agent.
Validates generated code meets requirements.
"""

import logging
from typing import Dict, Any, List
from sandbox.ast_validator import CodeValidator

logger = logging.getLogger(__name__)


class SolutionVerifier:
    """Verify that generated code meets requirements."""
    
    def __init__(self):
        """Initialize solution verifier."""
        self.validator = CodeValidator()
    
    def verify(
        self,
        code: str,
        requirements: str,
        test_results: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Verify solution completeness and correctness.
        
        Args:
            code: Generated code
            requirements: Original requirements
            test_results: Test execution results
            
        Returns:
            Verification results dictionary
        """
        verification = {
            'is_valid': True,
            'confidence': 1.0,
            'issues': [],
            'warnings': []
        }
        
        # 1. Syntax validation
        is_valid, errors = self.validator.validate(code)
        if not is_valid:
            verification['is_valid'] = False
            verification['issues'].extend(errors)
            verification['confidence'] = 0.0
            return verification
        
        # 2. Test results check
        if test_results:
            if not test_results.get('success', False):
                verification['is_valid'] = False
                verification['issues'].append("Tests failed")
                verification['confidence'] *= 0.5
            
            if test_results.get('failed', 0) > 0:
                verification['issues'].append(
                    f"{test_results['failed']} test(s) failed"
                )
        
        # 3. Code completeness checks
        completeness_issues = self._check_completeness(code, requirements)
        verification['warnings'].extend(completeness_issues)
        if completeness_issues:
            verification['confidence'] *= 0.9
        
        # 4. Code quality checks
        quality_warnings = self._check_quality(code)
        verification['warnings'].extend(quality_warnings)
        if quality_warnings:
            verification['confidence'] *= 0.95
        
        # Final confidence adjustment
        verification['confidence'] = max(0.0, min(1.0, verification['confidence']))
        
        logger.info(
            f"Verification: valid={verification['is_valid']}, "
            f"confidence={verification['confidence']:.2f}, "
            f"issues={len(verification['issues'])}, "
            f"warnings={len(verification['warnings'])}"
        )
        
        return verification
    
    def _check_completeness(self, code: str, requirements: str) -> List[str]:
        """
        Check if code appears complete.
        
        Args:
            code: Generated code
            requirements: Requirements string
            
        Returns:
            List of completeness warnings
        """
        warnings = []
        
        # Check for placeholder code
        if 'pass' in code and len(code.split('\n')) < 5:
            warnings.append("Code appears to be a placeholder (contains only 'pass')")
        
        if 'TODO' in code or 'FIXME' in code:
            warnings.append("Code contains TODO/FIXME comments")
        
        # Check for minimal implementation
        if len(code.strip()) < 50:
            warnings.append("Code is very short, may be incomplete")
        
        # Check for function definitions if requirements mention functions
        if 'function' in requirements.lower():
            functions = self.validator.get_function_names(code)
            if not functions:
                warnings.append("Requirements mention functions but none found in code")
        
        return warnings
    
    def _check_quality(self, code: str) -> List[str]:
        """
        Check code quality.
        
        Args:
            code: Generated code
            
        Returns:
            List of quality warnings
        """
        warnings = []
        
        # Check for docstrings
        if 'def ' in code and '"""' not in code and "'''" not in code:
            warnings.append("Functions lack docstrings")
        
        # Check for excessive complexity
        if code.count('if ') > 10:
            warnings.append("Code may be overly complex (many if statements)")
        
        # Check for hardcoded values
        if any(x in code for x in ['localhost', '127.0.0.1', 'password', 'secret']):
            warnings.append("Code may contain hardcoded values")
        
        return warnings
