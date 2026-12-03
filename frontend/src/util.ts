/** 防御性取值：LLM 输出结构可能不完整，渲染前一律过一遍这些函数 */
export function arr(v: unknown): any[] {
  return Array.isArray(v) ? v : [];
}

export function str(v: unknown): string {
  if (typeof v === "string") return v;
  if (v == null) return "";
  return String(v);
}

export function num(v: unknown, fallback = 0): number {
  const n = Number(v);
  return Number.isFinite(n) ? n : fallback;
}

const MAIN_KEYS = [
  "flag", "risk", "issue", "problem", "point", "doubt", "weakness",
  "question", "text", "content", "title", "name", "summary", "description",
];
const ADVICE_KEYS = [
  "advice", "response", "handling", "handle", "suggestion", "fix",
  "solution", "answer", "preparation", "counter",
];

/**
 * 把 LLM 返回的任意结构（字符串 / 对象 / 数组）转成可读文本。
 * 模型偶尔不遵守 schema 把数组元素写成对象，直接拼接会出现 [object Object]。
 */
export function text(v: unknown): string {
  if (v == null) return "";
  if (typeof v === "string") return v;
  if (typeof v === "number" || typeof v === "boolean") return String(v);
  if (Array.isArray(v)) return v.map(text).filter(Boolean).join("；");
  if (typeof v === "object") {
    const o = v as Record<string, unknown>;
    const pick = (keys: string[]) =>
      keys.map((k) => o[k]).find((x): x is string => typeof x === "string" && x.trim() !== "");
    const main = pick(MAIN_KEYS);
    const advice = pick(ADVICE_KEYS);
    if (main || advice) {
      return [main ? text(main) : "", advice ? `应对：${text(advice)}` : ""]
        .filter(Boolean)
        .join("　");
    }
    return Object.values(o)
      .map(text)
      .filter(Boolean)
      .join("；");
  }
  return String(v);
}
