# Agent 06 — DevOps / Security / QA

**Role:** Docker Desktop experience, secure execution, test orchestration and reliability  
**Status:** IMPLEMENTED_UNVERIFIED

## Mission
Make the product reproducible and safe on the owner's Windows PC with Docker Desktop before any server deployment.

## Initial-cycle deliverables to verify
- `docs/DEPLOYMENT.md`
- `docs/SECURITY.md`
- `docs/OPERATIONS.md`
- `docs/TESTING.md`
- `compose.yaml` and Dockerfiles.

## Next cycle
1. Validate Compose from a clean checkout on Docker Desktop (CPU-only path first).
2. Minimize default services and resource reservations. Heavy GPU runtimes, Redis workers, monitoring and browser services must be opt-in until needed.
3. Create one canonical test entry point under `tests/` that runs frontend build, backend tests, Compose config and available integration smoke tests, collecting exit codes.
4. Use a deterministic local mock inference service for CI; keep a separately documented real-model smoke test.
5. Ensure no secrets, weights, database files, uploaded user data or test dumps are committed.
6. Audit sandbox isolation, container user, filesystem mounts, network egress, resource caps and Docker socket exposure.
7. Add a machine-readable test summary under `tests/results/` (ignored by Git if it can contain sensitive/runtime output); commit only sanitized templates/reports.

## Acceptance criteria
- One documented PowerShell command runs the local checks.
- Compose validates and starts in a lightweight development profile.
- Backend and frontend commands are captured with exit codes.
- Test artifacts are placed only under `tests/results/`.
- No remote LLM credentials are necessary for the test suite.
- Security limitations are accurately disclosed; no public-production claim.

## Report format
Include Docker Desktop version, OS, Compose config output, image build/run results, commands, exit codes, test counts and failures. Do not say "all passed" unless the command output proves it.
