# AI-Coder Security Model

**Status:** Security requirements and current gaps; not a certification.
**Reviewed:** 2026-12-20

## 1. Security posture

AI-Coder is currently an early single-user prototype. The current repository does not implement authentication, authorization, tenant isolation, a coding sandbox, MCP execution, upload handling, or durable agent-run policy. It must not be exposed as a public multi-user service.

This file defines the security contract for implementation. A documented control is not an implemented control.

## 2. Trust boundaries

Treat all of the following as untrusted data:
- User prompts and uploaded files.
- Repository content and project instructions.
- Web pages and remote documents.
- Model outputs and tool-call arguments.
- MCP server metadata, tool descriptions and results.
- Skill packages and plugin manifests.
- Terminal output and generated artifacts.

Untrusted data cannot override platform policy, system instructions, authorization decisions or tool permissions.

## 3. Identity and tenant isolation

Required before multi-user use:
- Passwords hashed with Argon2id or another reviewed modern password hash.
- Secure, HttpOnly, SameSite cookies or short-lived access tokens with refresh/session rotation.
- CSRF protection when cookie authentication is used.
- Explicit user, workspace, membership and role tables.
- Every tenant-owned row has a workspace/owner scope.
- Every repository query is tenant-scoped in the service/repository layer.
- PostgreSQL Row Level Security may be added as defense in depth after service policy is stable.
- Deny-by-default authorization tests for cross-user and cross-workspace access.
- Session revocation and credential rotation.

Never treat an unguessable UUID as an authorization control.

## 4. Secrets

- Keep secrets out of source, images, frontend bundles, command arguments, exception text and telemetry.
- Use Docker secrets or protected deployment environment files; keep the master encryption key outside the database.
- Encrypt integration credentials at rest; hash API tokens that only need verification.
- Scope each credential to one integration/server and minimum required permissions.
- Redact Authorization headers, cookies, tokens, private keys, passwords and sensitive prompt data from logs.
- Rotate secrets after suspected exposure.
- The checked-in `.env.example` contains placeholders only.

## 5. Tool and MCP policy

All tools, built-in or external, pass through this sequence:

`manifest → schema validation → authentication → authorization → approval → invocation → output limit/redaction → audit`

Permission classes:
- `read_only`
- `workspace_write`
- `network`
- `external_side_effect`
- `admin`

Requirements:
- No tool can self-grant permissions.
- Validate JSON Schema and business constraints before invocation.
- Set per-tool timeout, output-byte limit, concurrency limit and retry policy.
- Require explicit approval for destructive file changes, network egress, sending messages, billing, Git push/PR/merge and production deployment.
- Tool outputs are observations, never policy instructions.
- Make approval records bind to exact tool, arguments, scope and expiration.

MCP boundaries:
- stdio servers must use administrator-approved executable paths and arguments; never concatenate untrusted input into a shell command.
- Streamable HTTP requires TLS, destination allowlists, egress checks, authentication scoping and SSRF protections.
- Resolve DNS and validate every redirect/connection target to prevent private-IP and metadata-service SSRF.
- Disable redirects by default for sensitive outbound operations or revalidate each hop.
- Apply per-server tool allowlists, timeouts, response size caps and audit.
- Do not pass user secrets to MCP servers unless explicitly configured for that server.

## 6. Coding sandbox

Never execute model-generated shell in the API container or on the host.

Minimum sandbox baseline:
- Disposable container per task/workspace with non-root UID.
- Read-only base filesystem and narrowly scoped writable workspace mount.
- No Docker socket, privileged mode, host PID/network namespace, host root mount or ambient host credentials.
- Drop Linux capabilities; use seccomp and AppArmor/SELinux where available.
- CPU, memory, process, disk and wall-clock quotas.
- Network disabled by default; explicitly allowlisted egress only after approval.
- Bounded stdout/stderr and artifact allowlist.
- Kill escalation, cleanup and immutable execution audit.

For hostile multi-tenant code, ordinary containers may not be a sufficient isolation boundary. Prefer dedicated VM/microVM or a separate sandbox host.

## 7. Network and SSRF

- Public ingress should terminate at a reverse proxy with TLS.
- PostgreSQL, Redis, inference engines, worker and sandbox are internal-only.
- Outbound HTTP tools should block loopback, RFC1918, link-local, multicast, IPv6 local/ULA and cloud metadata ranges unless a narrow explicit allowlist permits them.
- Recheck resolved IPs after DNS changes and redirects.
- Limit response body size, connection/read timeouts and decompression.
- CORS origins must be explicit, not wildcarded when credentials are enabled.
- Add request body size and rate limits at proxy and API layers.

