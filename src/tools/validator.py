import re
from typing import Any, Dict, Optional, Tuple, Type

from pydantic import BaseModel, ValidationError as PydanticValidationError

class ValidationError(Exception):
    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(message)
        self.field = field

def validate_arguments(
    schema: Dict[str, Any],
    arguments: Dict[str, Any],
    schema_model: Optional[Type[BaseModel]] = None,
) -> Tuple[bool, Optional[str], Dict[str, Any]]:
    """
    Validates arguments against a JSON Schema structure.
    Returns:
        (is_valid: bool, error_message: str | None, cleaned_arguments: dict)
    """
    if schema_model is not None:
        try:
            validated = schema_model.model_validate(arguments)
            return True, None, validated.model_dump()
        except PydanticValidationError as exc:
            first_error = exc.errors()[0]
            field = ".".join(str(item) for item in first_error.get("loc", ())) or None
            message = first_error.get("msg", "Invalid arguments")
            if field:
                message = f"Parameter '{field}': {message}"
            return False, message, {}

    cleaned_args = {}
    
    # Extract function parameters schema
    func_schema = schema.get("function", {})
    params_schema = func_schema.get("parameters", {})
    
    if not params_schema:
        # No parameters needed
        return True, None, {}
        
    properties = params_schema.get("properties", {})
    required_fields = params_schema.get("required", [])
    
    try:
        # 1. Check for missing required fields
        for field in required_fields:
            if field not in arguments or arguments[field] is None:
                raise ValidationError(f"Missing required parameter: '{field}'", field)
                
        # 2. Check each provided argument
        for key, value in arguments.items():
            if key not in properties:
                # Extra argument not in schema (can be ignored or warned about, we'll keep it but log it)
                cleaned_args[key] = value
                continue
                
            prop_def = properties[key]
            expected_type = prop_def.get("type")
            
            # None checking for non-required fields
            if value is None:
                cleaned_args[key] = None
                continue
                
            # Type and constraint validation
            cleaned_value = value
            
            if expected_type == "string":
                if not isinstance(value, str):
                    # Try casting to string if it's a simple type
                    if isinstance(value, (int, float, bool)):
                        cleaned_value = str(value)
                    else:
                        raise ValidationError(f"Parameter '{key}' must be a string. Got type {type(value).__name__}.", key)
                
                # Check enum
                if "enum" in prop_def and cleaned_value not in prop_def["enum"]:
                    raise ValidationError(f"Parameter '{key}' has invalid value '{cleaned_value}'. Allowed values: {prop_def['enum']}", key)
                
                # Check pattern (regex)
                if "pattern" in prop_def:
                    pattern = prop_def["pattern"]
                    if not re.match(pattern, cleaned_value):
                        raise ValidationError(f"Parameter '{key}' value '{cleaned_value}' does not match pattern '{pattern}'", key)
                        
            elif expected_type == "integer":
                # Accept floats that are equivalent to integers (e.g. 20.0)
                if isinstance(value, float) and value.is_integer():
                    cleaned_value = int(value)
                elif isinstance(value, bool):  # Python booleans are subclasses of int, check explicitly
                    raise ValidationError(f"Parameter '{key}' must be an integer. Got boolean.", key)
                elif not isinstance(value, int):
                    # Try parsing string to int
                    try:
                        cleaned_value = int(float(value))
                    except (ValueError, TypeError):
                        raise ValidationError(f"Parameter '{key}' must be an integer. Got type {type(value).__name__}.", key)
                
                # Check minimum/maximum
                if "minimum" in prop_def and cleaned_value < prop_def["minimum"]:
                    raise ValidationError(f"Parameter '{key}' value {cleaned_value} is below minimum {prop_def['minimum']}", key)
                if "maximum" in prop_def and cleaned_value > prop_def["maximum"]:
                    raise ValidationError(f"Parameter '{key}' value {cleaned_value} is above maximum {prop_def['maximum']}", key)
                    
            elif expected_type == "number":
                if isinstance(value, bool):
                    raise ValidationError(f"Parameter '{key}' must be a number. Got boolean.", key)
                if not isinstance(value, (int, float)):
                    try:
                        cleaned_value = float(value)
                    except (ValueError, TypeError):
                        raise ValidationError(f"Parameter '{key}' must be a number. Got type {type(value).__name__}.", key)
                        
                # Check minimum/maximum
                if "minimum" in prop_def and cleaned_value < prop_def["minimum"]:
                    raise ValidationError(f"Parameter '{key}' value {cleaned_value} is below minimum {prop_def['minimum']}", key)
                if "maximum" in prop_def and cleaned_value > prop_def["maximum"]:
                    raise ValidationError(f"Parameter '{key}' value {cleaned_value} is above maximum {prop_def['maximum']}", key)
                    
            elif expected_type == "boolean":
                if not isinstance(value, bool):
                    # Try casting common string representations
                    if isinstance(value, str):
                        val_lower = value.lower()
                        if val_lower in ("true", "yes", "on", "1"):
                            cleaned_value = True
                        elif val_lower in ("false", "no", "off", "0"):
                            cleaned_value = False
                        else:
                            raise ValidationError(f"Parameter '{key}' must be a boolean. Got string '{value}'.", key)
                    elif isinstance(value, (int, float)):
                        cleaned_value = bool(value)
                    else:
                        raise ValidationError(f"Parameter '{key}' must be a boolean. Got type {type(value).__name__}.", key)
                        
            elif expected_type == "array":
                if not isinstance(value, list):
                    raise ValidationError(f"Parameter '{key}' must be an array. Got type {type(value).__name__}.", key)
                # If there are items constraints, validate items
                items_def = prop_def.get("items", {})
                if items_def and items_def.get("type"):
                    array_expected_type = items_def.get("type")
                    # Simple validation of array elements
                    for idx, item in enumerate(value):
                        if array_expected_type == "string" and not isinstance(item, str):
                            raise ValidationError(f"Element at index {idx} in parameter '{key}' array must be a string.", key)
                        elif array_expected_type == "object" and not isinstance(item, dict):
                            raise ValidationError(f"Element at index {idx} in parameter '{key}' array must be an object.", key)
                            
            elif expected_type == "object":
                if not isinstance(value, dict):
                    raise ValidationError(f"Parameter '{key}' must be an object. Got type {type(value).__name__}.", key)
            
            cleaned_args[key] = cleaned_value
            
        return True, None, cleaned_args
        
    except ValidationError as e:
        return False, str(e), {}
