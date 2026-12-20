import { useCallback, useEffect, useState } from "react";
import {
  getInitialThemePreference,
  normalizeThemePreference,
  resolveThemePreference,
  type ThemePreference
} from "../theme-preference.mjs";

function readSavedPreference(): ThemePreference {
  try {
    return getInitialThemePreference(window.localStorage);
  } catch {
    return "system";
  }
}

export function useThemePreference() {
  const [preference, setPreferenceState] = useState<ThemePreference>(readSavedPreference);
  const [systemPrefersDark, setSystemPrefersDark] = useState(
    () => window.matchMedia("(prefers-color-scheme: dark)").matches
  );
  const activeTheme = resolveThemePreference(preference, systemPrefersDark);

  useEffect(() => {
    if (preference !== "system") return;
    const mediaQuery = window.matchMedia("(prefers-color-scheme: dark)");
    const handleChange = (event: MediaQueryListEvent) => setSystemPrefersDark(event.matches);
    setSystemPrefersDark(mediaQuery.matches);
    mediaQuery.addEventListener("change", handleChange);
    return () => mediaQuery.removeEventListener("change", handleChange);
  }, [preference]);

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = activeTheme;
    root.style.colorScheme = activeTheme;
    const themeColor = document.querySelector<HTMLMetaElement>('meta[name="theme-color"]');
    if (themeColor) themeColor.content = activeTheme === "dark" ? "#171814" : "#fbfbf9";
    try {
      window.localStorage.setItem("ai-coder-theme", preference);
    } catch {
      // Apply the visual preference even if browser storage is unavailable.
    }
  }, [activeTheme, preference]);

  const setPreference = useCallback((value: ThemePreference) => {
    setPreferenceState(normalizeThemePreference(value));
  }, []);

  return { preference, activeTheme, setPreference };
}
