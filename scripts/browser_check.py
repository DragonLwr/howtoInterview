# -*- coding: utf-8 -*-
"""浏览器端到端验证：首页/主题切换/简历解析预览/预测/结算/历史/设置页/控制台报错。

用系统 Python 运行（已装 playwright）：python scripts/browser_check.py
截图输出到 %TEMP%/mianshi_shots/
"""
import os
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright

BASE = os.getenv("MIANSHI_BASE", "http://127.0.0.1:8000")
SHOT_DIR = os.path.join(tempfile.gettempdir(), "mianshi_shots")
os.makedirs(SHOT_DIR, exist_ok=True)

console_errors = []
page_errors = []


def shot(page, name):
    path = os.path.join(SHOT_DIR, name)
    page.screenshot(path=path, full_page=True)
    print("screenshot:", path)


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page_errors.append(str(e)))

    # 1) 首页
    page.goto(BASE)
    page.wait_for_load_state("networkidle")
    assert "面试复仇者" in page.title(), f"title={page.title()}"
    theme0 = page.evaluate("document.documentElement.dataset.theme")
    assert theme0 in ("dark", "light"), f"theme={theme0}"
    shot(page, f"01_home_{theme0}.png")
    print(f"PASS 首页渲染（初始主题: {theme0}）")

    # 2) 主题切换 + 记忆
    page.locator(".theme-btn").click()
    page.wait_for_timeout(400)
    theme1 = page.evaluate("document.documentElement.dataset.theme")
    assert theme1 != theme0, "主题未切换"
    saved = page.evaluate("localStorage.getItem('fav_theme')")
    assert saved == theme1, f"localStorage 未记住: {saved}"
    shot(page, f"02_home_{theme1}.png")
    page.locator(".theme-btn").click()
    page.wait_for_timeout(300)
    print(f"PASS 主题切换 {theme0} -> {theme1} -> 切回，且已记住")

    # 3) 简历文件解析预览
    tmp_resume = os.path.join(SHOT_DIR, "测试简历.txt")
    with open(tmp_resume, "w", encoding="utf-8") as f:
        f.write("李明，2022届某大学计算机系，熟悉Python/FastAPI/MySQL/Redis，做过校园二手交易平台（日活2000）")
    page.locator('input[type="file"]').set_input_files(tmp_resume)
    page.wait_for_selector(".parse-status.ok", timeout=15000)
    filled = page.locator('textarea[placeholder*="粘贴简历全文"]').input_value()
    assert "李明" in filled, f"简历未自动填入: {filled[:50]}"
    shot(page, "03_resume_parsed.png")
    print(f"PASS 简历上传解析预览（自动填入 {len(filled)} 字）")

    # 4) 提交面试预测（演示模式秒回）
    page.locator('textarea[placeholder*="招聘网站"]').fill(
        "招聘Python后端工程师：负责服务端核心模块开发，要求熟悉 FastAPI、MySQL、Redis，有分布式经验优先"
    )
    page.locator('.seg-btn:has-text("校招")').click()
    page.locator(".switch input").check()
    page.locator('button:has-text("开始预测")').click()
    page.wait_for_selector(".result .q-card", timeout=30000)
    q_count = page.locator(".q-card").count()
    assert q_count >= 3, f"题目卡片太少: {q_count}"
    page.locator(".q-card .q-head").first.click()
    page.wait_for_timeout(300)
    shot(page, "04_predict_result.png")
    print(f"PASS 面试预测提交 + 结果渲染（{q_count} 道题）")

    # 5) 面试结算（文字模式）
    page.locator('.tab:has-text("面试结算")').click()
    page.wait_for_timeout(300)
    page.locator('textarea[placeholder*="趁着记忆新鲜"]').fill(
        "Python后端一面：问了GIL和asyncio区别，我答得含糊；问了Redis缓存一致性，没答上来；项目QPS数据忘了"
    )
    page.locator('button:has-text("开始结算")').click()
    page.wait_for_selector(".qa-card", timeout=30000)
    assert page.locator(".bili-chip").count() >= 1, "缺少B站资源链接"
    shot(page, "05_review_result.png")
    print("PASS 面试结算提交 + 复盘报告渲染")

    # 5.5) 语音模式面板（不实际上传，验证 UI 就绪）
    page.locator('.seg-btn:has-text("上传录音")').click()
    page.wait_for_timeout(300)
    assert page.locator('input[type="file"][accept*="audio"]').count() == 1, "缺少音频上传控件"
    assert page.locator(".compliance-note").count() == 1, "缺少合规提示"
    # 演示服务器 asr_ready=false，应展示开通条件清单且提交按钮禁用
    if page.locator(".asr-req").count() == 1:
        assert "开通条件" in page.locator(".asr-req").inner_text(), "清单文案异常"
        print("PASS ASR 未就绪时展示开通条件清单")
    shot(page, "05b_audio_mode.png")
    page.locator('.seg-btn:has-text("文字总结")').click()
    page.wait_for_timeout(200)
    print("PASS 语音结算面板就绪")

    # 6) 历史记录
    page.locator('.tab:has-text("历史记录")').click()
    page.wait_for_timeout(400)
    rec_count = page.locator(".rec-item").count()
    assert rec_count >= 2, f"历史记录少于2条: {rec_count}"
    page.locator(".rec-head").first.click()
    page.wait_for_selector(".rec-body .result, .rec-body .muted", timeout=10000)
    page.wait_for_timeout(400)
    shot(page, "06_history.png")
    print(f"PASS 历史记录（{rec_count} 条，可展开）")

    # 7) 设置页：BYOK 保存 -> 状态切换 -> 清除
    page.locator('.tab:has-text("设置")').click()
    page.wait_for_timeout(400)
    assert page.locator(".usage-card").count() == 1, "设置页缺少状态卡片"
    page.locator(".key-row input").fill("sk-test-123")
    page.get_by_role("button", name="保存", exact=True).click()
    page.wait_for_timeout(800)
    mode_txt = page.locator(".usage-card").inner_text()
    assert "你自己的 Key" in mode_txt, f"保存 Key 后状态未更新: {mode_txt}"
    shot(page, "07_settings.png")
    page.locator('button:has-text("清除我的 Key")').click()
    page.wait_for_timeout(600)
    mode_txt2 = page.locator(".usage-card").inner_text()
    assert "你自己的 Key" not in mode_txt2, f"清除后状态未还原: {mode_txt2}"
    print("PASS 设置页（BYOK 保存 / 状态显示 / 清除）")

    # 7.5) 服务器密钥页面管理（本机免密）：设置 -> 打码预览 -> 清空
    srv_card = page.locator(".srv-keys")
    assert srv_card.count() == 1, "缺少服务器密钥卡片"
    page.locator('.srv-keys input[placeholder*="百炼"]').fill("sk-browser-test")
    page.locator('.srv-keys button:has-text("保存服务器密钥")').click()
    page.wait_for_timeout(800)
    assert "sk-br" in srv_card.inner_text(), "保存服务器 Key 后状态未更新（打码预览缺失）"
    page.locator('.srv-keys button:has-text("清空百炼 Key")').click()
    page.wait_for_timeout(800)
    assert "sk-br" not in srv_card.inner_text(), "清空后预览仍存在"
    print("PASS 服务器密钥页面修改（写 .env + 立即生效 + 清空）")

    # 8) 浅色主题下的完整结果页
    page.locator('.tab:has-text("面试预测")').click()
    page.wait_for_timeout(300)
    if page.evaluate("document.documentElement.dataset.theme") == "dark":
        page.locator(".theme-btn").click()
        page.wait_for_timeout(400)
    page.locator('textarea[placeholder*="招聘网站"]').fill("招聘前端工程师：熟悉 React、TypeScript，有大型项目经验")
    page.locator('textarea[placeholder*="粘贴简历全文"]').fill(
        "王芳，2年前端经验，React/Vue/TypeScript，主导过公司官网重构，性能优化使首屏时间下降40%"
    )
    page.locator('button:has-text("开始预测")').click()
    page.wait_for_selector(".result .q-card", timeout=30000)
    shot(page, "08_light_result.png")
    print("PASS 浅色主题结果页")

    # 9) 手机视口
    page2 = browser.new_page(viewport={"width": 390, "height": 844})
    page2.goto(BASE)
    page2.wait_for_load_state("networkidle")
    page2.screenshot(path=os.path.join(SHOT_DIR, "09_mobile.png"), full_page=True)
    print("screenshot:", os.path.join(SHOT_DIR, "09_mobile.png"))
    print("PASS 手机视口渲染")

    browser.close()

print("-" * 40)
if console_errors:
    print("控制台报错:")
    for e in console_errors:
        print("  ", e)
if page_errors:
    print("页面异常:")
    for e in page_errors:
        print("  ", e)
if not console_errors and not page_errors:
    print("无控制台报错、无页面异常")
    print("BROWSER_ALL_OK")
else:
    print("BROWSER_HAS_ERRORS")
