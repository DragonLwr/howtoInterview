import { useState } from "react";
import { arr, num, text } from "../util";

const CAT_CLASS: Record<string, string> = {
  基础: "cat-basic",
  项目深挖: "cat-project",
  场景设计: "cat-scene",
  行为素质: "cat-behavior",
};

function Dots({ n }: { n: number }) {
  return (
    <span className="dots" title={`难度 ${n}/5`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <i key={i} className={i <= n ? "on" : ""} />
      ))}
    </span>
  );
}

export default function QuestionCard({ q, index }: { q: any; index: number }) {
  const [open, setOpen] = useState(index === 0);
  const cat = text(q?.category) || "综合";
  const fus = arr(q?.follow_ups);
  const kps = arr(q?.key_points);

  return (
    <div className={open ? "q-card open" : "q-card"}>
      <div className="q-head" onClick={() => setOpen(!open)}>
        <span className={`chip ${CAT_CLASS[cat] || ""}`}>{cat}</span>
        <span className="q-title">{text(q?.question)}</span>
        <span className="q-side">
          <Dots n={Math.max(1, Math.min(5, num(q?.difficulty, 3)))} />
          <span className="q-toggle">{open ? "−" : "+"}</span>
        </span>
      </div>
      {open && (
        <div className="q-body">
          {q?.intent && (
            <p className="q-intent">
              🎭 <b>面试官意图</b>：{text(q.intent)}
            </p>
          )}
          {fus.length > 0 && (
            <div className="q-block">
              <h5>⛓️ 追问链（一层比一层深）</h5>
              <ol>
                {fus.map((f, i) => (
                  <li key={i}>{text(f)}</li>
                ))}
              </ol>
            </div>
          )}
          {kps.length > 0 && (
            <div className="q-block">
              <h5>✅ 得分要点</h5>
              <ul>
                {kps.map((k, i) => (
                  <li key={i}>{text(k)}</li>
                ))}
              </ul>
            </div>
          )}
          {q?.advice && (
            <p className="q-advice">
              💡 <b>准备建议</b>：{text(q.advice)}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
