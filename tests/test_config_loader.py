"""
Tests for configuration loader.
"""

import tempfile
from pathlib import Path
from packages.config.loader import ConfigLoader


class TestConfigLoader:
    """Test ConfigLoader functionality."""
    
    def test_env_interpolation(self):
        """Test ${VAR} interpolation in YAML."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create .env file
            env_file = Path(tmpdir) / ".env"
            env_file.write_text("TEST_VAR=hello\nANOTHER_VAR=world")
            
            # Create config file
            config_file = Path(tmpdir) / "config.yaml"
            config_file.write_text("greeting: ${TEST_VAR}\nmessage: ${ANOTHER_VAR}")
            
            # Load config
            loader = ConfigLoader(str(env_file))
            config = loader.load(str(config_file))
            
            assert config["greeting"] == "hello"
            assert config["message"] == "world"
    
    def test_default_value_interpolation(self):
        """Test ${VAR:-default} fallback."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_file = Path(tmpdir) / "config.yaml"
            config_file.write_text("greeting: ${MISSING:-default_value}")
            
            loader = ConfigLoader()
            config = loader.load(str(config_file))
            
            assert config["greeting"] == "default_value"
    
    def test_get_bool(self):
        """Test boolean environment variable parsing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text("BOOL_TRUE=true\nBOOL_FALSE=false\nBOOL_ONE=1\nBOOL_ZERO=0")
            
            loader = ConfigLoader(str(env_file))
            
            assert loader.get_bool("BOOL_TRUE") is True
            assert loader.get_bool("BOOL_FALSE") is False
            assert loader.get_bool("BOOL_ONE") is True
            assert loader.get_bool("BOOL_ZERO") is False
            assert loader.get_bool("MISSING", default=True) is True
    
    def test_get_int(self):
        """Test integer environment variable parsing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text("NUM=42\nINVALID=not_a_number")
            
            loader = ConfigLoader(str(env_file))
            
            assert loader.get_int("NUM") == 42
            assert loader.get_int("INVALID", default=10) == 10
            assert loader.get_int("MISSING", default=5) == 5
