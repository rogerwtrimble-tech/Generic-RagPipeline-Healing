"""
Container lifecycle management for Docker sandbox.
Handles creation, starting, stopping, and cleanup of containers.
"""

import docker
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class ContainerManager:
    """Manage Docker container lifecycle."""
    
    def __init__(self):
        """Initialize container manager."""
        try:
            self.client = docker.from_env()
            logger.info("Container manager initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Docker client: {e}")
            raise
    
    def create_container(
        self,
        image: str,
        command: Optional[str] = None,
        memory_limit: str = "1g",
        cpu_quota: int = 100000,
        **kwargs
    ) -> str:
        """
        Create a new container.
        
        Args:
            image: Docker image name
            command: Command to run
            memory_limit: Memory limit (e.g., "512m", "1g")
            cpu_quota: CPU quota (100000 = 1 CPU)
            **kwargs: Additional container options
            
        Returns:
            Container ID
        """
        try:
            container = self.client.containers.create(
                image,
                command=command,
                mem_limit=memory_limit,
                cpu_quota=cpu_quota,
                network_disabled=True,
                detach=True,
                **kwargs
            )
            logger.info(f"Created container: {container.id[:12]}")
            return container.id
        except Exception as e:
            logger.error(f"Failed to create container: {e}")
            raise
    
    def start_container(self, container_id: str) -> None:
        """
        Start a container.
        
        Args:
            container_id: Container ID
        """
        try:
            container = self.client.containers.get(container_id)
            container.start()
            logger.info(f"Started container: {container_id[:12]}")
        except Exception as e:
            logger.error(f"Failed to start container {container_id[:12]}: {e}")
            raise
    
    def stop_container(self, container_id: str, timeout: int = 10) -> None:
        """
        Stop a container.
        
        Args:
            container_id: Container ID
            timeout: Timeout in seconds before force kill
        """
        try:
            container = self.client.containers.get(container_id)
            container.stop(timeout=timeout)
            logger.info(f"Stopped container: {container_id[:12]}")
        except Exception as e:
            logger.error(f"Failed to stop container {container_id[:12]}: {e}")
            raise
    
    def remove_container(self, container_id: str, force: bool = False) -> None:
        """
        Remove a container.
        
        Args:
            container_id: Container ID
            force: Force removal even if running
        """
        try:
            container = self.client.containers.get(container_id)
            container.remove(force=force)
            logger.info(f"Removed container: {container_id[:12]}")
        except Exception as e:
            logger.error(f"Failed to remove container {container_id[:12]}: {e}")
            raise
    
    def get_container_logs(self, container_id: str) -> str:
        """
        Get container logs.
        
        Args:
            container_id: Container ID
            
        Returns:
            Container logs as string
        """
        try:
            container = self.client.containers.get(container_id)
            logs = container.logs().decode('utf-8')
            return logs
        except Exception as e:
            logger.error(f"Failed to get logs for {container_id[:12]}: {e}")
            return ""
    
    def get_container_stats(self, container_id: str) -> Dict[str, Any]:
        """
        Get container resource usage statistics.
        
        Args:
            container_id: Container ID
            
        Returns:
            Dictionary with CPU and memory stats
        """
        try:
            container = self.client.containers.get(container_id)
            stats = container.stats(stream=False)
            return stats
        except Exception as e:
            logger.error(f"Failed to get stats for {container_id[:12]}: {e}")
            return {}
    
    def cleanup_all(self, image_filter: Optional[str] = None) -> int:
        """
        Clean up all stopped containers.
        
        Args:
            image_filter: Only remove containers from this image
            
        Returns:
            Number of containers removed
        """
        removed = 0
        try:
            filters = {"status": "exited"}
            containers = self.client.containers.list(all=True, filters=filters)
            
            for container in containers:
                if image_filter:
                    if image_filter not in container.image.tags:
                        continue
                
                container.remove()
                removed += 1
                logger.info(f"Removed container: {container.id[:12]}")
            
            logger.info(f"Cleaned up {removed} containers")
            return removed
        except Exception as e:
            logger.error(f"Cleanup error: {e}")
            return removed
