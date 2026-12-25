# 实验12 Playwright 实践（四）—— 分页翻页、无限滚动、登录 Cookie 复用与综合采集

大数据采集与处理 · 实验12（参考书实践12）—— 分页翻页的两种写法、滚动加载去重、登录态保存与复用，以及登录态 + Stealth + 分页 + CSV 的综合项目。

## 实验内容与结果

| 任务 | 内容 | 关键 API | 运行结果 |
|---|---|---|---|
| 任务1 | 分页翻页（quotes.toscrape.com） | 方式一：`li.next a` 点击翻页；方式二：按 `/page/N/` 地址规律翻页 | 两种方式均采 10 页 100 条，差集 0 条，落成 `data/quotes.csv` |
| 任务2 | 无限滚动（/scroll） | `window.scrollTo(0, scrollHeight)`、集合去重、连续两轮高度不变终止 | 滚动 11 轮，去重后 100 条，落成 `data/quotes_scroll.csv` |
| 任务3 | 登录与 Cookie 保存（http://47.94.134.73） | `expect_navigation()`、`storage_state(path=...)`、复用 `storage_state` 新建上下文 | 登录后保存 1 条 session Cookie（387 字节）；复用后免登录进入首页（欢迎用户：abc01，10 行表）；无 Cookie 被重定向 `/login` |
| 任务4 | 综合项目：登录态分页采集豆瓣新书速递 | Stealth + `storage_state` + 分页器读数 + 父子进程分块 + 拦截图片 + 逐页落盘 | 55 页共 547 条（第 55 页 7 条），耗时约 516.6 秒，落成 `data/new_books.csv`（11 个字段）；源数据缺失统计：评分为空 282、评价人数为空 282、出版年月为空 227 |

## 运行方式

```bash
# 1. 安装依赖与 Chromium 内核（国内可指定镜像源）
python -m pip install -r requirements.txt
set PLAYWRIGHT_BROWSERS_PATH=D:/ms-playwright
set PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright/
python -m playwright install chromium

# 2. 依次运行 4 个任务脚本（项目根目录）
python task1_pagination.py
python task2_infinite_scroll.py
python task3_login_cookie.py
python task4_comprehensive.py          # 约 9 分钟；会分块启动子进程，每块新开浏览器

# 任务4 补截首屏图（需先有 data/login_state.json）
python task4_comprehensive.py --shot
```

说明：任务3/4 依赖教学站 `http://47.94.134.73`，账号 `abc01` / `123456`。任务4 采取父子进程分块（每块 8 页、每块新开浏览器、拦截图片请求、逐页 flush CSV），避免长时间单页浏览崩溃与内存堆积；第一块会写入 CSV 表头。`data/login_state.json` 为登录凭据，**不纳入版本库与提交包**（已在 `.gitignore` 中忽略）。

## 文件说明

- `task1_pagination.py`：点击 Next 翻页 + 按 URL 规律翻页，双路核对并写入 `quotes.csv`
- `task2_infinite_scroll.py`：滚动加载、高度不变判定终止、集合去重，写入 `quotes_scroll.csv`
- `task3_login_cookie.py`：登录、保存 storage_state、复用免登录、无 Cookie 重定向三阶段验证
- `task4_comprehensive.py`：登录态 + Stealth + 分页采集（含 `--worker start end` 分块与 `--shot` 截图）
- `pw_util.py`：公共辅助（内核目录、代理、带重试的 goto）
- `gen_screenshots.py`：把真实代码与运行输出渲染为报告截图
- `data/`：各任务输出、`quotes.csv`、`quotes_scroll.csv`、`new_books.csv`（`login_state.json` 本地保留不入库）
- `screenshots/`：4 张报告截图与新书列表首屏图 `new_books_page.png`
- `大数据采集与处理实验报告-12-已完成.docx`：填写完成的实验报告
- `作业提交说明.txt`：提交说明

## 环境

Python 3.13.14 + playwright 1.66.1 + playwright-stealth 2.0.3 + Chromium 161.0.8219.4，Windows 11。
