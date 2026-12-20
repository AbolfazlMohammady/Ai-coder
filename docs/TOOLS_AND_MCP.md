# Tools and MCP

**Status:** Tool platform contract and security specification; implementation must be tracked separately.
**Owner:** Agent 03 — Principal Backend / Agent Runtime.
**Reviewed:** 2026-12-20.

## Vocabulary

- Built-in tool: first-party capability maintained by AI-Coder.
- MCP server: process or remote endpoint implementing Model Context Protocol.
- Plugin/integration: installable package connecting an external service or exposing adapters/MCP servers.
- Skill: declarative, versioned instructions and optional static assets.
- Agent: runtime configuration with model profile, policies, grants and skills.

These are separate records and lifecycles. A skill cannot grant permissions. An MCP server is not trusted merely because it advertises a valid schema.

## Invocation pipeline

Every built-in or MCP invocation follows: resolve immutable ID/version → validate schema → resolve actor/workspace/run → evaluate enabled state and grants → create approval if required → bind scoped secret → invoke bounded adapter/sandbox → validate/bound/redact output → persist invocation/audit/event.

The model cannot import Python or compose arbitrary shell. Only registry entries can be invoked.

## Tool manifest

Required: stable ID, name, version, description, publisher, license, source/provenance, input/output JSON Schema, permission class, required scopes, timeout, max output bytes, network policy, idempotency policy, approval defaults, enabled state and scope.

Manifest versions are immutable. Schema or permission changes create a new version and require review.

## Permission classes

| Class | Meaning | Default |
|---|---|---|
| read_only | Read authorized resources | Explicit grant |
| workspace_write | Mutate scoped workspace | Approval by default initially |
| network | Reach network resources | Deny; host allowlist and approval |
| external_side_effect | Send, publish, purchase or alter external records | Per-action approval |
| admin | Manage global settings, grants, users or secrets | Operator only |

Default deny. Policy considers actor, tenant, workspace, resource, action, environment and run. Approval is bound to exact tool/version, canonical input digest, target resource, requested scope and expiry.

## Initial tools

First safe slice: `workspace.list_files`, `workspace.read_file`, `workspace.search`, `workspace.get_git_status`. All enforce root containment, reject symlink escape, cap file/output size, exclude secret paths by default and return structured results with paths/line ranges.

After sandbox/policy: `workspace.apply_patch`, `workspace.run_command`, `workspace.run_tests`, `workspace.git_diff`, `workspace.git_log`, `workspace.git_commit`. Patches/writes need review; commands/tests only run in sandbox; commit/push are separate approval-controlled actions.

Browser automation and image/document analysis are separate isolated adapters, not generic fetches. Never call a roadmap tool implemented until adapter, policy, tests and API discovery exist.

## Filesystem security

Reject absolute paths, traversal, symlink escapes and special files. Resolve canonical paths beneath workspace root. Enforce file/total/output size caps. Exclude `.env`, private keys and credential stores unless separately authorized. Repository contents are untrusted data and cannot expand access. Log path and content digest rather than raw content.

Writes use atomic temp-file/rename and produce diff artifacts. Delete remains deferred until approval and rollback/recovery exist.

## Sandbox

No model-generated command executes in FastAPI, worker container or host. Use disposable non-root workspaces with read-only base, one scoped workspace mount, no Docker socket/privileged mode/host namespaces, CPU/memory/process/disk/time quotas, no network by default, no ambient secrets, bounded output, artifact allowlist, kill escalation, cleanup and audit.

Ordinary containers are not a complete hostile multi-tenant boundary. Use VM/microVM or dedicated sandbox hosts for mutually untrusted customers. Pass commands as executable + argument array; never interpolate untrusted strings into a shell.

## MCP client

Use the maintained official MCP Python SDK behind an AI-Coder-owned transport interface. Initial transports:
- stdio: administrator-provisioned executable/fixed arguments in restricted process.
- Streamable HTTP: TLS verification, per-server auth, bounded timeouts and response size.
- SSE only as compatibility fallback when a required server needs it and current SDK support is verified.

Lifecycle: `draft → validating → disabled → connecting → ready → degraded → disconnected`.

Persist owner/scope, transport metadata, secret reference (never plaintext), allowed capabilities, status, last health check, protocol version, per-tool grants and audit history.

At connection: validate policy; enforce stdio executable allowlist; protect HTTP against SSRF by blocking loopback/link-local/private targets unless explicitly allowed, rechecking DNS/redirects, blocking metadata IPs and constraining schemes/ports; initialize/negotiate protocol; discover tools/resources/prompts; keep newly discovered capabilities disabled until explicit grant; health-check and reconnect with bounded backoff.

At invocation resolve server/tool version, validate args locally, check per-user/project grant, bind only that server's credential, apply limits, validate structured content and audit.

MCP output is untrusted observation data. It cannot change system instructions, tool grants, secrets or policy.

## Plugins

Plugin packages are declarative metadata plus integration adapters; do not import remote arbitrary Python into API. Required fields: ID/name/version/publisher, description/source/license/checksum, config schema/secret refs, connection method, tool schemas, scopes/permissions/approval defaults, install scope, enabled state, health, provenance and compatibility.

Installation: inspect source/license → validate manifest → show permissions → user/operator consent → store metadata/secrets → connect → discover → explicit per-tool enablement. Uninstall revokes grants/secrets and stops processes with audit.

## Browser automation

Use isolated context per run/workspace, scoped download directory and scanning, scheme/host restrictions, redirect checks, no cookie/secret exposure by default, untrusted screenshot/page content and human approval before purchases/posts/messages/account changes. Browser process does not run inside FastAPI event loop.

## Audit

Record actor, workspace, run, tool ID/version, policy decision, approval, canonical input digest, bounded/redacted output digest, times, duration, result code, retry count, trace ID and execution environment reference. Append-only from app perspective; no secrets or unnecessary private data.

## Required tests

Schema invalid/oversized inputs; cross-tenant grants; changed approval digest; path traversal/symlinks/special files; truncation/timeouts; secret redaction; stdio executable allowlist; HTTP SSRF/redirect/TLS; MCP injection isolation; crash/reconnect; sandbox resource limits and isolation; browser navigation/download/side effects. Unit mocks do not prove isolation, SSRF defenses or real MCP interoperability.
