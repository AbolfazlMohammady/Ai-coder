# Test Results Directory

Agents and the test harness write local execution reports here.

Expected output:
- `latest-summary.json`
- `latest.log`
- timestamped historical reports when useful.

Do not commit raw logs containing machine identifiers, environment variables, secrets, prompts, uploaded documents or private filesystem paths. Commit only sanitized templates or reports explicitly reviewed by the owner.

A documentation-only statement is not a test result. Include the exact command, execution environment, exit code and actual output evidence.
