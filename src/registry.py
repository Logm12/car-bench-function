import functools
from typing import Callable, Dict, Any, List

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, Callable] = {}
        self._schemas: Dict[str, Dict[str, Any]] = {}

    def register(self, schema: Dict[str, Any]) -> Callable:
        """
        Decorator to register a function with its JSON Schema.
        """
        def decorator(func: Callable) -> Callable:
            # Extract tool name from schema
            name = schema.get("function", {}).get("name")
            if not name:
                raise ValueError("Tool schema must contain a function name.")
            
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)

            self._tools[name] = wrapper
            self._schemas[name] = schema
            return wrapper
        return decorator

    def get_tool(self, name: str) -> Callable:
        """Retrieve the registered function callable by name."""
        return self._tools.get(name)

    def get_schema(self, name: str) -> Dict[str, Any]:
        """Retrieve the JSON Schema for a tool by name."""
        return self._schemas.get(name)

    def list_schemas(self) -> List[Dict[str, Any]]:
        """List all registered tool schemas."""
        return list(self._schemas.values())

    def list_tool_names(self) -> List[str]:
        """List all registered tool names."""
        return list(self._tools.keys())

# Global registry instance
registry = ToolRegistry()

def register_tool(schema: Dict[str, Any]) -> Callable:
    """Helper decorator to register a tool globally."""
    return registry.register(schema)
