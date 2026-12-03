import { arr, num, text } from "../util";
import ScoreRing from "./ScoreRing";
import type { DialogTurn } from "../types";

const SEV_CLASS: Record<string, string> = {
  高: "sev-high",
  中: "sev-mid",
  低: "sev-low",
};

const SPEAKER_CLASS: Record<string, string> = {
  面试官: "dlg-interviewer",
  候选人: "dlg-candidate",
};

export default function ReviewResultView({
  result,
  mode,
  dialogue,
  transcript,
}: {
  result: any;
  mode?: string;
  dialogue?: DialogTurn[] | null;
  transcript?: string | null;
}) {
  const r = result || {};
  const ov = r.overall || {};
  const qas = arr(r.qa_review);
  const weaks = arr(r.weaknesses);
  const plan = r.study_plan || {};
  const bilis = arr(r.bilibili);
  const tips = arr(r.next_tips);
  const dlg = arr(dialogue) as DialogTurn[];

  return (
    <div className="result">
      {mode === "mock" && (
        <div className="banner warn inline">
          ⚠️ 当前为<b>演示模式</b>，以下是<b>示例数据，不是对你面试的真实分析</b>。在 <code>.env</code>{" "}
          填入智谱 API Key 并重启服务后，即可获得真实复盘。
        </div>
      )}

      {(dlg.length > 0 || transcript) && (
        <details className="card transcript-card">
          <summary>
            {dlg.length > 0
              ? `💬 查看面试对话全文（${dlg.length} 轮，已按说话人整理）`
              : `📜 查看转写全文（${(transcript || "").length} 字）`}
          </summary>
          {dlg.length > 0 ? (
            <div className="dialogue">
              {dlg.map((t, i) => (
                <div key={i} className={`dlg ${SPEAKER_CLASS[text(t?.speaker)] || "dlg-other"}`}>
                  <span className="dlg-speaker">{text(t?.speaker) || "其他"}</span>
                  <p>{text(t?.text)}</p>
                </div>
              ))}
            </div>
          ) : (
            <pre className="transcript">{transcript}</pre>
          )}
        </details>
      )}

      <section className="card">
        <h3>🧾 本场总评</h3>
        <div className="match-row">
          <ScoreRing score={ov.score} label="表现" />
          <div className="match-main">
            <p className="match-summary">{text(ov.summary)}</p>
            {ov.pass_chance && (
              <p className="pass-chance">
                🎲 <b>通过可能性：</b>
                {text(ov.pass_chance)}
              </p>
            )}
          </div>
        </div>
      </section>

      {qas.length > 0 && (
        <section>
          <h3 className="sec-title">💬 逐题点评</h3>
          {qas.map((qa, i) => {
            const s = num(qa?.score);
            return (
              <div className="qa-card card" key={i}>
                <div className="qa-head">
                  <b>
                    Q{i + 1}. {text(qa?.question)}
                  </b>
                  <span className={`qa-score ${s >= 7 ? "good" : s >= 5 ? "mid" : "bad"}`}>{s}/10</span>
                </div>
                {qa?.my_answer && <p className="qa-mine">🗣 你的回答：{text(qa.my_answer)}</p>}
                {qa?.comment && <p className="qa-comment">📝 点评：{text(qa.comment)}</p>}
                {qa?.better_answer && (
                  <div className="qa-better">
                    <b>💎 更好的回答：</b>
                    {text(qa.better_answer)}
                  </div>
                )}
              </div>
            );
          })}
        </section>
      )}

      {weaks.length > 0 && (
        <section className="card">
          <h3>🩹 薄弱点清单</h3>
          {weaks.map((w, i) => (
            <div className="weak" key={i}>
              <div className="weak-head">
                <span className={`chip ${SEV_CLASS[text(w?.severity)] || ""}`}>{text(w?.severity) || "—"}</span>
                <b>{text(w?.topic)}</b>
              </div>
              {w?.evidence && <p className="weak-ev">证据：{text(w.evidence)}</p>}
              {w?.fix && <p className="weak-fix">补救：{text(w.fix)}</p>}
            </div>
          ))}
        </section>
      )}

      <section className="card">
        <h3>📅 知识补强计划</h3>
        <div className="plan-cols">
          <div>
            <h5>⚡ 7 天冲刺</h5>
            <ul>
              {arr(plan.week1).map((s, i) => (
                <li key={i}>{text(s)}</li>
              ))}
            </ul>
          </div>
          <div>
            <h5>🗓 30 天系统</h5>
            <ul>
              {arr(plan.month1).map((s, i) => (
                <li key={i}>{text(s)}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {bilis.length > 0 && (
        <section className="card">
          <h3>📺 B 站补强资源</h3>
          <p className="muted sm bili-note">
            点击关键词直达 B 站搜索结果；UP 主为模型推荐、信息可能过时，请以搜索结果为准。
          </p>
          {bilis.map((b, i) => (
            <div className="bili" key={i}>
              <a
                className="bili-chip"
                href={`https://search.bilibili.com/all?keyword=${encodeURIComponent(text(b?.keyword))}`}
                target="_blank"
                rel="noreferrer"
              >
                ▶ {text(b?.keyword)}
              </a>
              {b?.reason && <span className="bili-reason">{text(b.reason)}</span>}
              {arr(b?.known_ups).length > 0 && (
                <p className="bili-ups">推荐搜索：{arr(b.known_ups).map(text).join(" / ")}</p>
              )}
            </div>
          ))}
        </section>
      )}

      {tips.length > 0 && (
        <section className="card">
          <h3>🎯 下一场面试临场提示</h3>
          <ul>
            {tips.map((s, i) => (
              <li key={i}>{text(s)}</li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
