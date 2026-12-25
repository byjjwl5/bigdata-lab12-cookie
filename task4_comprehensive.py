# -*- coding: utf-8 -*-
"""任务四：综合项目实践 —— 带登录态分页采集新书列表，落 CSV
链路：Stealth 2.x 隐身 + storage_state 复用登录态 + 按 ?page=N 翻页 +
      逐行提取表格字段（表头列序对齐）+ 随机延时 + UTF-8-SIG CSV 保存。
站点：http://47.94.134.73 （教学登录平台，账号 abc01 / 123456）
表格 13 列：封面 书名 国籍 作者 出版年月 出版社 价格 装帧 评分 评价人数 豆瓣链接 入库时间 操作

工程实现（父子进程）：
  父进程：读分页器末页页码 → 每 8 页起一个独立子进程采集 → 汇总校验 → 输出统计；
  子进程：隐身启动 + 复用 login_state.json + 翻指定页范围 + 追加写 CSV。
  原因：Chromium 连续翻 40+ 页会因内存累积崩溃，且崩溃后 close() 卡死；
        分块独立进程每次都是新浏览器，内存归零，单块失败可重试/续采。
用法： python task4_comprehensive.py              # 全流程
       python task4_comprehensive.py --worker 9 16  # 子进程，采第 9~16 页
"""
import os
import sys
import csv
import random
import time
import subprocess

SITE = "http://47.94.134.73"
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
STATE = os.path.join(DATA, "login_state.json")
SHOT = os.path.join(BASE, "screenshots")
OUT_CSV = os.path.join(DATA, "new_books.csv")
CHUNK = 8

EXTRACT = """() => Array.from(document.querySelectorAll('table tbody tr')).map(tr => {
  const td = tr.querySelectorAll('td');
  const a = td[10] ? td[10].querySelector('a') : null;
  return {
    book:      td[1]  ? td[1].innerText.trim()  : '',
    country:   td[2]  ? td[2].innerText.trim()  : '',
    author:    td[3]  ? td[3].innerText.trim()  : '',
    pubdate:   td[4]  ? td[4].innerText.trim()  : '',
    publisher: td[5]  ? td[5].innerText.trim()  : '',
    price:     td[6]  ? td[6].innerText.trim()  : '',
    binding:   td[7]  ? td[7].innerText.trim()  : '',
    score:     td[8]  ? td[8].innerText.trim()  : '',
    votes:     td[9]  ? td[9].innerText.trim()  : '',
    douban:    a ? a.href : '',
    stored:    td[11] ? td[11].innerText.trim() : ''
  };
}).filter(x => x.book)"""

HEADER = ["页码", "书名", "国籍", "作者", "出版年月", "出版社", "价格",
          "装帧", "评分", "评价人数", "豆瓣链接", "入库时间"]


