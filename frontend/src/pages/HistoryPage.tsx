import { MouseEvent, useEffect, useState } from "react";
import { api } from "../api";
import type { RecordDetail, RecordItem } from "../types";
import PredictResultView from "../components/PredictResultView";
import ReviewResultView from "../components/ReviewResultView";

export default function HistoryPage() {
  const [items, setItems] = useState<RecordItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [openId, setOpenId] = useState<number | null>(null);
  const [detail, setDetail] = useState<RecordDetail | null>(null);

  async function load() {
    setLoading(true);
    try {
      setItems(await api.records());
      setError("");
    } catch (e: any) {
      setError(e?.message || String(e));
    }
    setLoading(false);
  }

  useEffect(() => {
    load();
  }, []);

  async function toggle(id: number) {
    if (openId === id) {
      setOpenId(null);
      setDetail(null);
      return;
    }
    setOpenId(id);
    setDetail(null);
    try {
      setDetail(await api.record(id));
    } catch {
      /* ignore */
    }
  }

  async function remove(e: MouseEvent, id: number) {
    e.stopPropagation();
    if (!window.confirm("确定删除这条记录吗？")) return;
    try {
      await api.deleteRecord(id);
      if (openId === id) {
        setOpenId(null);
        setDetail(null);
      }
      load();
    } catch {
      /* ignore */
    }
  }

  return (
    <div className="page">
      <div className="card">
        <h2>🗂 历史记录</h2>
        <p className="sub">所有预测与复盘报告都保存在你本机的 SQLite 中，点击展开查看完整报告</p>
        {error && <div className="banner err">{error}</div>}
        {loading && <p className="muted">加载中…</p>}
        {!loading && items.length === 0 && !error && (
          <p className="muted">还没有记录，去生成第一份面试预测吧～</p>
        )}
        <div className="rec-list">
          {items.map((it) => (
            <div key={it.id} className={openId === it.id ? "rec-item open" : "rec-item"} onClick={() => toggle(it.id)}>
              <div className="rec-head">
                <span className={`chip ${it.kind === "predict" ? "cat-project" : "cat-scene"}`}>
                  {it.kind === "predict" ? "预测" : "复盘"}
                </span>
                <b>{it.title || "（无标题）"}</b>
                {it.mode === "mock" && <span className="chip mock">演示</span>}
                <span className="rec-time">{(it.created_at || "").replace("T", " ")}</span>
                <button className="rec-del" onClick={(e) => remove(e, it.id)}>
                  删除
                </button>
              </div>
              {openId === it.id && (
                <div className="rec-body" onClick={(e) => e.stopPropagation()}>
                  {!detail && <p className="muted">加载报告…</p>}
                  {detail && detail.kind === "predict" && (
                    <PredictResultView result={detail.result} mode={detail.mode || undefined} />
                  )}
                  {detail && detail.kind === "review" && (
                    <ReviewResultView
                      result={detail.result}
                      mode={detail.mode || undefined}
                      dialogue={detail.meta?.dialogue}
                      transcript={
                        typeof detail.input?.summary === "string"
                          ? detail.input.summary.replace(/^【[^】]*】\s*/, "")
                          : null
                      }
                    />
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
