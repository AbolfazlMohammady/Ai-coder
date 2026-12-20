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
