# CYCLE-04 Assignment — Agent 02 (Self-Hosted Model / Inference)

**Mission:** make the real local inference path reliable and observable. Do not make DEMO MOCK look more convincing; make an operator-configured local open-weight model produce a real response through AI-Coder.

## Read first
Follow AGENTS/CYCLE-04/README.md and AGENTS/PROMPTS/AGENT-02.md. Inspect provider, settings, model routes, Compose config, model docs and tests on latest main.

## Deliverables
1. Trace provider factory/configuration for INFERENCE_MODE=mock|local. Local mode selects only a local self-hosted endpoint; reject public hosted inference endpoints and never fall back to mock/cloud on errors.
2. Define and implement the provider contract for A3: streaming text, typed normalized errors, cooperative cancellation where supported, bounded concurrency/timeouts, model identity and capability metadata. Do not claim tool-call/vision/embedding support unless implemented and conformance-tested.
3. Make readiness truthful: runtime process reachable; model catalog reachable; exact configured model ID present; model loaded/ready where engine exposes evidence; generation smoke test succeeds. These are distinct facts.
4. Validate model IDs and local endpoint configuration. Do not leak base URLs, model paths, auth headers or raw upstream exception content.
5. Ensure malformed/incomplete SSE, upstream disconnect, timeout, cancellation, overload, missing model and unavailable runtime produce bounded typed failures and release resources correctly.
6. Add deterministic tests under tests/model/ for mode selection, no-hosted-fallback, catalog/model mismatch, health normalization, stream edge cases, timeout, cancellation and concurrency.
7. Document manual setup for operator-supplied model artifacts. No weights committed or fetched automatically. Record model source/license/hash/quantization only when verified.
8. Coordinate runtime service names/env variables/model ID with A6 and stream/error contract with A3 before changing shared assumptions.

## Hardware guardrail
Owner CPU, RAM, GPU and VRAM are not recorded. Do not choose a recommended GGUF, parameter count, quantization, context length, GPU layer count or concurrency as fact. Implement a hardware-neutral configuration path and report missing hardware evidence. No automatic model download or default heavyweight runtime.

## Ownership
Own backend/app/providers/**, backend/app/routers/models.py and inference-specific config only where necessary, tests/model/**, docs/MODEL_SERVING.md, docs/MODEL_DEPLOYMENT.md, docs/HARDWARE_REQUIREMENTS.md and AGENTS/AGENT-02.md.

Do not modify Compose (A6), chat orchestration (A3), frontend (A4), Knowledge/files (A5) or shared status/decisions (A1). Coordinate contract changes first.

## Acceptance
- Mock remains explicit and labelled DEMO MOCK — NOT AN AI MODEL.
- Local mode makes a real request to the configured local runtime and streams actual model output.
- Missing/unreachable/mismatched model yields a clear typed error; no mock/cloud fallback.
- Health distinguishes service reachability, configured identity, loaded state and readiness.
- Provider tests are deterministic and under tests/model/.
- A real-generation command is documented but marked NOT RUN until tested with an actual artifact on owner hardware.

## Git/evidence
Main only; no branches/worktrees/PRs/force-push/reset/clean. Owner authorized direct commits to main. Preserve concurrent changes. Never commit model weights, secrets, .env or logs. Never claim unexecuted tests passed.

## Final report
Changed files/SHAs; provider/env contract; runtime/model identity behavior; exact tests/output/exit codes; real model/hardware only if measured; skips and A3/A6 handoffs.