# ===================== 子进程：采集 [start, end] =====================
def worker(start, end):
    import pw_util
    from playwright.sync_api import sync_playwright
    from playwright_stealth import Stealth

    stealth = Stealth(navigator_languages_override=("zh-CN", "zh"))
    recs = []
    with stealth.use_sync(sync_playwright()) as p:
        browser = pw_util.launch(p, headless=True)          # 走代理
        ctx = browser.new_context(storage_state=STATE, locale="zh-CN",
                                  viewport={"width": 1366, "height": 768})
        # 采集阶段拦截图片，减少内存与耗时（字段不含封面图，不需要下载）
        ctx.route("**/*", lambda route: route.abort()
                  if route.request.resource_type == "image" else route.continue_())
        page = ctx.new_page()
        for page_no in range(start, end + 1):
            pw_util.goto(page, f"{SITE}/?page={page_no}", wait_until="domcontentloaded",
                         timeout=40000, attempts=2)
            if "/login" in page.url:
                print(f"[worker {start}-{end}] 登录态失效，终止")
                return 2
            page.wait_for_selector("table tbody tr", timeout=20000)
            rows = page.evaluate(EXTRACT)
            for r in rows:
                recs.append([page_no, r["book"], r["country"], r["author"], r["pubdate"],
                             r["publisher"], r["price"], r["binding"], r["score"],
                             r["votes"], r["douban"], r["stored"]])
            print(f"  [{start}-{end}] 第 {page_no:>2} 页 {len(rows)} 条")
            page.wait_for_timeout(int(random.uniform(0.35, 0.8) * 1000))
        browser.close()

    # 追加写入 CSV（父进程已写过表头）
    with open(OUT_CSV, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(recs)
    print(f"[worker {start}-{end}] 写入 {len(recs)} 条")
    return 0


# ===================== 父进程：调度与汇总 =====================
def parent():
    import pw_util
    from playwright.sync_api import sync_playwright
    from playwright_stealth import Stealth

    print("=" * 78)
    print("任务四：综合项目实践 —— 带登录态分页采集新书列表（Stealth + Cookie复用 + 分页 + CSV）")
    print("=" * 78)
    t0 = time.time()

    # 1) 读分页器末页 + 登录态/隐身自检
    stealth = Stealth(navigator_languages_override=("zh-CN", "zh"))
    with stealth.use_sync(sync_playwright()) as p:
        browser = pw_util.launch(p, headless=True)
        ctx = browser.new_context(storage_state=STATE, locale="zh-CN")
        page = ctx.new_page()
        pw_util.goto(page, f"{SITE}/?page=1", wait_until="domcontentloaded")
        if "/login" in page.url:
            raise SystemExit("登录态失效，请先运行 task3_login_cookie.py 重新生成 login_state.json")
        print("首屏 URL：", page.url)
        print("登录态自检：出现“退出登录” =", page.locator("text=退出登录").count() > 0,
              "| 欢迎语：", page.locator("text=欢迎用户").first.inner_text().strip()[:30])
        print("隐身自检：navigator.webdriver =", page.evaluate("navigator.webdriver"),
              "| languages =", page.evaluate("navigator.languages"))
        last_page = page.evaluate("""() => {
            let m = 1;
            document.querySelectorAll('a[href*="page="]').forEach(a => {
                const g = a.getAttribute('href').match(/page=(\\d+)/);
                if (g) m = Math.max(m, parseInt(g[1]));
            });
            return m;
        }""")
        print("分页器读数：共", last_page, "页（每页 10 条）")
        browser.close()

    # 2) 写表头，分块调用子进程
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerow(HEADER)

    failed = []
    start = 1
    while start <= last_page:
        end = min(start + CHUNK - 1, last_page)
        print(f"\n>>> 采集第 {start}-{end} 页")
        ok = False
        for attempt in (1, 2):
            try:
                r = subprocess.run(
                    [sys.executable, os.path.abspath(__file__), "--worker", str(start), str(end)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
                print(r.stdout.strip())
                if r.returncode == 0:
                    ok = True
                    break
                print("  子进程失败 rc=%d：%s" % (r.returncode, (r.stderr or "")[-160:]))
            except subprocess.TimeoutExpired:
                print("  子进程超时，重试一次")
        if not ok:
            failed.append((start, end))
        start = end + 1

    # 3) 汇总校验
    rows = list(csv.reader(open(OUT_CSV, encoding="utf-8-sig")))[1:]
    pages = sorted({int(r[0]) for r in rows})
    print("\n" + "-" * 78)
    print(f"采集完成：有效 {len(pages)} / {last_page} 页，共 {len(rows)} 条记录，耗时 {time.time() - t0:.1f} 秒")
    if failed:
        print("失败分块：", failed)
    print(f"已保存：{OUT_CSV}")
    miss_score = sum(1 for r in rows if not r[8])
    miss_votes = sum(1 for r in rows if not r[9])
    miss_pub = sum(1 for r in rows if not r[4])
    print(f"字段缺失统计（源数据本身缺失，非选择器问题）：评分为空 {miss_score} 条，"
          f"评价人数为空 {miss_votes} 条，出版年月为空 {miss_pub} 条")
    print("前 5 条（书名 | 国籍 | 作者 | 出版年月 | 出版社 | 价格 | 装帧 | 评分）：")
    for r in rows[:5]:
        print("   ", " | ".join(r[1:9]))

    # 4) 截图：登录后新书列表首屏（单独进程，带图片）
    print("\n>>> 保存列表页首屏截图")
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--shot"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    print(r.stdout.strip())


def shot():
    import pw_util
    from playwright.sync_api import sync_playwright
    from playwright_stealth import Stealth

    stealth = Stealth(navigator_languages_override=("zh-CN", "zh"))
    with stealth.use_sync(sync_playwright()) as p:
        browser = pw_util.launch(p, headless=True)
        ctx = browser.new_context(storage_state=STATE, locale="zh-CN",
                                  viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        pw_util.goto(page, f"{SITE}/?page=1", wait_until="domcontentloaded", attempts=2)
        page.wait_for_selector("table tbody tr", timeout=20000)
        page.wait_for_timeout(1200)
        page.screenshot(path=os.path.join(SHOT, "new_books_page.png"))
        browser.close()
    print("已保存 new_books_page.png")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--worker":
        sys.exit(worker(int(sys.argv[2]), int(sys.argv[3])))
    if len(sys.argv) >= 2 and sys.argv[1] == "--shot":
        shot()
        sys.exit(0)
    parent()
