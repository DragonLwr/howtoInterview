/** 用户自带 Key 的本地存取：只存在用户自己浏览器的 localStorage，服务器不落盘 */
const KEY_STORE = "fav_user_key";
const MODEL_STORE = "fav_user_model";

export const settings = {
  getKey(): string {
    try {
      return localStorage.getItem(KEY_STORE) || "";
    } catch {
      return "";
    }
  },
  setKey(v: string): void {
    const t = v.trim();
    try {
      if (t) localStorage.setItem(KEY_STORE, t);
      else localStorage.removeItem(KEY_STORE);
    } catch {
      /* 隐私模式等场景下 localStorage 不可用，静默失败 */
    }
  },
  getModel(): string {
    try {
      return localStorage.getItem(MODEL_STORE) || "";
    } catch {
      return "";
    }
  },
  setModel(v: string): void {
    const t = v.trim();
    try {
      if (t) localStorage.setItem(MODEL_STORE, t);
      else localStorage.removeItem(MODEL_STORE);
    } catch {
      /* ignore */
    }
  },
};
