---
name: tool_creation_pattern
description: Guidelines on how to correctly add new agent tools using the Registry-Validator-Executor pattern.
---
# Tool Creation Pattern

This project uses a custom Registry-Validator-Executor architecture for tools. When you need to create a new tool, follow these steps:

1. **Location**: Place the tool in a new or existing module inside `src/tools/`.
2. **Registration**: Use the `@register_tool` decorator from `src.registry`. The decorator requires `name`, `description`, and `parameters` (a JSON Schema dictionary).
3. **Typing**: Provide type hints for the tool function.
4. **Validation**: The parameters will be automatically validated by the JSON schema in the decorator. Do not write manual type checking inside the function unless absolutely necessary.
5. **Errors**: If the tool encounters a failure, raise a `ValueError`. The executor logs this as an `EXECUTION_FAILED` event. The `Executor` has retry mechanisms for recoverable errors, but `ValueError` inside a tool is treated as a final failure by the system.
6. **Import**: Make sure the tool file is imported in `src/main.py` or wherever the tools are initialized so the decorator gets executed.

Example:
```python
from src.registry import register_tool

@register_tool(
    name="example_tool",
    description="Does an example task",
    parameters={
        "type": "object",
        "properties": {
            "param1": {"type": "string"}
        },
        "required": ["param1"]
    }
)
def example_tool(param1: str) -> str:
    if not param1:
         raise ValueError("param1 cannot be empty")
    return f"Processed {param1}"
```
