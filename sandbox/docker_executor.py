"""
Docker-based code execution sandbox.
Provides safe, isolated environment for running generated code.
"""

import docker
import tempfile
import os
from pathlib import Path
from typing import Tuple
import logging

logger = logging.getLogger(__name__)


class DockerSandbox:
    """Execute code safely in Docker containers."""
    
    def __init__(self, image: str = "sandbox-python:latest"):
        """
        Initialize Docker sandbox.
        
        Args:
            image: Docker image to use for execution
        """
        self.image = image
        try:
            self.client = docker.from_env()
            logger.info(f"Docker client initialized with image: {image}")
        except Exception as e:
            logger.error(f"Failed to initialize Docker client: {e}")
            raise
    
    def execute_code(
        self,
        code: str,
        timeout: int = 30,
        memory_limit: str = "512m",
        cpu_quota: int = 50000
    ) -> Tuple[bool, str]:
        """
        Execute Python code in isolated container.
        
        Args:
            code: Python code to execute
            timeout: Timeout in seconds
            memory_limit: Memory limit (e.g., "512m", "1g")
            cpu_quota: CPU quota (100000 = 1 CPU)
            
        Returns:
            Tuple of (success, output)
        """
        # Create temporary file with code
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_file = f.name
        
        try:
            # Read the code file
            with open(temp_file, 'r') as f:
                code_content = f.read()
            
            # Execute in container
            logger.info(f"Executing code in container (timeout={timeout}s, mem={memory_limit})")
            
            try:
                container = self.client.containers.run(
                    self.image,
                    command=f"python -c '{code_content}'",
                    remove=True,
                    mem_limit=memory_limit,
                    cpu_quota=cpu_quota,
                    network_disabled=True,
                    detach=False,
                    stdout=True,
                    stderr=True,
                    timeout=timeout
                )
                
                output = container.decode('utf-8') if isinstance(container, bytes) else str(container)
                logger.info("Code executed successfully")
                return True, output
                
            except docker.errors.ContainerError as e:
                logger.warning(f"Container execution failed: {e}")
                return False, str(e)
            except Exception as e:
                logger.error(f"Execution error: {e}")
                return False, str(e)
        
        finally:
            # Clean up temp file
            if os.path.exists(temp_file):
                os.unlink(temp_file)
    
    def execute_file(
        self,
        file_path: str,
        timeout: int = 30,
        memory_limit: str = "512m"
    ) -> Tuple[bool, str]:
        """
        Execute a Python file in container.
        
        Args:
            file_path: Path to Python file
            timeout: Timeout in seconds
            memory_limit: Memory limit
            
        Returns:
            Tuple of (success, output)
        """
        if not os.path.exists(file_path):
            return False, f"File not found: {file_path}"
        
        with open(file_path, 'r') as f:
            code = f.read()
        
        return self.execute_code(code, timeout, memory_limit)
    
    def execute_tests(
        self,
        code: str,
        test_code: str,
        timeout: int = 60,
        memory_limit: str = "1g"
    ) -> Tuple[bool, str]:
        """
        Execute code with tests using pytest.
        
        Args:
            code: Main code to test
            test_code: Test code (pytest format)
            timeout: Timeout in seconds
            memory_limit: Memory limit
            
        Returns:
            Tuple of (success, output)
        """
        # Create temp directory for test files
        with tempfile.TemporaryDirectory() as tmpdir:
            code_file = Path(tmpdir) / "solution.py"
            test_file = Path(tmpdir) / "test_solution.py"
            
            # Write files
            code_file.write_text(code)
            test_file.write_text(test_code)
            
            # Execute pytest in container
            try:
                container = self.client.containers.run(
                    self.image,
                    command=f"pytest {test_file} -v",
                    volumes={tmpdir: {'bind': '/workspace', 'mode': 'ro'}},
                    remove=True,
                    mem_limit=memory_limit,
                    network_disabled=True,
                    detach=False,
                    stdout=True,
                    stderr=True,
                    timeout=timeout
                )
                
                output = container.decode('utf-8') if isinstance(container, bytes) else str(container)
                success = "passed" in output.lower() and "failed" not in output.lower()
                return success, output
                
            except docker.errors.ContainerError as e:
                return False, str(e)
            except Exception as e:
                logger.error(f"Test execution error: {e}")
                return False, str(e)
    
    def cleanup(self):
        """Clean up Docker resources."""
        try:
            # Remove stopped containers
            for container in self.client.containers.list(all=True, filters={"status": "exited"}):
                if self.image in container.image.tags:
                    container.remove()
                    logger.info(f"Removed container: {container.id[:12]}")
        except Exception as e:
            logger.warning(f"Cleanup error: {e}")
