import os
import re
import yaml
from typing import Dict, Any, Optional
from pathlib import Path

class ConfigLoader:
    """Loads and interpolates YAML configs with .env variables."""
    
    def __init__(self, env_path: Optional[str] = None):
        """
        Initialize ConfigLoader.
        
        Args:
            env_path: Path to .env file. If None, searches for .env in current directory.
        """
        self.env_vars = {}
        
        # Load from .env file if it exists
        if env_path is None:
            env_path = self._find_env_file()
        
        if env_path and os.path.exists(env_path):
            self.env_vars = self._load_env_file(env_path)
        
        # OS environment variables take precedence
        self.env_vars.update(os.environ)
    
    def _find_env_file(self) -> Optional[str]:
        """Find .env file in current directory or parent directories."""
        current = Path.cwd()
        for parent in [current] + list(current.parents):
            env_file = parent / ".env"
            if env_file.exists():
                return str(env_file)
        return None
    
    def _load_env_file(self, env_path: str) -> Dict[str, str]:
        """Load environment variables from .env file."""
        env_vars = {}
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                # Skip comments and empty lines
                if not line or line.startswith('#'):
                    continue
                # Parse KEY=VALUE
                if '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    # Remove quotes if present
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    elif value.startswith("'") and value.endswith("'"):
                        value = value[1:-1]
                    env_vars[key] = value
        return env_vars
    
    def load(self, config_path: str) -> Dict[str, Any]:
        """
        Load YAML config and interpolate ${VAR_NAME} or ${VAR_NAME:-default} patterns.
        
        Args:
            config_path: Path to YAML configuration file
            
        Returns:
            Dictionary with interpolated configuration
        """
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(config_path, 'r') as f:
            raw = f.read()
        
        # Interpolate environment variables
        raw = self._interpolate(raw)
        
        return yaml.safe_load(raw)
    
    def _interpolate(self, text: str) -> str:
        """
        Interpolate ${VAR_NAME} and ${VAR_NAME:-default} patterns.
        
        Args:
            text: Text containing variable references
            
        Returns:
            Text with variables replaced
        """
        # Pattern: ${VAR_NAME} or ${VAR_NAME:-default_value}
        pattern = r'\$\{([^}:]+)(?::-(.*?))?\}'
        
        def replace(match):
            var_name = match.group(1)
            default_value = match.group(2) if match.group(2) is not None else ''
            return self.env_vars.get(var_name, default_value)
        
        return re.sub(pattern, replace, text)
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get environment variable with fallback.
        
        Args:
            key: Environment variable name
            default: Default value if not found
            
        Returns:
            Variable value or default
        """
        return self.env_vars.get(key, default)
    
    def get_bool(self, key: str, default: bool = False) -> bool:
        """
        Get boolean environment variable.
        
        Args:
            key: Environment variable name
            default: Default value if not found
            
        Returns:
            Boolean value
        """
        value = self.env_vars.get(key)
        if value is None:
            return default
        return value.lower() in ('true', '1', 'yes', 'on')
    
    def get_int(self, key: str, default: int = 0) -> int:
        """
        Get integer environment variable.
        
        Args:
            key: Environment variable name
            default: Default value if not found
            
        Returns:
            Integer value
        """
        value = self.env_vars.get(key)
        if value is None:
            return default
        try:
            return int(value)
        except ValueError:
            return default
