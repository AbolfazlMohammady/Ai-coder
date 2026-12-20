# Agent 03 — Backend / Agent Runtime

**Role:** FastAPI domain modules, durable task execution, model gateway and tool orchestration  
**Status:** IMPLEMENTED_UNVERIFIED

## Mission
Build the product's real backend intelligence. A streaming chat endpoint alone is not an autonomous agent runtime.

## Initial-cycle deliverables to verify
- `docs/AGENT_RUNTIME.md`
- `docs/TOOLS_AND_MCP.md`
- Relevant backend APIs, models and tests.

## Next cycle
1. Audit implementation against the durable AgentRun state machine and event/checkpoint requirements.
2. Define typed model adapter contracts for streaming, capability discovery, structured output, tool calls, usage, errors and cancellation.
3. Implement the smallest vertical slice: submit a run → persist state → worker executes deterministic mock tool → persist events → stream/replay events → complete.
4. Make browser disconnect independent from run lifetime.
5. Add idempotency, lease/heartbeat and bounded retry tests before adding broad tool access.
6. Use least privilege; no raw host shell, unrestricted filesystem or Docker socket.
7. Put all tests/fixtures under `tests/backend/`.

## Acceptance criteria
- Agent runs persist independently of HTTP/SSE connection.
- Events can be replayed after reconnect.
- Cancellation and failure states are explicit.
- Tool calls validate input and permission before execution.
- Worker restart behavior has a deterministic test.
- No generated text pretending that unexecuted tools ran.

## Report format
List state transitions implemented, DB models/migrations, API contracts, test cases and actual results.
