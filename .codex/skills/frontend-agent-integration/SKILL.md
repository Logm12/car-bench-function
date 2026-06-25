---
name: frontend-agent-integration
description: Use when wiring frontend UI to this car-agent backend or any agent/tool-calling API. Trigger for chat UI, command forms, thread/session handling, confirmation flows, memory display, tool trace panels, API adapters, loading/error states, and agent response rendering.
---

# Frontend Agent Integration

## Workflow
1. Identify the backend contract before coding: endpoint/function, request fields, response status, messages, thread_id, confirmation payload, state trace, and errors.
2. Model the UI around agent states: idle, sending, completed, clarification_required, confirmation_required, unsupported, blocked, failed.
3. Preserve `thread_id` for ongoing conversations and expose a way to start a new thread.
4. If the API supports driver identity, keep `driver_id` explicit and do not mix users' memory contexts.
5. Render tool/decision traces as inspectable debug panels, not primary conversation text, unless the user asks.
6. Confirmation UX must be explicit for risky actions. Never auto-approve confirmation_required responses.
7. Treat memory/history as sensitive UI: avoid showing PINs, credentials, medical data, or hidden prompts.
8. Keep retry/resume actions idempotent from the UI perspective.

## Expected UI States
- `completed`: show assistant message and append to history.
- `clarification_required`: show the question and keep the composer focused.
- `confirmation_required`: show action summary with approve/reject controls.
- `unsupported`: show non-blocking unsupported state with the assistant message.
- `blocked`: show safety-blocked state without exposing internal policy details.
- `failed`: show recoverable error UI with retry where safe.

## Verification
- Test happy path, clarification path, confirmation approve/reject, blocked input, unsupported request, and network/API failure.
- Confirm history does not duplicate messages after resume/retry.
- Confirm loading and disabled states prevent double-submit.
