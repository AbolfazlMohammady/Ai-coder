# AI-Coder — Single Local Test Entry Point

All agent-created tests, fixtures, helper scripts, Compose overrides and test documentation belong under this `tests/` directory.

## Run on Windows PowerShell (Docker Desktop)

From repository root:

```powershell
# Validate Compose without starting containers
docker compose config

# Run the single test harness (created/maintained by Agent 06)
.	estsun-tests.ps1
```

The harness should run, in order, available checks:
1. Compose configuration validation.
2. Backend unit/API tests in the API container or documented test image.
3. Frontend install/build/type-check.
4. Deterministic mock-inference integration tests.
5. Optional Docker startup/smoke test for the lightweight CPU profile.

It must continue collecting results after a failed section, return a non-zero exit code if any required check fails, and write a summary to `tests/results/latest-summary.json` plus readable output to `tests/results/latest.log`. Do not overwrite historical reports without preserving a timestamped copy.

At the moment this repository-level test harness is a required deliverable for Agent 06; do not assume the script exists until checked into this directory. Once available, the owner should only need to run the command above and send the generated summary/log back to the coordinator.

## Evidence rules

A result must include:
- timestamp and timezone;
- Windows and Docker Desktop/Compose versions;
- exact command;
- exit code;
- passed/failed/skipped counts;
- failure output and relevant container logs.

Never record API keys, passwords, private prompts, user files or model weights in test artifacts. Keep raw local test results ignored by Git if they may contain environment details.
