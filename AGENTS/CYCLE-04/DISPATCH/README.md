# CYCLE-04 Agent Dispatch Packets

Each packet contains the exact reusable role prompt, the exact CYCLE-04 assignment and the shared CYCLE-04 README rules. The source files in `AGENTS/PROMPTS/` and `AGENTS/CYCLE-04/` remain canonical and unchanged.

Give each agent its matching complete packet:

| Agent | Complete packet | Canonical sources |
|---|---|---|
| Agent 01 | [Open complete dispatch packet](AGENT-01.md) | [Role prompt](../../PROMPTS/AGENT-01.md) · [CYCLE-04 assignment](../AGENT-01.md) |
| Agent 02 | [Open complete dispatch packet](AGENT-02.md) | [Role prompt](../../PROMPTS/AGENT-02.md) · [CYCLE-04 assignment](../AGENT-02.md) |
| Agent 03 | [Open complete dispatch packet](AGENT-03.md) | [Role prompt](../../PROMPTS/AGENT-03.md) · [CYCLE-04 assignment](../AGENT-03.md) |
| Agent 04 | [Open complete dispatch packet](AGENT-04.md) | [Role prompt](../../PROMPTS/AGENT-04.md) · [CYCLE-04 assignment](../AGENT-04.md) |
| Agent 05 | [Open complete dispatch packet](AGENT-05.md) | [Role prompt](../../PROMPTS/AGENT-05.md) · [CYCLE-04 assignment](../AGENT-05.md) |
| Agent 06 | [Open complete dispatch packet](AGENT-06.md) | [Role prompt](../../PROMPTS/AGENT-06.md) · [CYCLE-04 assignment](../AGENT-06.md) |

## Dispatch protocol

1. Send each agent only its matching `AGENT-XX.md` packet.
2. Require the agent to read the entire packet before touching source.
3. All agents inspect the latest `main` immediately before edits.
4. Work on `main` only. Preserve concurrent commits and exclusive ownership.
5. Update the agent's own ledger and shared status as appropriate.
6. Record exact test commands, outputs and exit codes. Source-only work is `IMPLEMENTED_UNVERIFIED`, never `TESTED_PASS`.
7. A1 performs final integration review after all agents report. Owner-run Windows 11 + Docker Desktop acceptance remains separate.

**Important:** creating these packets makes the instructions ready to hand off; it does not itself launch six independent agent sessions or prove that any agent has started work.
