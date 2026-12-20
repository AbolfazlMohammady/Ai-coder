import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const app = await readFile(new URL("../../frontend/src/App.tsx", import.meta.url), "utf8");
const addedCss = await readFile(new URL("../../frontend/src/styles.cycle02.css", import.meta.url), "utf8");
const hook = await readFile(new URL("../../frontend/src/hooks/useChatWorkspace.ts", import.meta.url), "utf8");
const client = await readFile(new URL("../../frontend/src/api/client.ts", import.meta.url), "utf8");

test("does not expose nonfunctional stop or upload controls", () => {
  assert.doesNotMatch(app, /Stop generation|Cancel response/i);
  assert.match(app, /disabled title="File uploads are not implemented yet"/);
});

test("labels planned project and settings surfaces as disabled", () => {
  assert.match(app, /disabled title="Projects are not available yet"/);
  assert.match(app, /disabled title="Settings are not implemented yet"/);
  assert.match(app, /disabled title="Skills and tools registry is not available yet"/);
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

test("clearly labels the backend mock mode as a demo, not an AI model", () => {
  assert.match(client, /mode\?: "mock" \| "local"/);
  assert.match(client, /label\?: string/);
  assert.match(app, /DEMO MOCK — NOT AN AI MODEL/);
  assert.match(app, /Deterministic demo responses/);
});

test("contains mobile layout and reduced-motion rules", () => {
  assert.match(addedCss, /@media \(max-width: 420px\)/);
  assert.match(addedCss, /prefers-reduced-motion/);
});

test("provides keyboard-accessible labels for key interactions", () => {
  assert.match(app, /aria-label="Open navigation"/);
  assert.match(app, /aria-label="Send message"/);
  assert.match(app, /role="dialog"/);
  assert.match(app, /event\.nativeEvent\.isComposing/);
  assert.match(app, /apiState !== "connected"/);
});
