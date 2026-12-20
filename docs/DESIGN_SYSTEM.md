# AI-Coder Design System — CYCLE-02

**Status:** Editable Figma foundations and core screens created; Figma mobile-chat correction pending due the Starter-plan Figma MCP call limit.  
**Design file:** https://www.figma.com/design/OS7Gw2dSN3pUfB3a0J5so6/AI-Coder-CYCLE-02-Product-Design

## Principles

1. Calm, chat-first layout; product identity remains AI-Coder.
2. Restrained neutral surfaces, subtle dividers, compact controls and clear hierarchy.
3. No decorative dashboard cards or excessive gradients.
4. A visible control must work or be explicitly disabled/planned.
5. Optimize the default app for a local Windows/Docker Desktop workflow; do not add background services or load model files from the UI.

## Foundations documented in Figma

The `01 — Design Foundations` frame contains editable native text and shape layers for the initial palette, typography scale, core component samples and spacing/radius notes. The file also contains local components for the primary/secondary button, active/neutral chip and default composer.

The team design library was inspected. The accessible team library did not return a suitable chat component set or color/spacing variables for this task, so the CYCLE-02 design was built from editable local components and layers. No external proprietary logos/assets were copied. The foundations are not yet published as a shared library or Figma variable collection.

## Initial palette

| Token | Value | Role |
|---|---|---|
| Canvas | `#F8F8F5` | Main app background |
| Sidebar | `#F3F3EF` | Navigation surface |
| Surface | `#FFFFFF` | Composer, popovers and dialog |
| Border | `#E3E3DC` | Quiet dividers |
| Text | `#262821` | Primary text |
| Muted | `#7A7D73` | Supporting text |
| Accent | `#33362B` | Primary action |
| Success | `#597D52` | Connected/verified state |
| Error | `#A64A40` | Failure state |

The Figma foundation frame uses editable fills; the table records the intended token values. A reusable variable collection remains future work.

## Typography and layout

- Product typefaces: DM Sans for interface/body and Manrope for selected display/brand text. Both are available in the Figma file used in CYCLE-02.
- Desktop screen frames: 1440 × 960; design foundations: 1440 × 1040.
- Mobile screen frames: 390 × 844.
- Desktop sidebar: 264px; collapsed rail: 68px.
- Mobile drawer design: 280px over a backdrop.
- Composer component: 720 × 100 in Figma foundation samples.
- Spacing rhythm: 4 / 8 / 12 / 16 / 24 / 32; radii: 6 / 8 / 12 / 16.

## Figma frame index

- Foundations: https://www.figma.com/design/OS7Gw2dSN3pUfB3a0J5so6/AI-Coder-CYCLE-02-Product-Design?node-id=3-17
- Desktop empty chat: https://www.figma.com/design/OS7Gw2dSN3pUfB3a0J5so6/AI-Coder-CYCLE-02-Product-Design?node-id=3-65
- Desktop active conversation: https://www.figma.com/design/OS7Gw2dSN3pUfB3a0J5so6/AI-Coder-CYCLE-02-Product-Design?node-id=3-129
- Collapsed sidebar + model status popover: https://www.figma.com/design/OS7Gw2dSN3pUfB3a0J5so6/AI-Coder-CYCLE-02-Product-Design?node-id=3-192
- Mobile navigation drawer: https://www.figma.com/design/OS7Gw2dSN3pUfB3a0J5so6/AI-Coder-CYCLE-02-Product-Design?node-id=3-230
- Mobile chat: https://www.figma.com/design/OS7Gw2dSN3pUfB3a0J5so6/AI-Coder-CYCLE-02-Product-Design?node-id=3-274 (**layout needs correction**)
- Settings shell: https://www.figma.com/design/OS7Gw2dSN3pUfB3a0J5so6/AI-Coder-CYCLE-02-Product-Design?node-id=3-304

The mobile-chat frame currently contains a clipped/duplicated header and an offset main content group. A corrective Figma edit was attempted but blocked when the Starter plan reached its MCP call limit. Do not treat that frame as approved until it is corrected and visually reviewed.


## CYCLE-03 theme tokens

The existing neutral visual direction is retained. Application surfaces use semantic CSS custom properties instead of independent light-only values.

| Token family | Examples | Purpose |
|---|---|---|
| Surfaces | `--app-bg`, `--surface`, `--surface-soft`, `--surface-sidebar`, `--surface-elevated` | App canvas, controls, panels and navigation |
| Text | `--text-strong`, `--text-primary`, `--text-secondary`, `--muted`, `--subtle` | Readable hierarchy |
| Borders and focus | `--border`, `--border-strong`, `--border-hover`, `--focus-ring` | Separation and keyboard visibility |
| Accent and selection | `--accent`, `--accent-foreground`, `--accent-soft`, `--selected-bg` | Primary actions and selected navigation |
| Semantic status | `--success`, `--danger`, `--warning` and foreground/background/border variants | Health, error and demo notices |
| Depth | `--shadow-xs`, `--shadow-card`, `--shadow-popover`, `--shadow-dialog`, `--overlay` | Theme-aware elevation and backdrops |

The resolved theme uses `data-theme="light"` or `data-theme="dark"` on the document element. The stored preference may be `light`, `dark`, or `system`; System resolves against `prefers-color-scheme`. Theme selection is local to this browser profile.
