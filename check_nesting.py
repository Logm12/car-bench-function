import re

filepath = "car_bench_presentation.tex"

with open(filepath, "rb") as f:
    content = f.read().decode("utf-8", errors="ignore")

# Find all \begin{env} and \end{env}
matches = re.finditer(r'\\(begin|end)\{([^}]+)\}', content)

stack = []
errors = []

for match in matches:
    tag_type = match.group(1)
    env_name = match.group(2)
    line_num = content.count('\n', 0, match.start()) + 1
    
    if tag_type == "begin":
        stack.append((env_name, line_num))
    else:
        if not stack:
            errors.append(f"Unexpected \\end{{{env_name}}} at line {line_num}")
        else:
            top_name, top_line = stack.pop()
            if top_name != env_name:
                errors.append(f"Mismatched tags: \\begin{{{top_name}}} at line {top_line} closed by \\end{{{env_name}}} at line {line_num}")
                # Put back the popped item to avoid cascading errors
                stack.append((top_name, top_line))

for env, line in stack:
    errors.append(f"Unclosed \\begin{{{env}}} at line {line}")

if errors:
    print("Nesting errors found:")
    for err in errors:
        print(" -", err)
else:
    print("No nesting errors found. All begin/end tags match perfectly!")
