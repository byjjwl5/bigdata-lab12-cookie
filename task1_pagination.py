# -*- coding: utf-8 -*-
"""任务一：分页翻页爬取（quotes.toscrape.com）
方式一：点击 Next 按钮翻页，li.next a 不存在即终止；
方式二：按地址规律 /page/N/ 翻页，直到某页没有 .quote 为止。
参考站共 10 页、每页 10 条，合计 100 条名言。
"""
import os
import csv
import pw_util
from playwright.sync_api import sync_playwright

BASE_URL = "https://quotes.toscrape.com"
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
os.makedirs(DATA, exist_ok=True)


def grab_quotes(page):
    """取当前页所有名言（文本 + 作者）"""
    out = []
    cards = page.locator(".quote")
    for i in range(cards.count()):
        c = cards.nth(i)
        out.append((c.locator(".text").inner_text().strip().strip("“”"),
                    c.locator(".author").inner_text().strip()))
    return out


with sync_playwright() as p:
    browser = pw_util.launch(p, headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})

    print("=" * 74)
    print("任务一：分页翻页爬取 —— https://quotes.toscrape.com")
    print("=" * 74)

    # ================= 方式一：点击 Next 按钮 =================
    print("\n【方式一】点击 Next 按钮翻页（终止条件：li.next a 不存在）")
    pw_util.goto(page, BASE_URL + "/", wait_until="domcontentloaded")
    page.wait_for_selector(".quote")
    rows, page_no = [], 1
    while True:
        items = grab_quotes(page)
        print(f"  第 {page_no:>2} 页：{len(items):>2} 条 | 首条作者：{items[0][1] if items else '-'}")
        for t, a in items:
            rows.append([page_no, t, a])
        nxt = page.locator("li.next a")
        if nxt.count() == 0:
            print("  li.next a 数量为 0 —— 已是最后一页，循环终止")
            break
        nxt.first.click()
        page.wait_for_load_state("domcontentloaded")
        page.wait_for_selector(".quote")
        page_no += 1
    print(f"  方式一合计：{page_no} 页，{len(rows)} 条")

    # ================= 方式二：地址规律 =================
    print("\n【方式二】按地址规律 /page/N/ 翻页（终止条件：页面没有 .quote）")
    rows2, n = [], 1
    while True:
        resp = pw_util.goto(page, f"{BASE_URL}/page/{n}/", wait_until="domcontentloaded")
        cnt = page.locator(".quote").count()
        if cnt == 0:
            print(f"  第 {n:>2} 页：0 条（No quotes found）—— 超出总页数，循环终止")
            break
        print(f"  第 {n:>2} 页：{cnt:>2} 条 | URL：{page.url}")
        for t, a in grab_quotes(page):
            rows2.append([n, t, a])
        n += 1
    print(f"  方式二合计：{n - 1} 页，{len(rows2)} 条")

    # 两种方式结果核对
    set1 = {(t, a) for _, t, a in rows}
    set2 = {(t, a) for _, t, a in rows2}
    print("\n" + "-" * 74)
    print(f"两种方式结果核对：方式一 {len(set1)} 条唯一，方式二 {len(set2)} 条唯一，差集 {len(set1 ^ set2)} 条")

    out_csv = os.path.join(DATA, "quotes.csv")
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["页码", "名言", "作者"])
        w.writerows(rows)
    print("已保存：", out_csv)
    browser.close()
