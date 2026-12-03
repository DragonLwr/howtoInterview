import { useEffect, useState } from "react";
import { api } from "../api";
import { settings } from "../settings";
import type { AdminKeysStatus, UsageInfo } from "../types";

export default function SettingsPage({ onSaved }: { onSaved?: () => void }) {
  // ---- 访客自带 Key（存浏览器） ----
  const [key, setKey] = useState(settings.getKey());
  const [model, setModel] = useState(settings.getModel() || "glm-4.7-flash");
  const [show, setShow] = useState(false);
  const [usage, setUsage] = useState<UsageInfo | null>(null);
  const [saved, setSaved] = useState(false);

  // ---- 服务器 Key（站长，写 .env 立即生效） ----
  const [srv, setSrv] = useState<AdminKeysStatus | null>(null);
  const [needPw, setNeedPw] = useState(false);
  const [pw, setPw] = useState("");
  const [srvDash, setSrvDash] = useState("");
  const [srvZhipu, setSrvZhipu] = useState("");
  const [srvMsg, setSrvMsg] = useState("");
  const [srvErr, setSrvErr] = useState("");

  const refreshUsage = () => {
    api
      .usage()
      .then(setUsage)
      .catch(() => setUsage(null));
  };

  const loadSrv = () => {
    api
      .adminKeys()
      .then((r) => {
        if (r.ok && r.status) {
          setSrv(r.status);
          setNeedPw(false);
        } else {
          setNeedPw(true);
        }
      })
      .catch(() => setNeedPw(true));
  };

  useEffect(() => {
    refreshUsage();
    loadSrv();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function saveOwn() {
    settings.setKey(key);
    settings.setModel(model);
    setSaved(true);
    window.setTimeout(() => setSaved(false), 2000);
    onSaved?.();
    window.setTimeout(refreshUsage, 300);
  }

  function clearOwn() {
    setKey("");
    settings.setKey("");
    onSaved?.();
    window.setTimeout(refreshUsage, 300);
  }

  async function saveSrv(clearDash = false, clearZhipu = false) {
    setSrvErr("");
    setSrvMsg("");
    const body: Record<string, string> = {};
    if (pw) body.password = pw;
    if (clearDash) body.dashscope_api_key = "";
    else if (srvDash.trim()) body.dashscope_api_key = srvDash.trim();
    if (clearZhipu) body.zhipu_api_key = "";
    else if (srvZhipu.trim()) body.zhipu_api_key = srvZhipu.trim();
    const onlyPw = Object.keys(body).length === (pw ? 1 : 0);
    if (onlyPw && !clearDash && !clearZhipu) {
      setSrvErr("请先粘贴要保存的 Key");
      return;
    }
    const r = await api.adminSaveKeys(body);
    if (!r.ok) {
      setSrvErr(r.needPassword ? "权限不足：请填写管理员密码（.env 的 ADMIN_PASSWORD）" : r.error || "保存失败");
      if (r.needPassword) setNeedPw(true);
      return;
    }
    if (r.status) setSrv(r.status);
    setSrvDash("");
    setSrvZhipu("");
    setSrvMsg("已保存：写入服务器 .env 并立即生效，无需重启");
    onSaved?.();
    refreshUsage();
  }

  const mode = usage?.mode;

  return (
    <div className="page">
      <div className="card form">
        <h2>⚙️ 设置</h2>
        <p className="sub">
          填了自己的 Key 就用自己的（不限次数）；不填则使用站点共享 Key（每个 IP 每天限量）
        </p>

        <div className="usage-card">
          {mode === "own_key" && <p>✅ 当前使用<b>你自己的 Key</b>，不受共享额度限制</p>}
          {mode === "shared" && (
            <p>
              🌐 当前使用<b>站点共享 Key</b>：
              {usage?.remaining === -1
                ? "不限量"
                : ` 今日剩余 ${usage?.remaining ?? "?"} 次（已用 ${usage?.used_today ?? 0}/${usage?.limit ?? "?"}）`}
            </p>
          )}
          {mode === "mock" && (
            <p>
              🧪 当前为<b>演示模式</b>：服务器未配置 Key，你也没填自己的 Key，返回的是示例数据
            </p>
          )}
          {!mode && <p className="muted">状态获取中…</p>}
        </div>

        <label>
          你的智谱 API Key（选填，只保存在你的浏览器里）
          <span className="key-row">
            <input
              type={show ? "text" : "password"}
              value={key}
              onChange={(e) => setKey(e.target.value)}
              placeholder="粘贴你在 bigmodel.cn 创建的 Key…"
              autoComplete="off"
            />
            <button type="button" className="btn ghost" onClick={() => setShow(!show)}>
              {show ? "隐藏" : "显示"}
            </button>
          </span>
        </label>

        <label>
          模型（一般不用改）
          <input value={model} onChange={(e) => setModel(e.target.value)} placeholder="glm-4.7-flash" />
        </label>

        <div className="btn-row">
          <button type="button" className="btn primary narrow" onClick={saveOwn}>
            {saved ? "✓ 已保存" : "保存"}
          </button>
          {key && (
            <button type="button" className="btn ghost" onClick={clearOwn}>
              清除我的 Key
            </button>
          )}
        </div>
      </div>

      <div className="card form srv-keys">
        <h3>🔧 服务器密钥（站长配置，写入 .env 并立即生效）</h3>
        <p className="muted sm">
          语音转写（百炼 Key）与共享 LLM（智谱 Key）在这里配置，<b>无需手动编辑 .env、无需重启</b>。
          仅本机可直接修改；公网部署后远程修改需提供 .env 中设置的 ADMIN_PASSWORD。
        </p>

        {needPw && (
          <label>
            管理员密码
            <input
              type="password"
              value={pw}
              onChange={(e) => setPw(e.target.value)}
              placeholder=".env 中设置的 ADMIN_PASSWORD"
              autoComplete="off"
            />
          </label>
        )}

        {srv && (
          <div className="srv-status">
            <p>
              智谱 LLM Key：{srv.zhipu.set ? `已配置 ${srv.zhipu.preview}` : "❌ 未配置"}　｜　百炼 ASR
              Key：{srv.dashscope.set ? `已配置 ${srv.dashscope.preview}` : "❌ 未配置"}
            </p>
            <p className="muted sm">
              LLM 模型 {srv.zhipu_model}　｜　ASR 模型 {srv.asr_model}　｜　共享额度 每 IP 每天{" "}
              {srv.free_daily_limit} 次
            </p>
          </div>
        )}

        <label>
          百炼 DASHSCOPE_API_KEY（留空 = 不改动）
          <input
            type="password"
            value={srvDash}
            onChange={(e) => setSrvDash(e.target.value)}
            placeholder="sk-… 粘贴百炼 Key（需已在模型广场开通 qwen3-asr-flash）"
            autoComplete="off"
          />
        </label>
        <label>
          智谱 ZHIPU_API_KEY（留空 = 不改动）
          <input
            type="password"
            value={srvZhipu}
            onChange={(e) => setSrvZhipu(e.target.value)}
            placeholder="sk-… 粘贴智谱 Key"
            autoComplete="off"
          />
        </label>

        {srvErr && <div className="banner err">{srvErr}</div>}
        {srvMsg && <div className="parse-status ok">✅ {srvMsg}</div>}

        <div className="btn-row">
          <button type="button" className="btn primary narrow" onClick={() => saveSrv()}>
            保存服务器密钥
          </button>
          <button type="button" className="btn ghost" onClick={() => saveSrv(true, false)}>
            清空百炼 Key
          </button>
          <button type="button" className="btn ghost" onClick={() => saveSrv(false, true)}>
            清空智谱 Key
          </button>
        </div>
      </div>

      <div className="card">
        <h3>📖 如何免费注册 Key（约 3 分钟）</h3>
        <ol>
          <li>
            智谱（LLM 大脑）：打开 <a href="https://bigmodel.cn" target="_blank" rel="noreferrer">bigmodel.cn</a>{" "}
            注册 → <a href="https://bigmodel.cn/usercenter/proj-mgmt/apikeys" target="_blank" rel="noreferrer">API Keys</a>{" "}
            创建（glm-4.7-flash 永久免费）
          </li>
          <li>
            百炼（语音转写）：打开{" "}
            <a href="https://bailian.console.aliyun.com/" target="_blank" rel="noreferrer">bailian.console.aliyun.com</a>{" "}
            注册并实名 → 创建 API-KEY → 在「模型广场」开通 <code>qwen3-asr-flash</code>（免费）
          </li>
          <li>把 Key 粘贴到上方对应输入框保存即可，立即生效</li>
        </ol>
        <p className="muted sm">
          🔒 安全说明：你自己的 Key 只保存在本机浏览器 localStorage；服务器 Key 保存在服务器 .env
          文件，本页传输与保存均不写入数据库或日志。公网部署请使用 HTTPS。
        </p>
      </div>
    </div>
  );
}
