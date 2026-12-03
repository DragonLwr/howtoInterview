import { settings } from "./settings";
import type {
  AdminKeysStatus,
  ApiResult,
  AudioJob,
  Health,
  ParsedResume,
  RecordDetail,
  RecordItem,
  UsageInfo,
} from "./types";

export interface AdminKeysReply {
  ok: boolean;
  needPassword?: boolean;
  status?: AdminKeysStatus;
  error?: string;
}

async function handle<T>(r: Response): Promise<T> {
  if (!r.ok) {
    let detail = `请求失败（HTTP ${r.status}）`;
    try {
      const j = await r.json();
      if (j?.detail) detail = String(j.detail);
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return (await r.json()) as T;
}

/** 用户自带 Key 时随请求头发送（服务器不落盘） */
function authHeaders(): Record<string, string> {
  const h: Record<string, string> = {};
  const k = settings.getKey();
  if (k) h["X-User-Key"] = k;
  const m = settings.getModel();
  if (m) h["X-User-Model"] = m;
  return h;
}

export const api = {
  health: () => fetch("/api/health").then((r) => handle<Health>(r)),
  usage: () => fetch("/api/usage", { headers: authHeaders() }).then((r) => handle<UsageInfo>(r)),
  parseResume: (form: FormData) =>
    fetch("/api/parse_resume", { method: "POST", body: form }).then((r) =>
      handle<ParsedResume>(r)
    ),
  predict: (form: FormData) =>
    fetch("/api/predict", { method: "POST", body: form, headers: authHeaders() }).then((r) =>
      handle<ApiResult>(r)
    ),
  review: (form: FormData) =>
    fetch("/api/review", { method: "POST", body: form, headers: authHeaders() }).then((r) =>
      handle<ApiResult>(r)
    ),
  /** 上传音频（XHR 以获得上传进度），返回 job_id */
  uploadAudio: (form: FormData, onProgress?: (pct: number) => void): Promise<{ job_id: string }> =>
    new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/review/audio");
      const k = settings.getKey();
      if (k) xhr.setRequestHeader("X-User-Key", k);
      const m = settings.getModel();
      if (m) xhr.setRequestHeader("X-User-Model", m);
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable && onProgress) onProgress(Math.round((e.loaded / e.total) * 100));
      };
      xhr.onload = () => {
        let j: any = null;
        try {
          j = JSON.parse(xhr.responseText);
        } catch {
          /* ignore */
        }
        if (xhr.status >= 200 && xhr.status < 300 && j) resolve(j);
        else reject(new Error((j && j.detail) || `上传失败（HTTP ${xhr.status}）`));
      };
      xhr.onerror = () => reject(new Error("网络错误，上传失败"));
      xhr.send(form);
    }),
  audioJob: (id: string) => fetch(`/api/review/audio/${id}`).then((r) => handle<AudioJob>(r)),
  /** 服务器 Key 状态（本机免密；远程 403 时需要管理员密码） */
  adminKeys: async (): Promise<AdminKeysReply> => {
    const r = await fetch("/api/admin/keys");
    if (r.status === 403) return { ok: false, needPassword: true };
    try {
      return { ok: true, status: await handle<AdminKeysStatus>(r) };
    } catch (e: any) {
      return { ok: false, error: e?.message };
    }
  },
  /** 保存服务器 Key：写入 .env 并立即生效 */
  adminSaveKeys: async (body: Record<string, string>): Promise<AdminKeysReply> => {
    const r = await fetch("/api/admin/keys", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (r.status === 403) return { ok: false, needPassword: true };
    try {
      const j = await handle<AdminKeysStatus & { ok?: boolean }>(r);
      return { ok: true, status: j };
    } catch (e: any) {
      return { ok: false, error: e?.message };
    }
  },
  records: (kind?: string) =>
    fetch(kind ? `/api/records?kind=${kind}` : "/api/records").then((r) => handle<RecordItem[]>(r)),
  record: (id: number) => fetch(`/api/records/${id}`).then((r) => handle<RecordDetail>(r)),
  deleteRecord: (id: number) =>
    fetch(`/api/records/${id}`, { method: "DELETE" }).then((r) => handle<{ ok: boolean }>(r)),
};
