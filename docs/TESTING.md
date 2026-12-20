# AI-Coder Testing and Verification

**Status:** Test strategy and currently available commands.
**Reviewed:** 2026-12-20

## 1. Current tests

Repository currently contains three backend test modules:
- `backend/tests/test_health.py`
- `backend/tests/test_model_config.py`
- `backend/tests/test_model_provider.py`

These cover liveness, local inference defaults and a mocked OpenAI-compatible SSE parser. The GitHub inspection did not execute tests. No result is claimed here.

Frontend `package.json` currently defines `build`, `dev` and `preview`; no dedicated frontend unit-test script is defined.

## 2. Reproducible local checks

Backend (from repository root, using an active environment with `backend/requirements.txt` installed):

```bash
cd backend
pytest -q
ruff check .
```

Frontend:

```bash
cd frontend
npm ci
npm run build
```

Compose configuration:

```bash
docker compose config
```

The commands are recommendations from checked-in project scripts/dependencies, not results from this review.

## 3. Test layers

### Unit
- Settings validation and safe defaults.
- Provider adapters: SSE framing, malformed chunks, timeout, cancellation, retry taxonomy and redaction.
- Model capability negotiation and unsupported-feature rejection.
- Typed run/event state transitions.
- Tool schema validation and policy engine decisions.
- Path containment and workspace file tools.
- Memory scope filtering and deletion behavior.

### API
- Conversation create/read/update/delete ownership.
- Model list/profile permissions.
- Agent-run submission and event replay cursor.
- Cancellation and approval endpoints.
- Upload MIME/signature/size validation.
- Authentication, CSRF, rate limits and authorization failures.

### Database integration
- Alembic upgrade from empty database.
- Upgrade from previous release and downgrade policy.
- Foreign key and uniqueness constraints.
- Tenant scoping and transaction rollback.
- Worker lease acquisition, renewal and expiry.

### Agent lifecycle and recovery
- queued → planning → running → awaiting_approval → running → verifying → completed.
- Failed, cancelled and timed-out terminal paths.
- Browser disconnect does not cancel the durable run.
- Worker process restart recovers an expired lease/checkpoint.
- Idempotency prevents duplicate external side effects.
- Retry only transient, retry-safe failures.

### Tool/MCP/security
- Permission denied before invocation.
- Approval bound to exact tool/arguments/workspace.
- MCP transport auth and protocol errors.
- SSRF to loopback/private/link-local/metadata addresses rejected.
- Prompt injection in tool/MCP/repository output remains data, not policy.
- Output truncation and secret redaction.
- Sandbox cannot access host root, Docker socket or unrelated workspace.

### Frontend
- Chat send/stream/cancel.
- Error, empty, loading and disconnected states.
- Event replay and duplicate event handling.
- Approval flow and run timeline.
- Keyboard navigation, focus and screen-reader labels.
- RTL Persian and LTR English layouts.

### End-to-end and deployment
- Clean checkout Compose startup.
- DB readiness and migrations.
- Local mock inference server with deterministic streamed output.
- One local model smoke test where hardware is available.
- Backup and restore.
- Container restart and health recovery.
- No service except web/reverse proxy exposed publicly.

## 4. Deterministic mock inference

Use an in-process HTTP mock or dedicated test fixture; never substitute it for production inference. The mock must:
- Return fixed model list and deterministic stream chunks.
- Exercise normal completion, malformed SSE, timeout, disconnect and server errors.
- Avoid real network calls and cloud credentials.
- Be clearly named and enabled only in tests.

## 5. Performance measurements

Measure, never guess:
- TTFT from request acceptance to first visible token.
- Output tokens/sec after first token.
- End-to-end task latency.
- Concurrent sessions and queue wait.
- Peak CPU/RAM/GPU VRAM.
- Tool latency and success rate.
- Agent task pass rate and regression rate.
- Frontend interaction latency.

Every report records hardware, OS/driver, model revision/hash, quantization, engine image digest, context, concurrency and command. Do not compare results across materially different configurations.

## 6. Release checklist

- [ ] Unit and API tests run with captured exit code.
- [ ] Frontend build/type check passes.
- [ ] Compose validates.
- [ ] DB migrations work from clean and upgrade states.
- [ ] Tenant isolation and authorization tests pass.
- [ ] Agent crash/restart recovery verified.
- [ ] Tool/MCP and sandbox security tests pass.
- [ ] Backup restore tested.
- [ ] Logs/traces inspected for secrets.
- [ ] Docs and environment examples match actual behavior.
- [ ] No unverified benchmark or feature claims.
