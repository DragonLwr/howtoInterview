import { ChangeEvent, FormEvent, useRef, useState } from "react";
import { api } from "../api";
import type { ApiResult } from "../types";
import PredictResultView from "../components/PredictResultView";

const LEVELS = [
  { key: "intern", label: "实习" },
  { key: "junior", label: "校招" },
  { key: "mid", label: "1-3年" },
  { key: "senior", label: "3-5年" },
  { key: "expert", label: "5年+" },
];

const HINTS = [
  "正在解剖 JD 关键词…",
  "正在对照简历，寻找面试官的切入口…",
  "正在推演面试官心理与追问链…",
  "免费模型可能要排队，坚持一下…",
  "正在生成你的专属题库…",
];

export default function PredictPage() {
  const [company, setCompany] = useState("");
  const [position, setPosition] = useState("");
  const [jd, setJd] = useState("");
  const [resumeText, setResumeText] = useState("");
  const [level, setLevel] = useState("mid");
  const [stress, setStress] = useState(false);
  const [loading, setLoading] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState("");
  const [data, setData] = useState<ApiResult | null>(null);
  // 简历文件解析预览
  const [parsing, setParsing] = useState(false);
  const [parseInfo, setParseInfo] = useState<{ name: string; chars: number } | null>(null);
  const [parseError, setParseError] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  /** 选择文件后立即上传解析，把文本填进简历文本框供预览/修改 */
  async function onFileChange(e: ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    setParsing(true);
    setParseError("");
    setParseInfo(null);
    try {
      const fd = new FormData();
      fd.append("resume_file", f);
      const res = await api.parseResume(fd);
      setResumeText(res.text);
      setParseInfo({ name: res.filename || f.name, chars: res.chars });
    } catch (err: any) {
      setParseError(err?.message || String(err));
    } finally {
      setParsing(false);
      // 清空 input，避免提交时把文件再传一遍导致内容重复
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!jd.trim()) {
      setError("请先粘贴招聘信息（JD）");
      return;
    }
    if (!resumeText.trim()) {
      setError("请粘贴简历文本，或上传简历文件并等待解析完成");
      return;
    }
    setError("");
    setData(null);
    setLoading(true);
    setElapsed(0);
    const t0 = Date.now();
    const timer = window.setInterval(() => setElapsed(Math.round((Date.now() - t0) / 1000)), 1000);
    try {
      const fd = new FormData();
      fd.append("company", company.trim());
      fd.append("position", position.trim());
      fd.append("jd", jd);
      fd.append("resume_text", resumeText);
      fd.append("level", level);
      fd.append("stress", stress ? "true" : "false");
      const res = await api.predict(fd);
      setData(res);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err: any) {
      setError(err?.message || String(err));
    } finally {
      window.clearInterval(timer);
      setLoading(false);
    }
  }

  const hint = HINTS[Math.min(Math.floor(elapsed / 6), HINTS.length - 1)];

  return (
    <div className="page">
      <form className="card form" onSubmit={onSubmit}>
        <h2>🎯 面试预测</h2>
        <p className="sub">把 JD 和你的简历喂给 AI 面试官，提前拿到考察方向、高概率题目和追问链</p>

        <div className="grid2">
          <label>
            公司名（选填）
            <input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="如：字节跳动" />
          </label>
          <label>
            应聘岗位（选填）
            <input value={position} onChange={(e) => setPosition(e.target.value)} placeholder="如：Java 后端开发" />
          </label>
        </div>

        <label>
          招聘信息 JD <span className="req">*</span>
          <textarea
            rows={7}
            value={jd}
            onChange={(e) => setJd(e.target.value)}
            placeholder="把招聘网站上该职位的完整描述粘贴进来（岗位职责 + 任职要求）…"
          />
        </label>

        <label>
          简历文本（可直接粘贴，或用下方文件上传自动填入）
          <textarea
            rows={8}
            value={resumeText}
            onChange={(e) => setResumeText(e.target.value)}
            placeholder="粘贴简历全文…（上传文件后会自动解析到这里，可预览并手动修正）"
          />
        </label>

        <div className="file-row">
          <span>上传简历文件自动解析（PDF / Word / TXT，≤10MB）：</span>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.docx,.txt,.md"
            onChange={onFileChange}
            disabled={parsing}
          />
        </div>
        {parsing && <div className="parse-status busy">⏳ 正在解析文件…</div>}
        {!parsing && parseInfo && (
          <div className="parse-status ok">
            ✅ 已解析「{parseInfo.name}」（{parseInfo.chars} 字），内容已填入上方简历文本框，可预览并手动修正后再提交
          </div>
        )}
        {!parsing && parseError && <div className="parse-status err">❌ {parseError}</div>}

        <div className="field-block">
          <span className="field-title">面试难度（模拟不同深度的面试官）</span>
          <div className="seg">
            {LEVELS.map((l) => (
              <button
                type="button"
                key={l.key}
                className={level === l.key ? "seg-btn active" : "seg-btn"}
                onClick={() => setLevel(l.key)}
              >
                {l.label}
              </button>
            ))}
          </div>
        </div>

        <div className="switch-row">
          <span className="switch">
            <input type="checkbox" checked={stress} onChange={(e) => setStress(e.target.checked)} />
            <i />
          </span>
          <span>
            压力面模式 <em>（追问更尖锐，包含质疑式问题）</em>
          </span>
        </div>

        {error && <div className="banner err">{error}</div>}

        <button className="btn primary" type="submit" disabled={loading || parsing}>
          {loading ? `预测中… ${elapsed}s` : "⚡ 开始预测"}
        </button>
      </form>

      {loading && (
        <div className="card loading-card">
          <div className="spinner" />
          <p className="hint-text">{hint}</p>
          <p className="hint-sub">免费模型推理通常需要 20 ~ 90 秒，请不要关闭页面</p>
        </div>
      )}

      {data && <PredictResultView result={data.result} mode={data.mode} />}
    </div>
  );
}
