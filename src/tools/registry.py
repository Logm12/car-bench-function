import functools
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Type

from pydantic import BaseModel


ConfirmationPolicy = Callable[[Dict[str, Any]], bool]
StateChangePolicy = Callable[[Dict[str, Any]], bool]


@dataclass
class ToolDefinition:
    name: str
    function: Callable
    schema: Dict[str, Any]
    schema_model: Optional[Type[BaseModel]] = None
    read_only: bool = True
    concurrency_key: Optional[str] = None
    confirmation_policy: Optional[ConfirmationPolicy] = None
    state_change_policy: Optional[StateChangePolicy] = None

    def requires_confirmation(self, arguments: Dict[str, Any]) -> bool:
        return bool(self.confirmation_policy and self.confirmation_policy(arguments))

    def changes_state(self, arguments: Dict[str, Any]) -> bool:
        if self.state_change_policy:
            return bool(self.state_change_policy(arguments))
        return not self.read_only


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, Callable] = {}
        self._schemas: Dict[str, Dict[str, Any]] = {}
        self._definitions: Dict[str, ToolDefinition] = {}

    def register(
        self,
        schema: Dict[str, Any],
        *,
        schema_model: Optional[Type[BaseModel]] = None,
        read_only: bool = True,
        concurrency_key: Optional[str] = None,
        confirmation_policy: Optional[ConfirmationPolicy] = None,
        state_change_policy: Optional[StateChangePolicy] = None,
    ) -> Callable:
        """Register a callable and its model-facing schema."""

        def decorator(func: Callable) -> Callable:
            name = schema.get("function", {}).get("name")
            if not name:
                raise ValueError("Tool schema must contain a function name.")

            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)

            self._tools[name] = wrapper
            self._schemas[name] = schema
            self._definitions[name] = ToolDefinition(
                name=name,
                function=wrapper,
                schema=schema,
                schema_model=schema_model,
                read_only=read_only,
                concurrency_key=concurrency_key,
                confirmation_policy=confirmation_policy,
                state_change_policy=state_change_policy,
            )
            return wrapper

        return decorator

    def get_tool(self, name: str) -> Optional[Callable]:
        return self._tools.get(name)

    def get_schema(self, name: str) -> Optional[Dict[str, Any]]:
        return self._schemas.get(name)

    def get_definition(self, name: str) -> Optional[ToolDefinition]:
        return self._definitions.get(name)

    def list_schemas(self, names: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        if names is None:
            return list(self._schemas.values())
        return [self._schemas[name] for name in names if name in self._schemas]

    def list_tool_names(self) -> List[str]:
        return list(self._tools.keys())


registry = ToolRegistry()


def register_tool(schema: Dict[str, Any], **metadata: Any) -> Callable:
    """Register a tool globally while preserving the legacy decorator API."""
    return registry.register(schema, **metadata)
