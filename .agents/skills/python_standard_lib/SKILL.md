---
name: python_standard_lib
description: Enforces the rule that this project uses ONLY the Python Standard Library.
---
# Python Standard Library Only

This project has a strict **No External Dependencies** constraint.

When writing or refactoring Python code in this repository:
1. Do NOT use `pip install` or suggest any external packages (e.g., `requests`, `numpy`, `pandas`, `pydantic`).
2. Only import from the built-in Python standard library (e.g., `json`, `datetime`, `urllib.request`, `re`, `typing`).
3. If you need functionality that is typically provided by an external library, implement a lightweight, custom version using the standard library.
