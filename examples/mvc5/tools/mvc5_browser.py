"""Guestbook.Mvc5 的瀏覽器測試（Phase 4 Task 1）：以 Playwright 驅動真實 Chromium，對 IIS Express 上的網站操作。

由 mvc5_verify.run() 在 HTTP 整合測試之後呼叫（同一個 IIS Express 與 ArchitectGuestbook_HttpTest 資料庫）。
沒有安裝 Playwright 時只記錄 NOT_RUN，不算通過也不算失敗。

BT-01  首頁載入：guestbook.js 已載入，頁面有回覆表單與「重新載入回覆」按鈕
BT-02  guestbook.js 送出回覆（fetch + X-Requested-With）：不換頁、把 _ReplyItem 片段加到清單、移除「尚無回覆。」、表單清空、資料庫 +1
BT-03  回覆驗證失敗：400，guestbook.js 以含錯誤訊息的表單片段取代原表單，資料庫不變
BT-04  PartialView AJAX 載入：「重新載入回覆」以 fetch GET /Guestbooks/Replies/{id}，用回傳的片段取代容器內容
BT-05  fetch 遇到 302：預設 redirect: "follow" 時自動跟隨、拿到整頁 HTML；redirect: "manual" 時得到 opaqueredirect
BT-06  PRG：一般表單 POST Create → 302 → GET /；重新整理只送出 GET，資料庫不變
BT-07  對照：POST 後直接回傳 200（驗證失敗的 Create）時，重新整理送出的是哪一種請求
BT-08  整個過程沒有 JavaScript 例外（pageerror）、沒有 alert 對話框
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")   # 瀏覽器裝在 .venv 內（requirements-dev.txt）


def browser_cases(log, port: int, scalar, evidence: Path) -> list[tuple[str, bool]]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        log.lines.append("\n# 瀏覽器測試：NOT_RUN — 未安裝 playwright（見 requirements-dev.txt）")
        return []

    base = f"http://localhost:{port}"
    results: list[tuple[str, bool]] = []
    shots = evidence / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)

    def check(case_id: str, title: str, ok: bool, detail: str):
        results.append((case_id, ok))
        log.note(f"{case_id} {title}", ok, detail)

    def count() -> int:
        return int(scalar("SELECT COUNT(*) FROM dbo.Guestbooks"))

    page_errors: list[str] = []
    console_errors: list[str] = []
    dialogs: list[str] = []
    requests: list[tuple[str, str, str]] = []   # (method, path, resource_type)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        log.lines.append(f"\n# 瀏覽器：Chromium {browser.version}（Playwright，headless）")
        page = browser.new_page(viewport={"width": 1280, "height": 900}, locale="zh-TW")
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
        page.on("request", lambda r: requests.append((r.method, r.url.replace(base, ""), r.resource_type)))

        # ---------------------------------------------------------------- BT-01
        page.goto(base + "/")
        has_script = page.evaluate("Array.from(document.scripts).some(s => s.src.endsWith('/Scripts/guestbook.js'))")
        forms = page.locator("form.reply-form").count()
        buttons = page.locator("button.load-replies").count()
        check("BT-01", "首頁載入：guestbook.js 已載入，有回覆表單與重新載入按鈕",
              has_script and forms > 0 and buttons == forms, f"script={has_script}；回覆表單 {forms} 個；按鈕 {buttons} 個")

        entry = page.locator("article.entry").first
        eid = (entry.get_attribute("id") or "entry-0").split("-")[1]
        sel = f"#entry-{eid}"

        # ---------------------------------------------------------------- BT-02
        before = count()
        li_before = page.locator(f"{sel} .reply-list li").count()
        page.evaluate("window.__sameDocument = true")
        form = page.locator(f"{sel} form.reply-form")
        form.locator("input[name=Name]").fill("瀏覽器")
        form.locator("textarea[name=Content]").fill("BT-02 由 guestbook.js 送出的回覆")
        with page.expect_response(lambda r: "/Guestbooks/Reply/" in r.url) as info:
            form.locator("button[type=submit]").click()
        resp = info.value
        header = resp.request.headers.get("x-requested-with")
        page.wait_for_function(f"document.querySelectorAll('{sel} .reply-list li').length > {li_before}", timeout=10000)
        same_doc = page.evaluate("window.__sameDocument === true")
        name_after = page.locator(f"{sel} form.reply-form input[name=Name]").input_value()
        last_li = page.locator(f"{sel} .reply-list li").last.inner_text()
        empty_still = page.locator(f"{sel} .replies .empty").count()
        after = count()
        page.screenshot(path=str(shots / "mvc5-ajax-reply.png"), full_page=False)
        check("BT-02", "guestbook.js 以 fetch 送出回覆：不換頁、插入 _ReplyItem 片段、移除「尚無回覆。」、表單清空、資料庫 +1",
              resp.status == 200 and header == "XMLHttpRequest" and same_doc and "BT-02" in last_li
              and name_after == "" and after == before + 1 and empty_still == 0,
              f"HTTP {resp.status}；X-Requested-With={header}；同一份文件={same_doc}；清單 {li_before}→"
              f"{page.locator(f'{sel} .reply-list li').count()}；表單 Name 清空={name_after == ''}；資料數 {before}→{after}；"
              f"「尚無回覆。」提示仍在頁面上的數量={empty_still}")

        # ---------------------------------------------------------------- BT-03
        before = count()
        with page.expect_response(lambda r: "/Guestbooks/Reply/" in r.url) as info:
            page.locator(f"{sel} form.reply-form button[type=submit]").click()   # 欄位空白
        resp = info.value
        page.wait_for_selector(f"{sel} form.reply-form .field-validation-error", timeout=10000)
        errors = page.locator(f"{sel} form.reply-form .field-validation-error").all_inner_texts()
        check("BT-03", "回覆驗證失敗：400，以含錯誤訊息的表單片段取代原表單，資料庫不變",
              resp.status == 400 and len(errors) >= 1 and count() == before,
              f"HTTP {resp.status}；錯誤訊息 {errors}；資料數 {before}→{count()}")

        # ---------------------------------------------------------------- BT-04
        page.evaluate(f"document.getElementById('replies-{eid}').innerHTML = '<p id=\"bt-probe\">cleared</p>'")
        with page.expect_response(lambda r: "/Guestbooks/Replies/" in r.url) as info:
            page.locator(f"{sel} button.load-replies").click()
        resp = info.value
        header = resp.request.headers.get("x-requested-with")
        page.wait_for_selector(f"#replies-{eid} .reply-list", timeout=10000)
        probe = page.locator("#bt-probe").count()
        has_bt02 = "BT-02" in page.locator(f"#replies-{eid}").inner_text()
        check("BT-04", "PartialView AJAX 載入：fetch GET Replies，回傳片段取代容器內容",
              resp.status == 200 and header == "XMLHttpRequest" and probe == 0 and has_bt02,
              f"HTTP {resp.status}；X-Requested-With={header}；舊內容已被取代={probe == 0}；片段含 BT-02 的回覆={has_bt02}")

        # ---------------------------------------------------------------- BT-05
        before = count()
        outcome = page.evaluate("""async () => {
            const form = document.querySelector('form.reply-form');
            const token = form.querySelector('[name=__RequestVerificationToken]').value;
            const make = (name) => { const fd = new FormData(); fd.append('__RequestVerificationToken', token);
                                      fd.append('Name', name); fd.append('Content', '沒有 X-Requested-With 的 fetch'); return fd; };
            const follow = await fetch(form.action, { method: 'POST', body: make('fetch-follow') });
            const text = await follow.text();
            const manual = await fetch(form.action, { method: 'POST', body: make('fetch-manual'), redirect: 'manual' });
            return { status: follow.status, redirected: follow.redirected, url: follow.url,
                     fullPage: text.indexOf('<html') >= 0, hasLayoutTitle: text.indexOf('Guestbook（MVC 5 教學範例）') >= 0,
                     manualType: manual.type, manualStatus: manual.status };
        }""")
        after = count()
        check("BT-05", "fetch 遇到 302：預設自動跟隨並拿到整頁 HTML；redirect: manual 得到 opaqueredirect",
              outcome["status"] == 200 and outcome["redirected"] and outcome["url"].rstrip("/") == base
              and outcome["fullPage"] and outcome["hasLayoutTitle"] and outcome["manualType"] == "opaqueredirect"
              and outcome["manualStatus"] == 0,
              f"follow：status={outcome['status']}、redirected={outcome['redirected']}、url={outcome['url'].replace(base, '')}、"
              f"整頁 HTML={outcome['fullPage']}（含 Layout 標題={outcome['hasLayoutTitle']}）；manual：type={outcome['manualType']}、"
              f"status={outcome['manualStatus']}；資料數 {before}→{after}（兩次 POST 都已寫入）")

        # ---------------------------------------------------------------- BT-06
        page.goto(base + "/Guestbooks/Create")
        page.locator("input[name=Name]").fill("PRG")
        page.locator("textarea[name=Content]").fill("BT-06 一般表單送出")
        before = count()
        with page.expect_navigation():
            page.locator("main button[type=submit]").click()
        landed = page.url.replace(base, "")
        after_post = count()
        requests.clear()
        page.reload()
        main_reqs = [(m, u) for m, u, t in requests if t == "document"]
        nav_type = page.evaluate("performance.getEntriesByType('navigation')[0].type")
        after_reload = count()
        check("BT-06", "PRG：POST Create → 302 → GET /；重新整理只送 GET，沒有重送 POST",
              landed == "/" and after_post == before + 1 and main_reqs == [("GET", "/")] and after_reload == after_post,
              f"送出後網址 {landed}；資料數 {before}→{after_post}；重新整理的文件請求 {main_reqs}（navigation type={nav_type}）；"
              f"重新整理後資料數 {after_reload}")

        # ---------------------------------------------------------------- BT-07
        page.goto(base + "/Guestbooks/Create")
        with page.expect_navigation():
            page.locator("main button[type=submit]").click()          # 空白 → 驗證失敗，200 直接回傳 View
        status_page = page.url.replace(base, "")
        requests.clear()
        dialogs_before = len(dialogs)
        try:
            page.reload(timeout=10000)
            reload_error = ""
        except Exception as ex:  # noqa: BLE001 — 記錄實際發生的情況
            reload_error = f"{type(ex).__name__}: {str(ex).splitlines()[0]}"
        main_reqs = [(m, u) for m, u, t in requests if t == "document"]
        check("BT-07", "對照：POST 後直接回傳 200 的頁面，重新整理會再送出 POST",
              main_reqs[:1] == [("POST", "/Guestbooks/Create")],
              f"驗證失敗後網址 {status_page}；重新整理的文件請求 {main_reqs}；"
              f"新出現的對話框 {len(dialogs) - dialogs_before} 個；{reload_error or '重新整理完成'}"
              "（headless Chromium 由 Playwright 驅動；一般瀏覽器會先顯示「確認重新提交表單」提示，本測試無法觀察該提示）")

        # ---------------------------------------------------------------- BT-08
        network_errors = [c for c in console_errors if "Failed to load resource" in c]
        other_console = [c for c in console_errors if "Failed to load resource" not in c]
        check("BT-08", "沒有 JavaScript 例外、沒有 alert 對話框、沒有非預期的 console error",
              not page_errors and not dialogs and not other_console,
              f"pageerror={page_errors}；dialog={dialogs}；其他 console error={other_console}；"
              f"網路狀態 console 訊息 {len(network_errors)} 則（BT-03 的 400 等預期回應）")
        browser.close()

    log.lines.append(f"\n# 瀏覽器測試：{sum(ok for _, ok in results)}/{len(results)} 通過")
    return results
