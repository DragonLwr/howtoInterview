import { arr, num, text } from "../util";
import ScoreRing from "./ScoreRing";
import QuestionCard from "./QuestionCard";

export default function PredictResultView({ result, mode }: { result: any; mode?: string }) {
  const r = result || {};
  const ma = r.match_analysis || {};
  const ci = r.company_insight || {};
  const dirs = arr(r.directions);
  const qs = arr(r.questions);

  return (
    <div className="result">
      {mode === "mock" && (
        <div className="banner warn inline">
          当前为<b>演示模式</b>，以下是示例数据。在 <code>.env</code> 填入智谱 API Key
          并重启服务后，即可生成针对你简历的个性化预测。
        </div>
      )}

      <section className="card">
        <h3>📊 简历 × 岗位匹配度</h3>
        <div className="match-row">
          <ScoreRing score={ma.score} label="匹配" />
          <div className="match-main">
            <p className="match-summary">{text(ma.summary)}</p>
            <div className="sr-cols">
              <div>
                <h5 className="good-t">✔ 优势</h5>
                <ul>
                  {arr(ma.strengths).map((s, i) => (
                    <li key={i}>{text(s)}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h5 className="bad-t">⚠ 风险</h5>
                <ul>
                  {arr(ma.risks).map((s, i) => (
                    <li key={i}>{text(s)}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="card">
        <h3>🏢 公司洞察</h3>
        <div className="chip-row">
          {arr(ci.tech_focus).map((t, i) => (
            <span className="chip cat-basic" key={i}>
              {text(t)}
            </span>
          ))}
        </div>
        {ci.business_guess && (
          <p className="insight-p">
            <b>业务推测：</b>
            {text(ci.business_guess)}
          </p>
        )}
        {ci.interview_style && (
          <p className="insight-p">
            <b>面试风格：</b>
            {text(ci.interview_style)}
          </p>
        )}
      </section>

      {dirs.length > 0 && (
        <section className="card">
          <h3>🧭 考察方向分布</h3>
          {dirs.map((d, i) => (
            <div className="dir" key={i}>
              <div className="dir-head">
                <b>{text(d?.name)}</b>
                <span>{num(d?.weight)}%</span>
              </div>
              <div className="dir-bar">
                <i style={{ width: `${Math.min(100, num(d?.weight))}%` }} />
              </div>
              {d?.reason && <p className="dir-reason">{text(d.reason)}</p>}
            </div>
          ))}
        </section>
      )}

      <section>
        <h3 className="sec-title">🔥 高概率题目预测（{qs.length} 道 · 点击展开追问链）</h3>
        {qs.map((q, i) => (
          <QuestionCard key={i} q={q} index={i} />
        ))}
      </section>

      {arr(r.red_flags).length > 0 && (
        <section className="card alert">
          <h3>🚩 简历红旗预警（面试官可能揪住的点）</h3>
          <ul>
            {arr(r.red_flags).map((s, i) => (
              <li key={i}>{text(s)}</li>
            ))}
          </ul>
        </section>
      )}

      {arr(r.prep_priority).length > 0 && (
        <section className="card">
          <h3>📌 备考优先级</h3>
          <ol className="prio">
            {arr(r.prep_priority).map((s, i) => (
              <li key={i}>{text(s)}</li>
            ))}
          </ol>
        </section>
      )}
    </div>
  );
}
