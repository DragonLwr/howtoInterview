export interface Health {
  ok: boolean;
  llm_ready: boolean;
  model: string;
  asr_ready: boolean;
  free_daily_limit: number;
}

export interface UsageInfo {
  mode: "own_key" | "shared" | "mock" | string;
  limit?: number;
  used_today?: number;
  remaining?: number;
}

export interface ApiResult<T = any> {
  id: number;
  mode: "live" | "mock" | string;
  result: T;
}

export interface AdminKeysStatus {
  zhipu: { set: boolean; preview: string };
  dashscope: { set: boolean; preview: string };
  zhipu_model: string;
  asr_model: string;
  free_daily_limit: number;
  admin_password_set: boolean;
}

export interface DialogTurn {
  speaker: string;
  text: string;
}

export interface AudioJob {
  id: string;
  status: "queued" | "transcribing" | "done" | "error" | string;
  stage: string;
  progress: number;
  message: string;
  transcript: string | null;
  dialogue: DialogTurn[] | null;
  mode: string | null;
  result: any | null;
  record_id: number | null;
}

export interface ParsedResume {
  filename: string;
  chars: number;
  text: string;
}

export interface RecordItem {
  id: number;
  kind: "predict" | "review";
  created_at: string;
  title: string | null;
  mode: string | null;
}

export interface RecordDetail extends RecordItem {
  meta: any;
  input: any;
  result: any;
}
