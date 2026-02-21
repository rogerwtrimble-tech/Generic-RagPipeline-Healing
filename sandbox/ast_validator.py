"""
AST-based code validation without execution.
Provides syntax checking and security scanning.
"""

import ast
import logging
from typing import Tuple, List, Set

logger = logging.getLogger(__name__)


class CodeValidator:
    """Validate Python code using Abstract Syntax Tree analysis."""
    
    # Dangerous operations to block
    DANGEROUS_IMPORTS = {
        'os', 'subprocess', 'sys', 'eval', 'exec', 
        'compile', '__import__', 'open', 'file'
    }
    
    DANGEROUS_CALLS = {
        'eval', 'exec', 'compile', '__import__', 
        'open', 'input', 'raw_input'
    }
    
    def validate(self, code: str) -> Tuple[bool, List[str]]:
        """
        Validate Python code syntax and security.
        
        Args:
            code: Python code to validate
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Check for empty code
        if not code or not code.strip():
            errors.append("Code is empty")
            return False, errors
        
        # Try to parse the code
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            errors.append(f"Syntax error at line {e.lineno}: {e.msg}")
            return False, errors
        except Exception as e:
            errors.append(f"Parse error: {str(e)}")
            return False, errors
        
        # Security checks
        security_errors = self._check_security(tree)
        errors.extend(security_errors)
        
        is_valid = len(errors) == 0
        return is_valid, errors
    
    def _check_security(self, tree: ast.AST) -> List[str]:
        """
        Check for dangerous operations in AST.
        
        Args:
            tree: Parsed AST
            
        Returns:
            List of security errors
        """
        errors = []
        
        for node in ast.walk(tree):
            # Check for dangerous imports
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in self.DANGEROUS_IMPORTS:
                        errors.append(f"Dangerous import detected: {alias.name}")
            
            elif isinstance(node, ast.ImportFrom):
                if node.module in self.DANGEROUS_IMPORTS:
                    errors.append(f"Dangerous import detected: {node.module}")
            
            # Check for dangerous function calls
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in self.DANGEROUS_CALLS:
                        errors.append(f"Dangerous function call detected: {node.func.id}")
        
        return errors
    
    def get_function_names(self, code: str) -> List[str]:
        """
        Extract function names from code.
        
        Args:
            code: Python code
            
        Returns:
            List of function names
        """
        try:
            tree = ast.parse(code)
            functions = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
            
            return functions
        except Exception as e:
            logger.error(f"Failed to extract functions: {e}")
            return []
    
    def get_class_names(self, code: str) -> List[str]:
        """
        Extract class names from code.
        
        Args:
            code: Python code
            
        Returns:
            List of class names
        """
        try:
            tree = ast.parse(code)
            classes = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    classes.append(node.name)
            
            return classes
        except Exception as e:
            logger.error(f"Failed to extract classes: {e}")
            return []
    
    def get_imports(self, code: str) -> Set[str]:
        """
        Extract all imports from code.
        
        Args:
            code: Python code
            
        Returns:
            Set of imported module names
        """
        try:
            tree = ast.parse(code)
            imports = set()
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.add(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.add(node.module)
            
            return imports
        except Exception as e:
            logger.error(f"Failed to extract imports: {e}")
            return set()
    
    def has_main_guard(self, code: str) -> bool:
        """
        Check if code has if __name__ == "__main__" guard.
        
        Args:
            code: Python code
            
        Returns:
            True if main guard is present
        """
        try:
            tree = ast.parse(code)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.If):
                    # Check if condition is __name__ == "__main__"
                    if isinstance(node.test, ast.Compare):
                        if isinstance(node.test.left, ast.Name):
                            if node.test.left.id == "__name__":
                                return True
            
            return False
        except Exception as e:
            logger.error(f"Failed to check main guard: {e}")
            return False
