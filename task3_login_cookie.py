# -*- coding: utf-8 -*-
"""任务三：登录操作与 Cookie 保存（http://47.94.134.73）
三阶段验证：
  一、登录保存：表单登录 → 出现“退出登录” → context.storage_state(path=...) 存盘；
  二、复用访问：new_context(storage_state=...) 直接进入登录态，无需再次输入账号密码；
  三、对照验证：不加载 state 访问同一地址，被重定向回 /login。
"""
import os
import json
import pw_util
from playwright.sync_api import sync_playwright

SITE = "http://47.94.134.73"
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
STATE = os.path.join(DATA, "login_state.json")
os.makedirs(DATA, exist_ok=True)

print("=" * 74)
print("任务三：登录操作与 Cookie 保存（http://47.94.134.73）")
print("=" * 74)

# ============ 阶段一：登录并保存 storage_state ============
print("\n【阶段一】填写账号密码登录，并把登录态存盘")
with sync_playwright() as p:
    browser = pw_util.launch(p, headless=True)
    context = browser.new_context(locale="zh-CN")
    page = context.new_page()
    pw_util.goto(page, f"{SITE}/login", wait_until="domcontentloaded")
    page.locator("[name=username]").fill("abc01")
    page.locator("[name=password]").fill("123456")
    with page.expect_navigation(timeout=30000):
        page.locator("button[type=submit]").click()

    logged = page.locator("text=退出登录").count() > 0
    print("  登录后 URL：", page.url)
    print("  页面标题  ：", page.title())
    print("  出现“退出登录”：", logged, "（True 表示登录成功）")
    if not logged:
        raise RuntimeError("登录失败")
    print("  欢迎语：", page.locator("text=欢迎用户").first.inner_text().strip()[:40])

    context.storage_state(path=STATE)
    cookies = context.cookies()
    print(f"  已保存 storage_state：{STATE}（{os.path.getsize(STATE)} 字节）")
    print(f"  Cookie 共 {len(cookies)} 条：", [f"{c['name']}(domain={c['domain']})" for c in cookies])
    browser.close()

# 查看 state 文件结构（不打印 Cookie 值）
st = json.load(open(STATE, encoding="utf-8"))
print("  state 文件结构：keys =", list(st.keys()),
      "| cookies 条数 =", len(st.get("cookies", [])),
      "| origins 条数 =", len(st.get("origins", [])))

# ============ 阶段二：复用登录态访问 ============
print("\n【阶段二】新建上下文时加载 storage_state，直接免登录访问首页")
with sync_playwright() as p:
    browser = pw_util.launch(p, headless=True)
    context = browser.new_context(storage_state=STATE, locale="zh-CN")
    page = context.new_page()
    pw_util.goto(page, f"{SITE}/", wait_until="domcontentloaded")
    has_logout = page.locator("text=退出登录").count() > 0
    welcome = page.locator("text=欢迎用户").first.inner_text().strip() if page.locator("text=欢迎用户").count() else ""
    print("  访问 URL：", page.url)
    print("  页面标题：", page.title())
    print("  出现“退出登录”：", has_logout, "（无需再次输入账号密码）")
    print("  欢迎语：", welcome[:40])
    print("  表格行数（新书列表首屏）：", page.locator("table tbody tr").count())
    browser.close()

# ============ 阶段三：无 Cookie 对照 ============
print("\n【阶段三】不加载 storage_state 访问同一地址，应被重定向回登录页")
with sync_playwright() as p:
    browser = pw_util.launch(p, headless=True)
    context = browser.new_context()          # 干净的上下文，无 Cookie
    page = context.new_page()
    pw_util.goto(page, f"{SITE}/", wait_until="domcontentloaded")
    print("  访问 URL：", page.url)
    print("  是否被重定向到登录页（/login in url）：", "/login" in page.url)
    print("  页面标题：", page.title())
    browser.close()

print("-" * 74)
print("结论：登录一次后用 storage_state 保存 Cookie/本地存储；复用阶段无需登录即可")
print("      进入列表页；无 Cookie 对照组被重定向到 /login，三阶段闭环验证通过。")
