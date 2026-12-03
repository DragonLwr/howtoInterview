# ⚡ 面试复仇者

> 预测每一场面试，赢回每一次复盘。

一个由免费大模型驱动的面试辅助智能体：

- **🎯 面试预测**：输入公司 JD + 你的简历，选择难度（实习 → 5年+，含压力面模式），AI 面试官提前告诉你考察方向、高概率题目、追问链和简历红旗预警。上传简历文件（PDF/Word/TXT）**即时解析预览**，可手动修正后再提交。
- **🧾 面试结算**：面试结束后写下回忆总结，或**直接上传合法录制的面试音频**（mp3/m4a/wav/mp4 等，≤500MB、最长 3 小时，30 分钟录音约 2-4 分钟转写完），AI 定位你的薄弱点，生成 7 天冲刺 + 30 天系统补强计划，并推荐 B 站学习资源。
- **🗂 历史记录**：所有报告保存在本机 SQLite，随时回看，形成你的个人题库与错题本。
- **🌗 深浅色主题**：右上角一键切换，默认跟随系统，选择自动记住。

## 快速开始

### 第 0 步：安装 Python（唯一必装的前置，约 2 分钟）

1. 到 [python.org 下载页](https://www.python.org/downloads/) 下载 Windows 安装包（需要 3.10 以上，推荐 3.11 / 3.12）
2. 安装第一屏**务必勾选 "Add python.exe to PATH"**，然后 Install Now
3. 装完后打开 cmd 输入 `python --version`，能显示版本号即成功

> 不需要装 Git：仓库主页点绿色 **Code → Download ZIP**，解压即用；也不需要 Node.js（前端构建产物已随仓库提供）、不需要 ffmpeg。

### 第 1 步：注册免费 API Key（约 3 分钟）

1. 打开 [智谱 BigModel](https://bigmodel.cn/) 注册并登录
2. 进入 [API Keys 页面](https://bigmodel.cn/usercenter/proj-mgmt/apikeys) 创建一个 Key（**只显示一次，立即复制**）
3. 免费模型 `glm-4.7-flash` 永久免费、200K 上下文，本项目默认就用它

（可选，功能2音频转写用）注册 [阿里云百炼](https://bailian.console.aliyun.com/)，创建 API-KEY，新用户实名后送大量免费 token。

### 第 2 步：填入 Key

打开项目根目录的 `.env` 文件，填入：

```ini
ZHIPU_API_KEY=你复制的Key
```

> 不填也能跑：系统自动进入**演示模式**，返回示例数据，可以先体验完整流程。

### 第 3 步：启动

双击 `start.bat`（首次运行会自动创建虚拟环境并安装依赖，需要几分钟），浏览器自动打开：

- 本机访问：<http://localhost:8000>
- 手机访问：同一 WiFi 下打开 `http://你电脑的IP:8000`（IP 会显示在启动窗口里；若手机打不开，检查 Windows 防火墙是否放行 Python 的专用网络访问）

## 开发模式

```bash
# 后端（热重载）
.venv\Scripts\activate
python -m uvicorn backend.app.main:app --reload --port 8000

# 前端（另开一个终端）
cd frontend
npm install
npm run dev        # http://localhost:5173，/api 自动代理到 8000

# 前端改完后重新构建（start.bat 用的是构建产物）
npm run build
```

> ⚠️ `frontend/dist/` 是随仓库提交的（这样新用户不用装 Node.js）。每次前端改动后记得 `npm run build`，并把新的 dist 一起 commit + push。

### 测试

```bash
# 后端 API 冒烟测试（需先启动后端；会自动清理测试数据）
.venv\Scripts\python scripts\test_api.py
```

## 技术架构

```
frontend/  React 18 + Vite + TypeScript（响应式，手机可用，后期可 Capacitor 打包成 APP）
backend/   Python FastAPI
  ├─ llm.py         智谱 GLM（OpenAI 兼容接口；支持共享 Key / 用户自带 Key，带并发保护）
  ├─ asr.py         语音转写：PyAV 解码切块 + 百炼 qwen3-asr-flash 逐段识别
  ├─ jobs.py        音频长任务内存队列（前端轮询进度）
  ├─ prompts.py     两大功能的核心 Prompt（产品灵魂，优先迭代这里）
  ├─ resume_parser  PDF / Word / TXT 简历解析
  ├─ net.py         客户端 IP 识别（支持反向代理 X-Forwarded-For）
  ├─ routers/       /api/predict  /api/review  /api/review/audio  /api/parse_resume  /api/records  /api/health  /api/usage
  └─ db.py          SQLite（records 报告 + usage 共享额度计数，全部数据留在本机）
```

模型供应商通过环境变量解耦：`ZHIPU_BASE_URL` / `ZHIPU_MODEL` / `ZHIPU_API_KEY` 可指向任何 OpenAI 兼容平台（硅基流动、阿里百炼、DeepSeek 官方等）。

## 多用户与 API Key（混合模式）

公开发布后"烧谁的 Key"按下表解决：

| 用户情况 | 用谁的 Key | 限制 |
|---|---|---|
| 在「⚙️ 设置」页填了自己的智谱 Key | 用户自己的（存其浏览器 localStorage，随 `X-User-Key` 请求头发送，**服务器不落盘、不写日志**） | 不限次数 |
| 没填 | 服务器 `.env` 的共享 Key | 每 IP 每天 `FREE_DAILY_LIMIT` 次（默认 10，0=不限）；共享 Key 全局并发 ≤ 2 |
| 两边都没有 Key | 演示模式（示例数据） | 不限 |

- 共享额度用完返回 429 中文提示，引导用户去免费注册自己的 Key
- 用量按"天 + IP"记录在 SQLite `usage` 表；请求失败也计数（因为已消耗上游额度）
- ⚠️ 公网部署必须走 HTTPS，否则用户 Key 在请求头里可能被窃听
- 部署在 Nginx/Cloudflare 等反向代理后时，客户端 IP 自动取 `X-Forwarded-For`

## 语音结算工作原理与条件

```
上传音频 → PyAV 解码为 16kHz 单声道 → 按 4 分钟切块（WAV，每块<10MB）
        → 逐块调用百炼 qwen3-asr-flash（SDK 对本地文件自动上传，无需 OSS/公网URL）
        → 拼接转写稿 → 智谱 GLM 复盘（混合 Key 策略）→ 报告 + 转写全文
```

- **条件**：配置百炼 `DASHSCOPE_API_KEY`——**推荐直接在网页「⚙️ 设置 → 服务器密钥」粘贴保存（写入 .env 并立即生效，无需重启；本机免密，公网部署远程修改需 .env 设置 ADMIN_PASSWORD）**，或手动编辑 `.env`（.env 优先于系统环境变量）；并在百炼控制台「模型广场」**开通 qwen3-asr-flash**（免费模型也要一键开通，开通即激活免费额度；`sk-ws-` 业务空间 Key 需该空间也开通）；无需安装 ffmpeg（PyAV 自带解码库）
- 未配置时，「🎙 上传录音」页会直接展示**四步开通条件清单**，不再只给一句晦涩报错
- **限制**：单文件 ≤500MB、音频 ≤3 小时；30 分钟录音约需 2-4 分钟处理，页面有实时进度条
- **费用**：qwen3-asr-flash 约 0.00033 元/秒（30 分钟 ≈ 0.6 元），有新用户免费额度时优先扣免费额度；由站长的百炼 Key 承担
- **隐私**：音频与切片在任务结束后**立即删除**，数据库只保留转写文本与报告
- ⚖️ 只处理你合法持有、已取得对方同意的录音

## 路线图

- [ ] B 站 UP 主推荐升级：后端调 B 站搜索接口，直接返回真实视频卡片而非搜索链接
- [ ] 联网搜索公司面经，让预测更准
- [ ] 多轮追问模拟面试（agent 对话模式）
- [ ] PWA manifest / Capacitor 打包成手机 APP
- [ ] 导出 PDF 报告

## ⚖️ 合规提醒

- 上传面试录音前，**必须确保已获得对方同意**，并符合当地法律法规；本项目仅处理你自己合法持有的材料。
- 所有数据（简历、录音转写、报告）只保存在你本机，不上传任何第三方服务器；调用大模型时仅发送必要文本。
- 免费模型输出质量有波动，报告仅供备考参考。
