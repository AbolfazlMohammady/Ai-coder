# AI-Coder Design System

**Status:** Initial frontend token system and core chat surfaces implemented.  
**Date:** 2026-12-20

## Design principles

1. Calm, focused and chat-first.
2. Strong typographic hierarchy; avoid oversized dashboard-like headings outside the empty state.
3. Neutral surfaces with one restrained charcoal accent.
4. Subtle borders and low-elevation shadows; avoid unnecessary gradients and card grids.
5. Every visible affordance must work or be explicitly disabled and labelled as planned.
6. Support keyboard navigation, touch-sized controls and reduced motion.

## Color tokens

| Token | Value | Use |
|---|---|---|
| `--surface` | `#ffffff` | Composer, dialogs, popovers |
| `--surface-soft` | `#f7f7f4` | Soft content surfaces |
| `--surface-sidebar` | `#f6f6f3` | Navigation |
| `--border` | `#e9e9e4` | Quiet dividers |
| `--border-strong` | `#deded7` | Composer and controls |
| `--text` | `#282921` | Primary text |
| `--muted` | `#898a80` | Supporting text |
| `--accent` | `#303229` | Primary action |
| `--accent-soft` | `#eaeae4` | Selected navigation |
| `--danger` | `#a64b43` | Errors |

The initial implementation is light-theme only. Dark theme is a planned token extension, not currently exposed as a working setting.

## Typography

- UI/body: DM Sans.
- Display and brand wordmark: Manrope.
- Body copy: 12–13px with 1.65–1.82 line-height in chat contexts.
- Navigation and secondary labels: 9–11px.
- Use sentence case for product labels.

Fonts are loaded from Google Fonts in the current stylesheet. A production offline/self-host deployment should package licensed font assets or document the external font request and provide a system-font fallback.

## Layout and spacing

- Sidebar: 264px desktop, 280px mobile drawer.
- Top bar: 55px desktop, 53px mobile.
- Composer maximum width: 790px.
- Message column maximum width: 760px.
- Controls use compact 6–13px internal spacing and 7–13px radii.
- Main surfaces remain fluid and support narrow 320px viewports.

## Interaction states

- Hover: subtle surface shift and border emphasis.
- Focus: visible 2px outline with offset.
- Disabled: muted native disabled controls with explanatory title/label.
- Connected: muted green status dot.
- Disconnected: neutral/warm status dot and disabled send action when the model endpoint is unhealthy.
- Error: dismissible inline alert; no success state is shown without API evidence.
- Reduced motion: transition and animation durations are minimized when requested by the OS.

## Icons and assets

Use Lucide React icons already installed in the project. Do not introduce proprietary logos, Claude assets or unlicensed imagery.
