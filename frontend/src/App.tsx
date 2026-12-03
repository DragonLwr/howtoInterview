import { useEffect, useState } from "react";
import { api } from "./api";
import { settings } from "./settings";
import { applyTheme, getTheme, type Theme } from "./theme";
import type { Health } from "./types";
import PredictPage from "./pages/PredictPage";
import ReviewPage from "./pages/ReviewPage";
import HistoryPage from "./pages/HistoryPage";
import SettingsPage from "./pages/SettingsPage";

type Tab = "predict" | "review" | "history" | "settings";

const TABS: { key: Tab; label: string }[] = [
  { key: "predict", label: "🎯 面试预测" },
  { key: "review", label: "🧾 面试结算" },
  { key: "history", label: "🗂 历史记录" },
  { key: "settings", label: "⚙️ 设置" },
];

export default function App() {
  const [tab, setTab] = useState<Tab>("predict");
  const [health, setHealth] = useState<Health | null>(null);
  const [theme, setTheme] = useState<Theme>(() => getTheme());

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, [tab]);

  const refreshHealth = () => {
    api
      .health()
      .then(setHealth)
      .catch(() => {});
  };

  return (
    <div className="app">
      <header className="hero">
        <div className="hero-top">
          <div>
            <div className="logo">⚡ 面试复仇者</div>
            <p className="tagline">预测每一场面试，赢回每一次复盘</p>
          </div>
          <button
            type="button"
            className="theme-btn"
            title={theme === "dark" ? "切换到浅色模式" : "切换到深色模式"}
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          >
            {theme === "dark" ? "🌙" : "☀️"}
          </button>
        </div>
        <nav className="tabs">
          {TABS.map((t) => (
            <button
              key={t.key}
              type="button"
              className={tab === t.key ? "tab active" : "tab"}
              onClick={() => setTab(t.key)}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>

      {health && !health.llm_ready && !settings.getKey() && (
        <div className="banner warn">
          当前为<b>演示模式</b>（返回示例数据，功能流程完全一致）。两种方式使用真实模型：①
          到「⚙️ 设置」页填入<b>你自己的免费智谱 Key</b>（推荐，注册约 3 分钟，不限次数）；②
          站长在服务器 <code>.env</code> 配置 <code>ZHIPU_API_KEY</code> 共享给所有用户（每 IP
          每天限 {health.free_daily_limit} 次）。
        </div>
      )}

      <main className="main">
        {tab === "predict" && <PredictPage />}
        {tab === "review" && <ReviewPage onGoSettings={() => setTab("settings")} />}
        {tab === "history" && <HistoryPage />}
        {tab === "settings" && <SettingsPage onSaved={refreshHealth} />}
      </main>

      <footer className="footer">
        面试复仇者 · 由智谱 GLM 免费模型驱动 · 数据全部保存在本机
        <br />
        ⚖️ 合规提醒：上传面试录音前，请确保已获得对方同意并符合当地法律法规
      </footer>
    </div>
  );
}
