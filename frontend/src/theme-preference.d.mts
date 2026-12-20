export type ThemePreference = "light" | "dark" | "system";
export type ResolvedTheme = "light" | "dark";
export const THEME_STORAGE_KEY: string;
export const DEFAULT_THEME_PREFERENCE: ThemePreference;
export function normalizeThemePreference(value: unknown): ThemePreference;
export function resolveThemePreference(preference: unknown, systemPrefersDark: boolean): ResolvedTheme;
export function getInitialThemePreference(storage?: Pick<Storage, "getItem"> | null): ThemePreference;
