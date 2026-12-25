# -*- coding: utf-8 -*-
"""Playwright 公共辅助：统一设置内核目录、代理与带重试的页面访问。"""
import os
import time

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", r"D:/ms-playwright")

PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or ""


def launch(p, headless=True, **kwargs):
    """启动 Chromium；若环境配置了代理，则让浏览器走同一代理。"""
    opts = dict(headless=headless)
    if PROXY:
        opts["proxy"] = {"server": PROXY}
    opts.update(kwargs)
    return p.chromium.launch(**opts)


def goto(page, url, attempts=4, **kwargs):
    """带重试的 page.goto，规避偶发的网络抖动。"""
    last = None
    for i in range(1, attempts + 1):
        try:
            kwargs.setdefault("timeout", 60000)
            kwargs.setdefault("wait_until", "domcontentloaded")
            resp = page.goto(url, **kwargs)
            return resp
        except Exception as e:
            last = e
            print(f"  第 {i} 次访问失败：{type(e).__name__}，{str(e).splitlines()[0][:80]}，重试...")
            time.sleep(2)
    raise last
