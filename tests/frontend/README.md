# Frontend tests and visual verification

All CYCLE-02 frontend test files are under `tests/frontend/`.

## Automated checks

From the repository root on Windows PowerShell:

```powershell
npm --prefix frontend ci
npm --prefix frontend run test
npm --prefix frontend run build
```

`npm run test` uses Node's built-in test runner. It does not add a runtime or development dependency. It covers the production SSE parser and static checks for the current API/UI capability contract.

These tests do not replace browser-based visual verification.

## Manual desktop and mobile review

Start the existing local stack according to the root README and open `http://localhost:8080`.

1. Desktop at 1440×960: inspect sidebar expanded/collapsed, empty state, composer alignment, active model popover, history loading and API-disconnected state.
2. Mobile at 390×844: inspect drawer open/close/backdrop, topbar, messages, composer width, keyboard focus and horizontal overflow.
3. Narrow mobile at 320×740: verify no horizontal page scroll and that send/connection state stays visible.
4. Keyboard: use Tab/Shift+Tab, Enter, Shift+Enter, Ctrl/Cmd+K and Escape. Confirm focus indicators and dialog labels.
5. Local API: with the model profile not running, confirm no green connected state is presented and send is disabled. Start only the configured inference profile to test a real streamed answer.

Capture screenshots manually in the browser or using the team's test harness. Do not mark the UI visually verified until the screenshots have actually been reviewed.


## CYCLE-03 theme checks

The theme helper tests run without React or browser dependencies:

```powershell
node --test tests/frontend/theme-preference.test.mjs
```

They cover supported preference values, invalid-value fallback, OS color-scheme resolution, persisted selection and unavailable browser storage.

For the manual browser pass, test Light/Dark/System, refresh persistence, switching the OS preference while System is selected, focus/Escape dismissal of the appearance popover, dark-mode contrast and the same three viewports above. Automated helper tests do not establish rendered contrast or layout.
