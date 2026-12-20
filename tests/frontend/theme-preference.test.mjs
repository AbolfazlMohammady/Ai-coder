import test from "node:test";
import assert from "node:assert/strict";
import {
  DEFAULT_THEME_PREFERENCE,
  THEME_STORAGE_KEY,
  getInitialThemePreference,
  normalizeThemePreference,
  resolveThemePreference
} from "../../frontend/src/theme-preference.mjs";

test("accepts the three supported appearance preferences", () => {
  assert.equal(normalizeThemePreference("light"), "light");
  assert.equal(normalizeThemePreference("dark"), "dark");
  assert.equal(normalizeThemePreference("system"), "system");
});

test("falls back to system for invalid preferences", () => {
  assert.equal(normalizeThemePreference("sepia"), DEFAULT_THEME_PREFERENCE);
  assert.equal(normalizeThemePreference(null), DEFAULT_THEME_PREFERENCE);
});

test("resolves light and dark preferences without consulting system state", () => {
  assert.equal(resolveThemePreference("light", true), "light");
  assert.equal(resolveThemePreference("dark", false), "dark");
});

test("resolves system preference from the OS color scheme", () => {
  assert.equal(resolveThemePreference("system", true), "dark");
  assert.equal(resolveThemePreference("system", false), "light");
});

test("reads and normalizes a persisted preference", () => {
  const storage = { getItem: (key) => key === THEME_STORAGE_KEY ? "dark" : null };
  assert.equal(getInitialThemePreference(storage), "dark");
});

test("uses system preference when storage is empty, broken or unavailable", () => {
  assert.equal(getInitialThemePreference({ getItem: () => null }), "system");
  assert.equal(getInitialThemePreference({ getItem: () => { throw new Error("blocked"); } }), "system");
  assert.equal(getInitialThemePreference(undefined), "system");
});
