# Skills System

**Status:** Skills package specification; no live registry/installer is claimed.
**Owner:** Agent 03 — Principal Backend / Agent Runtime.
**Reviewed:** 2026-12-20.

## Purpose

A skill packages reusable instructions and optional static resources for a supported agent role. A skill does not grant permissions, install arbitrary code or override platform policy. Skills differ from agent profiles, plugins, MCP servers and built-in tools.

## Package layout

```text
skills/
  index.yaml
  coding/
    SKILL.md
    references/repository-workflow.md
    templates/test-plan.md
```

Initially support text and declared static assets only. Do not run bundled scripts, native binaries, import hooks, startup commands or dynamic Python modules.

## SKILL.md format

YAML frontmatter plus Markdown body:

```yaml
---
id: coding.repository-investigation
name: Repository Investigation
description: Inspect a repository and gather grounded evidence before editing.
version: 1.0.0
publisher: ai-coder
license: MIT
source: https://github.com/AbolfazlMohammady/Ai-coder
agents: [coding]
triggers: [inspect repository, understand codebase]
required_tools: [workspace.list_files, workspace.read_file]
permissions: [read_only]
scope: project
compatibility:
  runtime_api: ">=1.0,<2.0"
---
```

This format is proposed, not installed. Reject malformed IDs/versions, unknown critical fields or permissions and incompatible runtime constraints. Descriptions, triggers and content are untrusted data.

## Manifest metadata

Required: stable ID, name/description, SemVer, publisher/license/source, content digest and provenance, supported agents/triggers, required tools and requested permission classes, scope (user/workspace/project), compatibility, assets with path/MIME/size, enabled state and reviewer metadata.

Validate assets under the package root; reject traversal/symlink escapes; cap total size and restrict file types.

## Lifecycle

`discovered → inspected → pending_approval → installed_disabled → enabled → disabled → update_available → removed`.

Install steps: receive trusted catalog/local archive → quarantine → verify source/license/checksum/signature → parse/validate manifest/assets → display instruction and permission review → obtain consent → store immutable version/digest → install disabled; activation is separate.

Updates are new immutable versions. Display content/permission diffs before activation. Rollback selects a previous version. Removal prevents future context loading but does not rewrite conversation history.

## Scope and permissions

User skills are private to the owner; workspace skills require membership; project skills load only in that project; built-ins are shipped and reviewed. Skill requirements do not grant tools. Effective tools are intersection of runtime policy, workspace policy, user grants and skill requirements. Missing required tools produce a visible capability error.

## Context loading

Activation is explicit in the run or agent config. Matching may recommend only installed, enabled and authorized versions. At run start resolve immutable version, verify scope, check required tools, load SKILL.md and necessary assets, and record skill ID/version/digest in run context. Respect token budgets and provenance.

Instruction precedence: platform safety/privacy → operator policy → workspace/project policy → agent role → skill → user task. A skill cannot override higher levels.

## Suggested database entities

- Skill: stable ID, publisher, owner/visibility scope, current version pointer.
- SkillVersion: skill ID, SemVer, manifest JSONB, instructions, digest, source/license/provenance, compatibility, installer/reviewer and timestamp. Immutable; unique `(skill_id, version)`.
- SkillAsset: version ID, relative path, MIME, size, hash, storage ref.
- SkillActivation: version ID, scope type/ID, enabling actor/timestamps.
- RunSkillSnapshot: run/version/digest/asset refs/load order.

## Proposed API

- `GET /api/v1/skills`
- `POST /api/v1/skills/inspect`
- `POST /api/v1/skills/install`
- `GET /api/v1/skills/{id}/versions`
- `POST /api/v1/skills/{id}/activate`
- `POST /api/v1/skills/{id}/deactivate`
- `POST /api/v1/skills/{id}/update`
- `DELETE /api/v1/skills/{id}`

All routes authenticate and enforce tenant scope. Removal is soft until references/retention allow purge.

## Supply-chain security

Never execute skill code. Verify publisher/source/license/provenance; unknown license blocks shared distribution. Reject archive traversal, symlink escapes, decompression bombs and oversized packages. Do not fetch Markdown links automatically. Flag instructions that request secret disclosure, policy override or permission expansion. Pin version+digest in every run.

Initial first-party skills may cover repository investigation, test-driven change, debugging and source-grounded research, but only reference tools actually shipped.

## Required tests

Frontmatter/SemVer validation; unknown permission/tool rejection; immutable versions; archive traversal/symlink/decompression bomb; tenant scope; disabled skill exclusion; instruction hierarchy; run snapshot digest; update diff/rollback; prove package code is never imported or executed.
