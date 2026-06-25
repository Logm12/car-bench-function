---
name: frontend-implementation
description: Use when implementing or modifying frontend UI, pages, components, layouts, styling, or client-side interaction. Trigger for FE tasks such as React/Vue/HTML/CSS changes, dashboards, forms, responsive layouts, navigation, stateful UI controls, and polished application screens.
---

# Frontend Implementation

## Workflow
1. Inspect existing frontend structure before editing: package files, app entry, routes, components, styles, and design tokens.
2. Prefer the existing framework, component patterns, CSS strategy, icon library, and naming conventions.
3. Build the actual usable screen or workflow first, not a landing page, unless the task is explicitly marketing/content.
4. Keep UI dense and task-focused for operational tools; avoid oversized hero sections, nested cards, decorative blobs/orbs, and one-hue palettes.
5. Use familiar controls: icons for tool buttons, menus for option sets, tabs for views, toggles for binary settings, inputs/sliders for numeric values.
6. Ensure responsive behavior with stable dimensions for boards, toolbars, grids, counters, and fixed-format controls.
7. Keep text within containers on mobile and desktop. Do not scale font size with viewport width.
8. Add or update focused tests only when the repo already has frontend tests or the change touches shared behavior.

## Implementation Rules
- Reuse existing components before adding new abstractions.
- Use lucide or the existing icon library when available.
- Do not add unrelated refactors or global style churn.
- Do not introduce new frontend dependencies unless the task clearly needs them and existing tooling cannot cover it.
- For games/3D, use proven libraries and verify canvas/render output.

## Verification
- Run the narrowest available frontend checks, such as lint, typecheck, unit tests, or build.
- If a dev server is needed, start it and provide the local URL.
- For visual work, verify the result in browser/screenshots when tooling is available.