## 8. Upload security

Before upload feature release:
- Allowlist MIME types and extensions; inspect actual file signatures.
- Enforce size, decompressed size, page count and archive nesting limits.
- Store outside web root with random object IDs.
- Malware-scan when supported; quarantine until complete.
- Parse in a separate resource-limited worker.
- Never trust filename or path from user/model.
- Apply ACLs to original and derived chunks; deletion cascades to derived embeddings and caches.

## 9. Audit and privacy

Record security-relevant facts:
- Authentication/session lifecycle.
- Workspace membership and role changes.
- Tool permission decisions and approvals.
- MCP server/skill/plugin lifecycle.
- File access and artifact export.
- Model profile selection and data-routing policy.
- Sandbox commands, exit codes, resource use and termination.

Do not log full prompts, uploads, environment variables or tool output by default. Keep audit retention configurable and user-visible.

## 10. Dependency and model supply chain

- Pin direct and transitive application dependencies.
- Pin container image digests for production deployments.
- Review dependency CVEs and provenance.
- Record model repository, immutable revision, hash, license and download source.
- Validate checksums before enabling model artifacts.
- Review model-specific acceptable-use conditions independently from the serving engine's software license.
- Do not install arbitrary skill/plugin scripts during package discovery.

## 11. Release gates

Public deployment is blocked until:
- Authentication and session tests pass.
- Tenant-isolation tests prove cross-tenant access is denied.
- Migrations are used and tested from empty and prior schema versions.
- Secret redaction tests pass.
- SSRF and upload validation tests pass before enabling those features.
- Tool permission and approval tests pass.
- Sandbox isolation and escape-resistance tests pass in the selected runtime.
- Backups and restore are exercised.
- Reverse proxy TLS and internal service exposure are verified.
## 12. CYCLE-03 Redis, Celery and monitoring controls
## 12. CYCLE-03 Redis, Celery and monitoring controls

These controls are mandatory for the optional workers and observability profiles. A Compose profile is not itself a security boundary.

### Redis and broker

- Redis is internal-only on a private Compose network and has no published host port by default.
- Configure a dedicated non-default credential/secret for the broker where supported; never place it in source, dashboards, logs or task payloads. Keep Redis protected from untrusted network peers.
- Redis is a transport/coordination layer, not canonical product persistence. PostgreSQL owns durable job state and outbox records.
- Do not expose Redis commands through the public API or accept arbitrary broker URLs from user input.
- Restrict worker connectivity to required DB, broker and explicitly configured internal dependencies. No Docker socket, privileged mode or host filesystem mounts.

### Celery task safety

- Use JSON-only serialization and accepted content types; never enable pickle or deserialize arbitrary Python objects.
- Register a fixed allowlist of task names. Do not expose arbitrary task-name invocation or arbitrary code execution through an API.
- Task payloads contain bounded identifiers and metadata only, never raw file bytes, prompts, secrets or unrestricted content.
- Reload authoritative records in the worker and re-check scope/ownership at execution time. Current ScopeRef is a data filter, not authenticated tenant authorization; do not claim cross-tenant security until A3 implements principal/membership checks.
- Enforce explicit task deadlines, payload/result size limits, concurrency limits and bounded retries. Retry only classified transient failures; parser/validation errors are terminal.
- Idempotency must be based on durable job identity and source digest. At-least-once delivery means duplicate execution is expected and must be safe.
- Use short DB transactions and avoid logging source text, file names where sensitive, prompts, credentials, raw parser exceptions or task payload bodies.
- Persist sanitized failure codes and bounded diagnostics in PostgreSQL. Do not rely on Redis result backend as the only audit/status record.

### Monitoring and operator interfaces

- Prometheus, Grafana and exporters stay on internal networks. Grafana and Flower bind to 127.0.0.1 only by default; do not publish them to 0.0.0.0 or a public reverse proxy.
- Use authentication for operator UIs where they are reachable beyond a single trusted local desktop. Never put admin passwords in provisioning files or Git.
- Do not mount Docker socket to obtain container metrics. If container-level monitoring needs elevated host access, document it as a separate optional trade-off and do not enable it in the default profile.
- Metrics labels must be low-cardinality and must not contain user/workspace/run/job IDs, filenames, prompts, source content, tokens or arbitrary exception messages.
- Scrape targets and dashboards must show real measurements. Do not create fake metric series to make dashboards appear populated.
- Health endpoints must return sanitized states, not environment values, credential-bearing URLs, raw exceptions or filesystem/model paths.
