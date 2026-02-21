from typing import Dict, Any, List

class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""
    pass

def validate_config(config: Dict[str, Any], schema: Dict[str, Any]) -> None:
    """
    Validate configuration against a schema.
    
    Args:
        config: Configuration dictionary to validate
        schema: Schema dictionary defining required fields and types
        
    Raises:
        ConfigValidationError: If validation fails
    """
    errors = []
    
    # Check required fields
    required_fields = schema.get('required', [])
    for field in required_fields:
        if field not in config:
            errors.append(f"Missing required field: {field}")
    
    # Check field types
    field_types = schema.get('types', {})
    for field, expected_type in field_types.items():
        if field in config:
            value = config[field]
            if not isinstance(value, expected_type):
                errors.append(
                    f"Field '{field}' has wrong type. "
                    f"Expected {expected_type.__name__}, got {type(value).__name__}"
                )
    
    # Check allowed values
    allowed_values = schema.get('allowed_values', {})
    for field, allowed in allowed_values.items():
        if field in config:
            value = config[field]
            if value not in allowed:
                errors.append(
                    f"Field '{field}' has invalid value '{value}'. "
                    f"Allowed values: {allowed}"
                )
    
    if errors:
        raise ConfigValidationError('\n'.join(errors))

def validate_provider_config(provider: str, valid_providers: List[str]) -> None:
    """
    Validate provider selection.
    
    Args:
        provider: Selected provider name
        valid_providers: List of valid provider names
        
    Raises:
        ConfigValidationError: If provider is invalid
    """
    if provider not in valid_providers:
        raise ConfigValidationError(
            f"Invalid provider '{provider}'. Valid options: {valid_providers}"
        )
