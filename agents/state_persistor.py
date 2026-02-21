"""
State persistence for agent workflows.
Enables recovery from crashes and provides audit trail.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class AgentStatePersistor:
    """Disk-based persistence for agent state."""
    
    def __init__(self, state_dir: str = "./data/agent_states"):
        """
        Initialize state persistor.
        
        Args:
            state_dir: Directory to store state files
        """
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
    
    def save(self, state_id: str, state: Dict[str, Any]) -> None:
        """
        Serialize state to disk.
        
        Args:
            state_id: Unique identifier for this state
            state: State dictionary to save
        """
        path = self.state_dir / f"{state_id}.json"
        
        # Add metadata
        state_with_meta = {
            "state_id": state_id,
            "saved_at": datetime.utcnow().isoformat(),
            "state": state
        }
        
        try:
            with open(path, 'w') as f:
                json.dump(state_with_meta, f, indent=2, default=str)
            logger.info(f"Saved state to {path}")
        except Exception as e:
            logger.error(f"Failed to save state {state_id}: {e}")
            raise
    
    def load(self, state_id: str) -> Optional[Dict[str, Any]]:
        """
        Restore state from disk.
        
        Args:
            state_id: Unique identifier for the state
            
        Returns:
            State dictionary or None if not found
        """
        path = self.state_dir / f"{state_id}.json"
        
        if not path.exists():
            logger.warning(f"State file not found: {path}")
            return None
        
        try:
            with open(path) as f:
                state_with_meta = json.load(f)
            logger.info(f"Loaded state from {path}")
            return state_with_meta.get("state")
        except Exception as e:
            logger.error(f"Failed to load state {state_id}: {e}")
            return None
    
    def list_states(self) -> list:
        """
        List all saved state IDs.
        
        Returns:
            List of state IDs
        """
        state_files = self.state_dir.glob("*.json")
        return [f.stem for f in state_files]
    
    def delete(self, state_id: str) -> bool:
        """
        Delete a saved state.
        
        Args:
            state_id: State ID to delete
            
        Returns:
            True if deleted, False if not found
        """
        path = self.state_dir / f"{state_id}.json"
        
        if path.exists():
            path.unlink()
            logger.info(f"Deleted state {state_id}")
            return True
        
        logger.warning(f"State not found for deletion: {state_id}")
        return False
    
    def cleanup_old_states(self, days: int = 7) -> int:
        """
        Delete states older than specified days.
        
        Args:
            days: Delete states older than this many days
            
        Returns:
            Number of states deleted
        """
        import time
        
        cutoff = time.time() - (days * 24 * 60 * 60)
        deleted = 0
        
        for state_file in self.state_dir.glob("*.json"):
            if state_file.stat().st_mtime < cutoff:
                state_file.unlink()
                deleted += 1
                logger.info(f"Deleted old state: {state_file.stem}")
        
        logger.info(f"Cleaned up {deleted} old states")
        return deleted
