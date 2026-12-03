import { FormEvent, useEffect, useRef, useState } from "react";
import { api } from "../api";
import type { ApiResult, AudioJob } from "../types";
import ReviewResultView from "../components/ReviewResultView";

const HINTS = [
  "正在阅读你的面试回忆…",
  "正在还原问答现场…",
  "正在定位薄弱点与失分点…",
  "正在制定补强计划…",
  "正在挑选 B 站学习资源…",
];

const PLACEHOLDER = `趁着记忆新鲜，尽量详细地写下来，越具体复盘越狠。参考格式：

· 岗位与轮次：xx公司 Java后端 二面
· 面试官问了：HashMap 怎么保证线程安全？
· 我当时答：说了 synchronized……被追问 JDK8 的改动后没答上来
· 还记得的问题：MySQL 索引失效场景、Redis 和 MySQL 双写一致性…
· 我的感受：项目深挖环节最虚，被问到 QPS 数据时卡壳了`;

const AUDIO_HINTS = [
  "正在上传音频…",
  "服务器解码切分中…",
  "正在逐段转写（30 分钟录音约需 2-4 分钟）…",
  "转写完成，AI 正在复盘…",
];

export default function ReviewPage({ onGoSettings }: { onGoSettings?: () => void }) {
  const [mode, setMode] = useState<"text" | "audio">("text");
  // 共享字段
  const [position, setPosition] = useState("");
  const [jd, setJd] = useState("");
  // 文字模式
  const [summary, setSummary] = useState("");
  const [loading, setLoading] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState("");
  const [data, setData] = useState<ApiResult | null>(null);
  // 语音模式
  const [asrReady, setAsrReady] = useState<boolean | null>(null);
  const [language, setLanguage] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadPct, setUploadPct] = useState(0);
  const [job, setJob] = useState<AudioJob | null>(null);
  const [audioError, setAudioError] = useState("");
  const audioRef = useRef<HTMLInputElement>(null);
  const pollRef = useRef<number | null>(null);

  useEffect(
    () => () => {
      if (pollRef.current) window.clearInterval(pollRef.current);
    },
    []
  );

  // 切到语音模式时检查百炼 ASR 是否就绪，未就绪则展示开通条件清单
  useEffect(() => {
    if (mode !== "audio") return;
    api
      .health()
      .then((h) => setAsrReady(h.asr_ready))
      .catch(() => setAsrReady(null));
  }, [mode]);

  const hint = HINTS[Math.min(Math.floor(elapsed / 6), HINTS.length - 1)];

  function stopPolling() {
    if (pollRef.current) {
      window.clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!summary.trim()) {
      setError("请先写下这场面试的回忆总结");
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
      fd.append("position", position.trim());
      fd.append("jd", jd);
      fd.append("summary", summary);
      const res = await api.review(fd);
      setData(res);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err: any) {
      setError(err?.message || String(err));
    } finally {
      window.clearInterval(timer);
      setLoading(false);
    }
  }

  async function onAudioSubmit(e: FormEvent) {
    e.preventDefault();
    const f = audioRef.current?.files?.[0];
    if (!f) {
      setAudioError("请先选择面试录音/录像文件");
      return;
    }
    setAudioError("");
    setJob(null);
    setData(null);
    setUploading(true);
    setUploadPct(0);
    try {
      const fd = new FormData();
      fd.append("audio_file", f);
      fd.append("position", position.trim());
      fd.append("jd", jd);
      fd.append("language", language);
      const { job_id } = await api.uploadAudio(fd, setUploadPct);
      setUploading(false);
      stopPolling();
      pollRef.current = window.setInterval(async () => {
        try {
          const j = await api.audioJob(job_id);
          setJob(j);
          if (j.status === "done" || j.status === "error") {
            stopPolling();
            if (j.status === "done") window.scrollTo({ top: 0, behavior: "smooth" });
          }
        } catch (err: any) {
          setAudioError(err?.message || String(err));
          stopPolling();
        }
      }, 3000);
    } catch (err: any) {
      setAudioError(err?.message || String(err));
      setUploading(false);
    }
  }

  const audioBusy =
    uploading || (!!job && job.status !== "done" && job.status !== "error");
  const audioHint = uploading
    ? AUDIO_HINTS[0]
    : job
      ? AUDIO_HINTS[Math.min(Math.ceil((job.progress || 0) * 3), AUDIO_HINTS.length - 1)]
      : "";

  return (
    <div className="page">
      <form className="card form" onSubmit={mode === "text" ? onSubmit : onAudioSubmit}>
        <h2>🧾 面试结算</h2>
        <p className="sub">
          面试结束后趁记忆新鲜写下回忆，或直接上传合法录制的面试音频，AI 帮你定位薄弱点、生成补强计划和
          B 站学习资源
        </p>

        <div className="seg wide">
          <button
            type="button"
            className={mode === "text" ? "seg-btn active" : "seg-btn"}
            onClick={() => setMode("text")}
          >
            📝 文字总结
          </button>
          <button
            type="button"
            className={mode === "audio" ? "seg-btn active" : "seg-btn"}
            onClick={() => setMode("audio")}
          >
            🎙 上传录音
          </button>
        </div>

        <label>
          公司 / 岗位（选填）
          <input
            value={position}
            onChange={(e) => setPosition(e.target.value)}
            placeholder="如：xx公司 Java 后端 · 二面"
          />
        </label>

        <label>
          招聘 JD（选填，填了复盘更准）
          <textarea rows={3} value={jd} onChange={(e) => setJd(e.target.value)} placeholder="粘贴该岗位的 JD…" />
        </label>

        {mode === "text" ? (
          <>
            <label>
              面试回忆总结 <span className="req">*</span>
              <textarea rows={13} value={summary} onChange={(e) => setSummary(e.target.value)} placeholder={PLACEHOLDER} />
            </label>
            {error && <div className="banner err">{error}</div>}
            <button className="btn primary" type="submit" disabled={loading}>
              {loading ? `复盘中… ${elapsed}s` : "⚡ 开始结算"}
            </button>
          </>
        ) : (
          <>
            {asrReady === false && (
              <div className="asr-req">
                <h3>🎙 语音转写开通条件（全部完成才能使用）</h3>
                <ol>
                  <li>
                    注册阿里云账号并完成实名认证，打开{" "}
                    <a href="https://bailian.console.aliyun.com/" target="_blank" rel="noreferrer">
                      百炼控制台
                    </a>
                  </li>
                  <li>
                    控制台 → API-KEY → 创建 Key（<code>sk-</code> 开头，只显示一次，立即复制）
                  </li>
                  <li>
                    在「模型广场」搜索 <code>qwen3-asr-flash</code> 点击「立即开通」（免费模型也要开通，
                    未开通时调用会报 AccessDenied.Unpurchased）
                  </li>
                  <li>
                    把 Key 填入「⚙️ 设置 → 服务器密钥」输入框保存（<b>立即生效，无需改文件、无需重启</b>
                    ），或填入项目根目录 <code>.env</code> 的 <code>DASHSCOPE_API_KEY=</code> 后重启服务
                  </li>
                </ol>
                {onGoSettings && (
                  <button type="button" className="btn ghost" onClick={onGoSettings}>
                    去 ⚙️ 设置页填 Key
                  </button>
                )}
                <p className="muted sm">
                  · Key 若为 <code>sk-ws-</code> 开头（业务空间 Key），需该空间也开通此模型，或改用默认空间的 Key
                  <br />· 费用约 0.00033 元/秒音频，新用户免费额度优先扣，30 分钟面试 ≈ 0.6 元
                  <br />· 无需安装 ffmpeg；单文件 ≤500MB、音频 ≤3 小时；音频与切片在转写完成后立即删除
                </p>
              </div>
            )}
            {asrReady === true && (
              <div className="parse-status ok">✅ 语音转写已就绪（百炼 qwen3-asr-flash）</div>
            )}
            <label>
              面试录音 / 录像文件 <span className="req">*</span>
              <br />
              <span className="muted sm">支持 mp3 / m4a / wav / aac / flac / ogg / mp4 / webm 等，≤500MB，最长 3 小时</span>
              <input
                ref={audioRef}
                type="file"
                accept="audio/*,video/*,.mp3,.m4a,.wav,.aac,.flac,.ogg,.opus,.amr,.wma,.mp4,.webm,.mov,.mkv"
              />
            </label>

            <div className="field-block">
              <span className="field-title">面试语言（指定后可提升识别准确率）</span>
              <div className="seg">
                {[
                  { k: "", l: "自动" },
                  { k: "zh", l: "中文" },
                  { k: "en", l: "英文" },
                ].map((o) => (
                  <button
                    type="button"
                    key={o.k || "auto"}
                    className={language === o.k ? "seg-btn active" : "seg-btn"}
                    onClick={() => setLanguage(o.k)}
                  >
                    {o.l}
                  </button>
                ))}
              </div>
            </div>

            <p className="muted sm compliance-note">
              ⚖️ 请确保录音已取得对方同意并合法持有。文件仅用于本次分析，转写完成后立即从服务器删除，只保留文字报告。
            </p>

            {audioError && <div className="banner err">{audioError}</div>}

            <button className="btn primary" type="submit" disabled={audioBusy || asrReady === false}>
              {uploading
                ? `上传中… ${uploadPct}%`
                : audioBusy
                  ? "解析中…"
                  : asrReady === false
                    ? "请先完成上方百炼开通四步"
                    : "🎙 上传并解析"}
            </button>

            {(uploading || (job && job.status !== "error")) && (
              <div className="job-progress">
                <p className="job-stage">
                  {uploading ? `上传中 ${uploadPct}%` : `${job?.stage || ""}（${Math.round((job?.progress || 0) * 100)}%）`}
                </p>
                <div className="job-bar">
                  <i style={{ width: `${uploading ? uploadPct : Math.max(2, (job?.progress || 0) * 100)}%` }} />
                </div>
                {!uploading && <p className="hint-sub">{audioHint} 期间请不要关闭页面</p>}
              </div>
            )}
            {job?.status === "error" && <div className="banner err inline">❌ {job.message || "解析失败"}</div>}
          </>
        )}
      </form>

      {mode === "text" && loading && (
        <div className="card loading-card">
          <div className="spinner" />
          <p className="hint-text">{hint}</p>
          <p className="hint-sub">免费模型推理通常需要 20 ~ 90 秒，请不要关闭页面</p>
        </div>
      )}

      {mode === "text" && data && <ReviewResultView result={data.result} mode={data.mode} />}

      {mode === "audio" && job?.status === "done" && (
        <ReviewResultView
          result={job.result}
          mode={job.mode || undefined}
          dialogue={job.dialogue}
          transcript={job.transcript}
        />
      )}
    </div>
  );
}
