"""
Test executor for self-healing agent.
Runs pytest tests in Docker sandbox and parses results.
"""

import logging
from typing import Dict, Any, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class AgentTestExecutor:
    """Execute tests for generated code."""
    
    def __init__(self, sandbox, test_file_path: str = None):
        """
        Initialize test executor.
        
        Args:
            sandbox: DockerSandbox instance
            test_file_path: Optional path to test file
        """
        self.sandbox = sandbox
        self.test_file_path = test_file_path
    
    def execute_tests(
        self,
        code: str,
        test_code: str = None,
        timeout: int = 60
    ) -> Dict[str, Any]:
        """
        Execute tests on generated code.
        
        Args:
            code: Generated code to test
            test_code: Test code (if None, uses self.test_file_path)
            timeout: Timeout in seconds
            
        Returns:
            Dictionary with test results
        """
        if test_code is None and self.test_file_path:
            test_code = Path(self.test_file_path).read_text()
        
        if not test_code:
            logger.error("No test code provided")
            return {
                'success': False,
                'passed': 0,
                'failed': 1,
                'errors': ['No test code provided'],
                'output': ''
            }
        
        # Execute tests in sandbox
        success, output = self.sandbox.execute_tests(code, test_code, timeout=timeout)
        
        # Parse results
        results = self._parse_pytest_output(output, success)
        
        logger.info(f"Tests: {results['passed']} passed, {results['failed']} failed")
        return results
    
    def _parse_pytest_output(self, output: str, success: bool) -> Dict[str, Any]:
        """
        Parse pytest output.
        
        Args:
            output: Raw pytest output
            success: Whether execution succeeded
            
        Returns:
            Parsed test results
        """
        results = {
            'success': success,
            'passed': 0,
            'failed': 0,
            'errors': [],
            'output': output
        }
        
        # Parse output for test counts
        lines = output.split('\n')
        for line in lines:
            line_lower = line.lower()
            
            # Look for pytest summary line
            if 'passed' in line_lower:
                try:
                    # Extract number before "passed"
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if 'passed' in part.lower() and i > 0:
                            results['passed'] = int(parts[i-1])
                            break
                except (ValueError, IndexError):
                    pass
            
            if 'failed' in line_lower:
                try:
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if 'failed' in part.lower() and i > 0:
                            results['failed'] = int(parts[i-1])
                            break
                except (ValueError, IndexError):
                    pass
            
            # Collect error messages
            if 'error' in line_lower or 'failed' in line_lower:
                if line.strip() and not line.startswith('='):
                    results['errors'].append(line.strip())
        
        return results
    
    def validate_test_code(self, test_code: str) -> Tuple[bool, str]:
        """
        Validate test code structure.
        
        Args:
            test_code: Test code to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not test_code or not test_code.strip():
            return False, "Test code is empty"
        
        # Check for pytest imports
        if 'import pytest' not in test_code and 'from pytest' not in test_code:
            # Pytest not required for simple assert-based tests
            pass
        
        # Check for test functions
        if 'def test_' not in test_code:
            return False, "No test functions found (must start with 'test_')"
        
        return True, ""
