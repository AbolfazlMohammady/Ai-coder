import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const app = await readFile(new URL("../../frontend/src/App.tsx", import.meta.url), "utf8");
const addedCss = await readFile(new URL("../../frontend/src/styles.cycle02.css", import.meta.url), "utf8");
const baseCss = await readFile(new URL("../../frontend/src/styles.css", import.meta.url), "utf8");
const hook = await readFile(new URL("../../frontend/src/hooks/useChatWorkspace.ts", import.meta.url), "utf8");
const themeHook = await readFile(new URL("../../frontend/src/hooks/useThemePreference.ts", import.meta.url), "utf8");
const client = await readFile(new URL("../../frontend/src/api/client.ts", import.meta.url), "utf8");
const indexHtml = await readFile(new URL("../../frontend/index.html", import.meta.url), "utf8");

test("does not present unavailable upload, project, skills or agent features as active controls", () => {
  assert.doesNotMatch(app, /File uploads are not implemented|Agent mode planned|Projects are not available|Skills and tools registry/);
  assert.doesNotMatch(app, /FolderKanban|WandSparkles|attachment-button|disabled-nav/);
  assert.doesNotMatch(app, /Stop generation|Cancel response/i);
});

test("provides connected, disconnected, loading, empty and failed stream states", () => {
  for (const state of ["checking", "connected", "disconnected"]) assert.match(hook, new RegExp(state));
  for (const state of ["connecting", "streaming", "completed", "empty", "failed"]) assert.match(hook, new RegExp(state));
  assert.match(app, /Loading conversation/);
  assert.match(app, /empty-response/);
  assert.match(app, /connection-banner/);
});

test("uses the current conversation and active-model API endpoints only", () => {
  assert.match(client, /\/api\/conversations/);
  assert.match(client, /\/api\/models\/active/);
  assert.doesNotMatch(client, /https:\/\/api\.openai\.com/);
});

test("clearly labels deterministic mock mode as a demo, not an AI model", () => {
  assert.match(client, /mode\?: "mock" \| "local"/);
  assert.match(client, /label\?: string/);
  assert.match(app, /DEMO MOCK — NOT AN AI MODEL/);
  assert.match(app, /Deterministic demo responses/);
});

test("exposes accessible light, dark and system theme choices", () => {
  assert.match(app, /Change appearance\. Current setting/);
  assert.match(app, /aria-pressed=\{themePreference === value\}/);
  assert.match(themeHook, /prefers-color-scheme: dark/);
  assert.match(themeHook, /localStorage\.setItem/);
});

test("sets the theme before React paints and uses semantic light/dark tokens", () => {
  assert.ok(indexHtml.indexOf("ai-coder-theme") < indexHtml.indexOf('id="root"'));
  assert.match(baseCss, /:root\[data-theme="dark"\]/);
  assert.match(baseCss, /var\(--surface\)/);
  assert.match(addedCss, /var\(--warning-bg\)/);
});

test("keeps keyboard navigation, focus and reduced-motion affordances", () => {
  assert.match(app, /aria-label="Open navigation"/);
  assert.match(app, /aria-label="Send message"/);
  assert.match(app, /role="dialog"/);
  assert.match(app, /event\.nativeEvent\.isComposing/);
  assert.match(app, /apiState !== "connected"/);
  assert.match(baseCss, /:focus-visible/);
  assert.match(addedCss, /prefers-reduced-motion/);
});

test("does not use disabled navigation controls for features outside the current API", () => {
  assert.doesNotMatch(app, /disabled-nav|Settings are not implemented yet/);
  assert.match(app, /className="nav-item active" aria-current="page"/);
});
