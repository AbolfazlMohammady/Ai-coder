export const THEME_STORAGE_KEY = "ai-coder-theme";
export const DEFAULT_THEME_PREFERENCE = "system";

export function normalizeThemePreference(value) {
  return value === "light" || value === "dark" || value === "system"
    ? value
    : DEFAULT_THEME_PREFERENCE;
}

export function resolveThemePreference(preference, systemPrefersDark) {
  const normalized = normalizeThemePreference(preference);
  if (normalized === "system") return systemPrefersDark ? "dark" : "light";
  return normalized;
}

export function getInitialThemePreference(storage) {
  try {
    return normalizeThemePreference(storage?.getItem(THEME_STORAGE_KEY));
  } catch {
    return DEFAULT_THEME_PREFERENCE;
  }
}
