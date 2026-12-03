import { num } from "../util";

export default function ScoreRing({ score, label }: { score: unknown; label?: string }) {
  const pct = Math.max(0, Math.min(100, Math.round(num(score))));
  const color = pct >= 75 ? "var(--green)" : pct >= 55 ? "var(--acc-2)" : "var(--red)";
  return (
    <div
      className="ring"
      style={{ background: `conic-gradient(${color} ${pct * 3.6}deg, var(--ring-track) 0deg)` }}
      title={`${label || "得分"} ${pct}`}
    >
      <div className="ring-inner">
        <b style={{ color }}>{pct}</b>
        <span>{label || "分"}</span>
      </div>
    </div>
  );
}
