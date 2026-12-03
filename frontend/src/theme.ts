/** 深浅色主题：默认跟随系统，用户手动切换后记住选择（localStorage） */
export type Theme = "dark" | "light";

const STORE = "fav_theme";

export function getTheme(): Theme {
  try {
    const t = localStorage.getItem(STORE);
    if (t === "light" || t === "dark") return t;
  } catch {
    /* ignore */
  }
  return window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches
    ? "light"
    : "dark";
}

export function applyTheme(t: Theme): void {
  document.documentElement.dataset.theme = t;
  try {
    localStorage.setItem(STORE, t);
  } catch {
    /* ignore */
  }
}
