# -*- coding: utf-8 -*-
"""任务二：无限滚动加载爬取（https://quotes.toscrape.com/scroll）
每轮读取当前已渲染的 .quote，用 (文本, 作者) 集合去重；
把页面滚到底触发懒加载，比较 scrollHeight 是否还在增长，
连续两轮高度不变判定到底（避免加载未完成时误判）。
"""
import os
import csv
import random
import pw_util
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
os.makedirs(DATA, exist_ok=True)

with sync_playwright() as p:
    browser = pw_util.launch(p, headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})

    print("=" * 74)
    print("任务二：无限滚动加载爬取 —— https://quotes.toscrape.com/scroll")
    print("=" * 74)

    pw_util.goto(page, "https://quotes.toscrape.com/scroll", wait_until="domcontentloaded")
    page.wait_for_selector(".quote")

    data, seen = [], set()
    last_height, stable, round_no = 0, 0, 0

    while True:
        round_no += 1
        texts = page.locator(".quote .text").all_inner_texts()
        authors = page.locator(".quote .author").all_inner_texts()
        new_cnt = 0
        for t, a in zip(texts, authors):
            key = (t.strip().strip("“”"), a.strip())
            if key not in seen:
                seen.add(key)
                data.append([key[0], key[1]])
                new_cnt += 1
        cur_height = page.evaluate("document.body.scrollHeight")
        print(f"  第 {round_no:>2} 轮：DOM 中 .quote {len(texts):>3} 条，本轮新增 {new_cnt:>2} 条，"
              f"累计去重 {len(data):>3} 条，页面高度 {cur_height}")

        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(random.uniform(0.9, 1.5) * 1000)
        new_height = page.evaluate("document.body.scrollHeight")

        if new_height == last_height:
            stable += 1
            print(f"          高度未变化（连续 {stable} 轮）")
            if stable >= 2:
                print("  连续两轮页面高度不变 —— 已滚动到底，循环终止")
                break
        else:
            stable = 0
            print(f"          滚动后页面高度 {last_height} -> {new_height}，仍在加载")
        last_height = new_height

    out_csv = os.path.join(DATA, "quotes_scroll.csv")
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["名言", "作者"])
        w.writerows(data)

    print("-" * 74)
    print(f"滚动 {round_no} 轮，去重后共采集 {len(data)} 条（去重前累计命中 {len(seen)} 条唯一键）")
    print("前 3 条：")
    for d in data[:3]:
        print("   ", d[1], "|", d[0][:60])
    print("已保存：", out_csv)
    browser.close()
