---
name: paper_implementation
description: Guidelines for implementing algorithms, structures, or features from academic papers or technical specifications.
---
# Paper Implementation Guidelines

When translating academic papers, research, or technical specifications into code, follow these principles:

1. **Citations & References**: Always include a docstring or inline comment indicating the source. Cite the specific section, equation number, or algorithm from the paper. Example: `# Implements Eq. 3 from [Paper Title, Author, Year]`.
2. **Variable Naming**: Where applicable, map the mathematical symbols from the paper to readable code variables (e.g., use `learning_rate_alpha` instead of just `alpha` or `a`), while maintaining the connection to the paper's notation.
3. **No External Dependencies Constraints**: Remember the `python_standard_lib` skill. You cannot use `numpy`, `scipy`, or `pandas`. All mathematical operations must be implemented manually using Python's built-in `math`, `statistics`, or `itertools` modules.
4. **Validation & Testing**: Always implement unit tests (in the `tests/` directory) using the exact test cases, matrices, or examples provided in the original paper to verify the mathematical correctness of your implementation.
