---
name: vietnamese_encoding
description: Rules for handling Vietnamese character encoding in console output, especially on Windows.
---
# Vietnamese Encoding Support

This application's primary language for the CLI and logging is Vietnamese.

When creating entry points (like `src/main.py`) or scripts that print to the console:
1. Ensure the standard output supports UTF-8, especially on Windows environments where the default console encoding might corrupt Vietnamese characters.
2. Include the following snippet early in the execution flow:
   ```python
   import sys
   if sys.platform == "win32":
       sys.stdout.reconfigure(encoding='utf-8')
   ```
3. Always use UTF-8 when reading or writing files: `open(filepath, 'w', encoding='utf-8')`.
