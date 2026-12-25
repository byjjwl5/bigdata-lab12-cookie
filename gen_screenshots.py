# -*- coding: utf-8 -*-
"""实验12：把各任务的真实代码、运行输出与 CSV 数据渲染为报告截图。"""
import os
import csv
import html
import pw_util
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
SHOT = os.path.join(BASE, "screenshots")

PAGE_TPL = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:"Microsoft YaHei","Consolas",monospace;background:#eef1f6;padding:18px;width:1040px}}
.card{{background:#fff;border:1px solid #d5dbe5;border-radius:10px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.06)}}
.head{{background:linear-gradient(90deg,#1a5fb4,#3584e4);color:#fff;padding:11px 16px;font-size:16px;font-weight:bold}}
.head small{{font-weight:normal;font-size:12.5px;opacity:.92;margin-left:10px}}
.sub{{background:#eaf2fc;color:#264a7a;padding:6px 16px;font-size:12.5px;border-top:1px solid #d5dbe5;border-bottom:1px solid #d5dbe5}}
.code{{background:#fbfbfd;padding:12px 16px;font-family:Consolas,"Microsoft YaHei",monospace;font-size:{fs}px;line-height:1.5;white-space:pre-wrap;color:#1f2328}}
.term{{background:#1e1e1e;color:#d6e2d6;padding:14px 16px;font-family:Consolas,"Microsoft YaHei",monospace;font-size:12.4px;line-height:1.6;white-space:pre-wrap}}
.imgbox{{padding:12px 16px;background:#f7f8fa}}
.imgbox img{{border:1px solid #cfd6e0;border-radius:6px;display:block}}
table.mini{{border-collapse:collapse;width:100%;font-size:11.6px;margin:4px 0 2px}}
table.mini th,table.mini td{{border:1px solid #d5dbe5;padding:4px 6px;text-align:left}}
table.mini th{{background:#eaf2fc;color:#1a4b8c}}
.wrap{{padding:10px 16px}}
</style></head><body>
<div class="card"><div class="head">{title}<small>{subtitle}</small></div>{body}</div>
</body></html>"""


def read(p):
    return open(p, encoding="utf-8").read().rstrip()


def card(title, subtitle, parts, fs=12.3):
    return PAGE_TPL.format(title=title, subtitle=subtitle, body="".join(parts), fs=fs)


def code_block(label, code):
    return f'<div class="sub">{label}</div><div class="code">{html.escape(code)}</div>'


def term_block(label, text):
    return f'<div class="sub">{label}</div><div class="term">{html.escape(text)}</div>'


def csv_table(path, label, max_rows=6):
    rows = list(csv.reader(open(path, encoding="utf-8-sig")))
    hdr, data = rows[0], rows[1:max_rows]
    t = f'<div class="sub">{label}</div><div class="wrap"><table class="mini"><tr>' + \
        "".join(f"<th>{html.escape(c)}</th>" for c in hdr) + "</tr>"
    for r in data:
        t += "<tr>" + "".join(f"<td>{html.escape(x)}</td>" for x in r) + "</tr>"
    return t + "</table></div>"


# ---------- 任务1 ----------
t1 = read("task1_pagination.py"); o1 = read("data/task1_output.txt")
html1 = card("任务一：分页翻页爬取", "quotes.toscrape.com · 点击 Next 翻页 vs 地址规律 /page/N/ 翻页",
             [code_block("task1_pagination.py", t1), term_block("运行结果（控制台输出）", o1),
              csv_table("data/quotes.csv", "data/quotes.csv 文件内容（前 6 条，共 100 条，UTF-8-SIG）")])
open(os.path.join(SHOT, "l12_s1.html"), "w", encoding="utf-8").write(html1)

# ---------- 任务2 ----------
t2 = read("task2_infinite_scroll.py"); o2 = read("data/task2_output.txt")
html2 = card("任务二：无限滚动加载爬取", "quotes.toscrape.com/scroll · 滚到底触发懒加载 + 集合去重 + 高度两轮不变终止",
             [code_block("task2_infinite_scroll.py", t2), term_block("运行结果（控制台输出）", o2),
              csv_table("data/quotes_scroll.csv", "data/quotes_scroll.csv 文件内容（前 6 条，共 100 条，UTF-8-SIG）")])
open(os.path.join(SHOT, "l12_s2.html"), "w", encoding="utf-8").write(html2)

# ---------- 任务3 ----------
t3 = read("task3_login_cookie.py"); o3 = read("data/task3_output.txt")
html3 = card("任务三：登录操作与 Cookie 保存", "http://47.94.134.73 · 登录存盘 → 复用免登录 → 无 Cookie 对照",
             [code_block("task3_login_cookie.py", t3), term_block("运行结果（控制台输出）", o3)])
open(os.path.join(SHOT, "l12_s3.html"), "w", encoding="utf-8").write(html3)

# ---------- 任务4 ----------
t4 = read("task4_comprehensive.py"); o4 = read("data/task4_output.txt")
img = ('<div class="sub">登录后新书列表页（第 1 页首屏，Stealth + storage_state 复用登录态）</div>'
       '<div class="imgbox"><img src="new_books_page.png" style="width:660px"></div>')
html4 = card("任务四：综合项目实践（登录态 + 隐身 + 分页 + CSV）",
             "Stealth 2.x + storage_state + 分页器末页判定 + 字段对齐 + 随机延时 + UTF-8-SIG CSV",
             [code_block("task4_comprehensive.py（父进程调度 + 子进程分块采集）", t4, ),
              o4 and term_block("运行结果（父进程与子进程输出）", o4),
              img,
              csv_table("data/new_books.csv", "data/new_books.csv 文件内容（前 6 条，共 547 条，11 个字段，UTF-8-SIG）")],
             fs=11.6)
open(os.path.join(SHOT, "l12_s4.html"), "w", encoding="utf-8").write(html4)

targets = [("l12_s1.html", "task1.png"), ("l12_s2.html", "task2.png"),
           ("l12_s3.html", "task3.png"), ("l12_s4.html", "task4.png")]
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for hname, pname in targets:
        pg = b.new_page(viewport={"width": 1080, "height": 900})
        pg.goto("file:///" + os.path.join(SHOT, hname).replace("\\", "/"))
        pg.wait_for_timeout(400)
        out = os.path.join(SHOT, pname)
        pg.screenshot(path=out, full_page=True)
        print("生成", pname, os.path.getsize(out), "字节")
        pg.close()
    b.close()
