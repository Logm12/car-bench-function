---
name: frontend-qa
description: Use when validating frontend changes for visual quality, responsiveness, accessibility basics, interaction correctness, and build readiness. Trigger before handoff of UI work, after frontend edits, or when asked to review/check a frontend screen.
---

# Frontend QA

## Checklist
1. Run the narrowest automated checks available: lint, typecheck, unit tests, build, or framework-specific test command.
2. Inspect the changed screen at desktop and mobile widths.
3. Check that text does not overflow buttons, cards, nav, sidebars, tables, or dialogs.
4. Verify primary workflows: initial load, empty state, loading state, success, error, retry, and disabled controls.
5. Verify keyboard basics for forms, dialogs, tabs, menus, and confirmation controls.
6. Check contrast and focus visibility for interactive elements.
7. Confirm layout stability: hover, selected, loading, and dynamic content should not shift fixed-format UI.
8. Scan the palette for one-note themes and excessive gradients/orbs unless the existing design system uses them.

## Agent UI Checks
- Confirm `thread_id` continuity across turns.
- Confirm confirmation_required cannot execute without explicit approval.
- Confirm blocked/unsupported states are visually distinct from normal success.
- Confirm debug traces do not hide or overwrite conversation content.

## Browser Verification
- Prefer Playwright or the repo's existing browser tooling when available.
- Capture screenshots only when useful for diagnosing visual layout.
- If no browser tooling exists, run build/lint and state what visual QA could not be performed.
