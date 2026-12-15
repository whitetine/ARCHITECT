"""Phase 5.5／5.7 功能的瀏覽器測試（Playwright／Chromium）：Visual Debugger（VD-*）與 Knowledge Graph（KG-*）。

用法：
    python scripts/feature_browser_test.py                 # 全部（build/preview 與 docs）
    python scripts/feature_browser_test.py --only vd       # 只測 Visual Debugger（kg：知識圖譜；ux：使用者情境）
    python scripts/feature_browser_test.py --no-media      # 不輸出截圖與影片

網站以 /architect/ 子路徑提供（同 site_browser_test.py）。結果寫入 reports/evidence/feature-browser-latest.json 與 .md；
截圖與操作影片寫入 reports/evidence/phase5.5/、phase5.7/（只留在本機，見 .gitignore 與決策 R1-D4）。
測試只讀取本機建置的靜態網站，不連線 Azure 或任何外部服務。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import site_browser_test as T  # noqa: E402

EVIDENCE = ROOT / "reports" / "evidence"
STATE_JS = r"""
() => {
  const r = document.getElementById('vd');
  const cur = [...document.querySelectorAll('.vd-code .line.is-current')];
  const fig = cur[0] && cur[0].closest('.vd-code');
  return {
    step: r.getAttribute('data-step'), scenario: r.getAttribute('data-scenario'),
    label: document.getElementById('vd-step-label').textContent,
    text: document.querySelector('[data-step-text]').textContent,
    current: cur.map(l => (l.closest('.vd-code').getAttribute('data-code')) + ':' + l.getAttribute('data-line')),
    visibleCode: fig ? !fig.hidden : false,
    panels: [...document.querySelectorAll('.vd-panel')].map(p => p.getAttribute('data-panel') + '=' + p.querySelector('[data-panel-body]').textContent),
  };
}
"""
DATA_JS = "() => JSON.parse(document.getElementById('vd-data').textContent)"


def seek(pg, n: int):
    """跳到第 n 步（從 1 起算），以使用者看得到的控制項操作：桌面是步驟按鈕列，窄螢幕是範圍滑桿（Phase 5.5R）。"""
    btn = pg.locator(f".vd-stepbtn[data-i='{n - 1}']")
    if btn.count() and btn.is_visible():
        btn.scroll_into_view_if_needed()
        btn.click()
    else:
        pg.locator("[data-act=seek]").fill(str(n))


def experiments(site: Path) -> list[str]:
    return sorted(p.stem for p in (site / "lab").glob("*.html"))


def run_vd(browser, site: Path, media: Path | None, R: T.Runner):
    srv, base, outside = T.serve(site)
    exps = experiments(site)
    try:
        def load_all():
            bad = []
            for e in exps:
                for vp in ((1440, 900), (390, 844)):
                    ctx, pg = T.new_page(browser, base, vp)
                    pg.goto(base + f"lab/{e}.html")
                    data = pg.evaluate(DATA_JS)
                    st = pg.evaluate(STATE_JS)
                    n = len(data["scenarios"][0]["steps"])
                    if st["step"] != "1" or st["label"] != f"第 1 / {n} 步":
                        bad.append(f"{e} 初始步驟 {st['step']} {st['label']}")
                    if sorted(p.split("=")[0] for p in st["panels"]) != sorted(data["panels"]):   # 5.5R：依檢視排版，順序不同
                        bad.append(f"{e} 面板 {st['panels']} ≠ 宣告 {data['panels']}")
                    if pg._errors:
                        bad.append(f"{e} console: {pg._errors[:2]}")
                    ow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    if ow > 1:
                        bad.append(f"{e} {vp[0]}px 水平溢出 {ow}px")
                    ctx.close()
            return not bad, f"{len(exps)} 個實驗 × 2 寬度" if not bad else "；".join(bad[:6])
        R.check("VD-01", "8 個實驗都能載入：第 1 步、只顯示宣告的面板、無 console error、桌面與手機無水平溢出", load_all)

        def forward_back():
            bad, total = [], 0
            ctx, pg = T.new_page(browser, base)
            for e in exps:
                pg.goto(base + f"lab/{e}.html")
                data = pg.evaluate(DATA_JS)
                for si, sc in enumerate(data["scenarios"]):
                    if si:
                        pg.locator(".vd-scenario").nth(si).click()
                    fwd = [pg.evaluate(STATE_JS)]
                    for k in range(1, len(sc["steps"])):
                        pg.click("[data-act=next]")
                        fwd.append(pg.evaluate(STATE_JS))
                    if not pg.locator("[data-act=next]").is_disabled():
                        bad.append(f"{e}/{sc['id']} 最後一步「下一步」未停用")
                    for k in range(len(sc["steps"]) - 1, -1, -1):
                        got = pg.evaluate(STATE_JS)
                        if got != fwd[k]:
                            bad.append(f"{e}/{sc['id']} 第 {k + 1} 步後退時狀態不同")
                        if k:
                            pg.click("[data-act=back]")
                    # 跳步（範圍滑桿）到中間，與逐步前進的狀態相同
                    mid = len(sc["steps"]) // 2
                    seek(pg, mid + 1)
                    if pg.evaluate(STATE_JS) != fwd[mid]:
                        bad.append(f"{e}/{sc['id']} 跳到第 {mid + 1} 步的狀態不同")
                    # 每一步的高亮行＝資料中的行
                    for k, s in enumerate(sc["steps"]):
                        if fwd[k]["current"] != [f"{s['code']}:{s['line']}"] or not fwd[k]["visibleCode"]:
                            bad.append(f"{e}/{sc['id']} 第 {k + 1} 步高亮 {fwd[k]['current']} ≠ {s['code']}:{s['line']}")
                        if fwd[k]["text"] != s["explain"]:
                            bad.append(f"{e}/{sc['id']} 第 {k + 1} 步說明不同")
                    total += len(sc["steps"])
            ctx.close()
            return not bad, f"{total} 步：前進、後退、跳步狀態一致，高亮行與說明正確" if not bad else "；".join(bad[:6])
        R.check("VD-02", "前進與後退：每一步的狀態、程式碼高亮與說明一致；跳步（滑桿）結果相同；最後一步停用「下一步」", forward_back)

        def reset_and_switch():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/request-flow.html")
            for _ in range(5):
                pg.click("[data-act=next]")
            pg.click("[data-act=reset]")
            st = pg.evaluate(STATE_JS)
            ok1 = st["step"] == "1" and pg.locator("[data-act=back]").is_disabled() and pg.locator("[data-act=reset]").is_disabled()
            first_get = st
            pg.click("[data-act=next]")
            pg.locator(".vd-scenario").nth(1).click()
            st2 = pg.evaluate(STATE_JS)
            pressed = [pg.locator(".vd-scenario").nth(i).get_attribute("aria-pressed") for i in range(2)]
            ok2 = st2["scenario"] == "post-edit" and st2["step"] == "1" and pressed == ["false", "true"] and "POST" in "".join(st2["panels"])
            pg.locator(".vd-scenario").nth(0).click()
            ok3 = pg.evaluate(STATE_JS) == first_get
            # 切換實驗：另一頁從第 1 步開始，狀態不互相影響
            pg.goto(base + "lab/model-binding.html")
            ok4 = pg.evaluate(STATE_JS)["step"] == "1" and not pg._errors
            ctx.close()
            return ok1 and ok2 and ok3 and ok4, f"重設 {ok1}、切換情境 {ok2}（{pressed}）、切回 {ok3}、切換實驗 {ok4}"
        R.check("VD-03", "重設回到第 1 步；切換情境（GET／POST、合法／驗證失敗）從第 1 步開始；切換實驗互不影響", reset_and_switch)

        def references():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/object-reference.html")
            data = pg.evaluate(DATA_JS)
            idx = next(i for i, s in enumerate(data["scenarios"][0]["steps"]) if "只複製參考" in s["explain"])
            seek(pg, idx + 1)
            card = pg.locator(".vd-obj").first.inner_text()
            chips = pg.locator('.vd-panel[data-panel="locals"] .vd-ref').all_inner_texts()
            pg.locator('.vd-panel[data-panel="locals"] .vd-ref').first.hover()
            target = pg.locator(".vd-obj.is-target").count()
            # struct：值直接寫在變數中，沒有物件卡
            struct_row = pg.locator('.vd-panel[data-panel="locals"] tr', has_text="v2").inner_text()
            ok = "參考它的：o1、o2" in card and chips == ["→ PointObject #1", "→ PointObject #1"] and target == 1 and "{ X = 99 }" in struct_row
            # 封裝：例外後物件狀態不變
            pg.goto(base + "lab/encapsulation.html")
            d2 = pg.evaluate(DATA_JS)
            i2 = next(i for i, s in enumerate(d2["scenarios"][0]["steps"]) if "catch 接住它" in s["explain"])
            seek(pg, i2 + 1)
            heap = pg.locator('.vd-panel[data-panel="heap"]').inner_text()
            stack = pg.locator('.vd-panel[data-panel="stack"] li').all_inner_texts()
            ok2 = '"第二版內容"' in heap and len(stack) == 1
            ctx.close()
            return ok and ok2, f"物件卡「{card.splitlines()[-1]}」、參考 {chips}、hover 標示 {target}、struct {struct_row!r}；封裝後堆疊 {stack}"
        R.check("VD-04", "物件參考：兩個變數指向同一物件時，物件卡列出兩個參考、hover 標示對應物件；struct 各自保存值；封裝例外後狀態不變", references)

        def http_db_panels():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/request-flow.html")
            pg.locator(".vd-scenario").nth(1).click()
            data = pg.evaluate(DATA_JS)
            steps = data["scenarios"][1]["steps"]
            k = next(i for i, s in enumerate(steps) if any("UPDATE" in q for q in s["sql"]))
            seek(pg, k + 1)
            db = pg.locator('.vd-panel[data-panel="db"]').inner_text()
            seek(pg, len(steps))
            http = pg.locator('.vd-panel[data-panel="http"]').inner_text()
            ok = "Modified" in db and "已修改" in db and "UPDATE [dbo].[Guestbooks]" in db and "HTTP 302" in http and "Location: /" in http
            pg.goto(base + "lab/class-object.html")
            no_http = pg.locator('.vd-panel[data-panel="http"]').count() == 0
            ctx.close()
            return ok and no_http, f"實體狀態與 SQL {ok}；OOP 實驗沒有 HTTP 面板 {no_http}"
        R.check("VD-05", "HTTP 與資料庫面板：UPDATE 前實體 Modified 並標示已修改欄位、回應 302 與 Location；OOP 實驗不顯示 HTTP 面板", http_db_panels)

        def related():
            ctx, pg = T.new_page(browser, base)
            bad = []
            for e in exps:
                pg.goto(base + f"lab/{e}.html")
                hrefs = pg.locator(".vd-related a").evaluate_all("els => els.map(a => a.href)")
                if not hrefs:
                    bad.append(f"{e} 沒有相關教材")
                for h in hrefs:
                    r = pg.request.get(h)
                    if r.status != 200:
                        bad.append(f"{e} → {h} {r.status}")
            pg.goto(base + "lessons/O02.html")
            back = pg.locator(".rel-labs a").all_inner_texts()
            pg.locator(".rel-labs a").first.click()
            pg.wait_for_load_state()
            arrived = pg.url.endswith("lab/class-object.html")
            pg.goto(base + "lab.html")
            cards = pg.locator(".vd-card h3 a").count()
            ctx.close()
            ok = not bad and back == ["類別與物件", "物件參考"] and arrived and cards == len(exps)
            return ok, f"文章 O02 的實驗入口 {back}、點擊抵達 {arrived}、入口頁 {cards} 個實驗" + ("；" + "；".join(bad[:4]) if bad else "")
        R.check("VD-06", "相關教材導覽：實驗頁的文章連結有效；文章頁「互動實驗」連到實驗；入口頁列出全部實驗", related)

        def keyboard():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/request-flow.html")
            pg.locator("[data-act=next]").focus()
            pg.keyboard.press("Enter")
            pg.keyboard.press("Space")
            s1 = pg.evaluate(STATE_JS)["step"]
            pg.keyboard.press("ArrowRight")
            pg.keyboard.press("ArrowRight")
            s2 = pg.evaluate(STATE_JS)["step"]
            pg.keyboard.press("ArrowLeft")
            s3 = pg.evaluate(STATE_JS)["step"]
            pg.keyboard.press("Home")
            s4 = pg.evaluate(STATE_JS)["step"]
            # 程式碼分頁：方向鍵切換（WAI-ARIA Tabs）
            pg.locator(".vd-tabs [role=tab]").first.focus()
            pg.keyboard.press("ArrowRight")
            tab = pg.evaluate("() => document.activeElement.getAttribute('data-code') + ':' + document.activeElement.getAttribute('aria-selected')")
            svc_visible = pg.locator("#vd-code-svc").is_visible()
            # 焦點可見
            pg.locator("[data-act=next]").focus()
            pg.keyboard.press("Tab")
            pg.keyboard.press("Shift+Tab")
            outline = pg.evaluate("() => { const s = getComputedStyle(document.activeElement); return s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2; }")
            # 狀態宣告（aria-live）
            pg.keyboard.press("Enter")
            live = pg.locator("[data-live]").inner_text()
            ctx.close()
            ok = (s1, s2, s3, s4) == ("3", "5", "4", "1") and tab == "svc:true" and svc_visible and outline and live.startswith("第 2 步")
            return ok, f"Enter/Space→{s1}、→→{s2}、←{s3}、Home→{s4}；分頁 {tab}；焦點外框 {outline}；朗讀「{live[:20]}…」"
        R.check("VD-07", "鍵盤：按鈕 Enter／Space、← → 前後一步、Home 重設、程式碼分頁方向鍵切換、焦點可見、步驟以 aria-live 宣告", keyboard)

        def mobile():
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            pg = ctx.new_page()
            pg.goto(base + "lab/crud-prg.html")
            bar = pg.locator(".vd-toolbar").bounding_box()
            fixed_bottom = bar and abs(bar["y"] + bar["height"] - 844) < 2
            sizes = pg.locator(".vd-toolbar button").evaluate_all("bs => bs.filter(b => b.getClientRects().length).map(b => { const r = b.getBoundingClientRect(); return [r.width, r.height]; })")  # 只量看得到的按鈕（桌面的步驟按鈕列在手機隱藏）
            small = [s for s in sizes if s[0] < 44 or s[1] < 44]
            pg.locator("[data-act=next]").tap()
            pg.locator("[data-act=next]").tap()
            step = pg.evaluate(STATE_JS)["step"]
            pg.mouse.wheel(0, 3000)
            pg.wait_for_timeout(200)
            bar2 = pg.locator(".vd-toolbar").bounding_box()
            still = bar2 and abs(bar2["y"] + bar2["height"] - 844) < 2
            # 說明在程式碼之前（窄螢幕的閱讀順序）
            order = pg.evaluate("() => document.querySelector('.vd-explain').getBoundingClientRect().top < document.querySelector('.vd-source').getBoundingClientRect().top")
            ow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            ctx.close()
            ok = fixed_bottom and not small and step == "3" and still and order and ow <= 1
            return ok, f"控制列固定於底部 {fixed_bottom}／捲動後 {still}；按鈕尺寸 {sizes}；觸控後第 {step} 步；說明在程式碼之前 {order}；溢出 {ow}px"
        R.check("VD-08", "手機（390×844、觸控）：控制列固定於畫面底部、按鈕 ≥ 44×44、觸控操作、說明在程式碼之前、無水平溢出", mobile)

        def motion():
            ctx, pg = T.new_page(browser, base, motion="reduce")
            pg.goto(base + "lab/polymorphism.html")
            dur = pg.evaluate("() => getComputedStyle(document.querySelector('.vd-btn')).transitionDuration")
            pg.click("[data-act=play]")
            pressed = pg.locator("[data-act=play]").get_attribute("aria-pressed")
            pg.wait_for_timeout(2600)
            s = int(pg.evaluate(STATE_JS)["step"])
            pg.click("[data-act=play]")
            s_paused = int(pg.evaluate(STATE_JS)["step"])
            pg.wait_for_timeout(2600)
            s_after = int(pg.evaluate(STATE_JS)["step"])
            ctx.close()
            short = all(float(x.rstrip("ms")) <= 0.01 or x.endswith("ms") and float(x[:-2]) <= 0.01 for x in dur.split(", "))
            ok = short and pressed == "true" and s >= 2 and s_after == s_paused
            return ok, f"transition-duration={dur}；播放 aria-pressed={pressed}、2.6 秒後第 {s} 步；暫停後維持第 {s_after} 步"
        R.check("VD-09", "prefers-reduced-motion：轉場關閉；播放／暫停仍可用且暫停後不再前進", motion)

        def fonts_contrast():
            pages = [f"lab/{e}.html" for e in exps] + ["lab.html"]
            rows, bad = [], []
            for vname, vp in (("desktop", (1440, 900)), ("mobile", (390, 844))):
                for scheme in ("light", "dark"):
                    ctx, pg = T.new_page(browser, base, vp, scheme)
                    for p in pages:
                        pg.goto(base + p)
                        if pg.locator("[data-act=seek]").count():
                            n = pg.locator("[data-act=seek]").get_attribute("max")
                            seek(pg, int(n) * 2 // 3)
                        pg.evaluate(T.OPEN_ALL_JS)
                        f = pg.evaluate(T.FONT_JS)
                        c = pg.evaluate(T.CONTRAST_JS)
                        rows.append((vname, scheme, p, f["min"], c["total_fails"]))
                        bad += [f"{vname}/{scheme} {p} 「{x['text']}」{round(x['px'], 1)}px" for x in f["under10"]]
                        bad += [f"{vname}/{scheme} {p} 對比 {x['text']} {x['ratio']}<{x['need']}" for x in c["fails"]]
                    ctx.close()
            mins = min(r[3] for r in rows)
            return not bad, f"{len(rows)} 個組合；最小字級 {mins}px；對比不足 {sum(r[4] for r in rows)} 處" + ("；" + "；".join(bad[:5]) if bad else "")
        R.check("VD-10", "字級與對比：所有實驗頁與入口頁在桌面／手機、淺色／深色下，實際渲染字級 ≥ 10px、文字對比達 WCAG AA", fonts_contrast)

        def small_text():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/request-flow.html")
            seek(pg, 6)
            small = pg.evaluate("""() => [...document.querySelectorAll('.vd *')].filter(e => {
                const own=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()); if(!own) return false;
                const r=e.getBoundingClientRect(); if(!r.width) return false;
                if(e.closest('.visually-hidden,[hidden],script')) return false;
                return parseFloat(getComputedStyle(e).fontSize) < 11.99; }).map(e => e.className + ':' + e.textContent.trim().slice(0,12))""")
            ctx.close()
            return not small, "實驗區所有可見文字 ≥ 12px" if not small else f"小於 12px：{small[:6]}"
        R.check("VD-11", "輔助文字：實驗區（面板、標籤、說明）所有可見文字 ≥ 12px", small_text)

        def no_js():
            ctx = browser.new_context(java_script_enabled=False, viewport={"width": 1440, "height": 900})
            pg = ctx.new_page()
            pg.goto(base + "lab/request-flow.html")
            transcript = pg.locator("#vd-transcript").is_visible() and pg.locator("#vd-transcript").get_attribute("open") is not None
            items = pg.locator("#vd-transcript li").count()
            toolbar_hidden = not pg.locator(".vd-toolbar").is_visible()
            code = pg.locator(".vd-code pre").first.is_visible()
            ctx.close()
            return transcript and items == 27 and toolbar_hidden and code, f"文字版展開 {transcript}、{items} 步、控制列隱藏 {toolbar_hidden}、程式碼可見 {code}"
        R.check("VD-12", "沒有 JavaScript 時：程式碼與「文字版：全部步驟」可讀，不顯示無法使用的控制項", no_js)

        def offline():
            ctx, pg = T.new_page(browser, base)
            reqs = []
            pg.on("request", lambda r: reqs.append(r.url))
            for e in exps:
                pg.goto(base + f"lab/{e}.html")
                pg.click("[data-act=play]")
                pg.wait_for_timeout(150)
                pg.click("[data-act=play]")
            foreign = [u for u in reqs if not u.startswith(base)]
            ctx.close()
            return not foreign and not outside, f"{len(reqs)} 個請求都在本站子路徑內" if not foreign else f"外部請求：{foreign[:3]}"
        R.check("VD-13", "不呼叫任何 API：實驗頁的所有請求都在本站（無 Azure、無外部 CDN）", offline)

        if media is not None:
            def shots():
                media.mkdir(parents=True, exist_ok=True)
                out = []
                for name, page, vp, scheme, at, scen in (
                        ("vd-request-flow-desktop-light", "lab/request-flow.html", (1440, 900), "light", 12, 1),
                        ("vd-request-flow-desktop-dark", "lab/request-flow.html", (1440, 900), "dark", 12, 1),
                        ("vd-class-object-desktop-light", "lab/class-object.html", (1440, 900), "light", 14, 0),
                        ("vd-change-tracking-desktop-dark", "lab/change-tracking.html", (1440, 900), "dark", 9, 0),
                        ("vd-model-binding-mobile-light", "lab/model-binding.html", (390, 844), "light", 4, 1),
                        ("vd-object-reference-mobile-dark", "lab/object-reference.html", (390, 844), "dark", 9, 0),
                        ("vd-lab-hub-desktop-light", "lab.html", (1440, 900), "light", 0, 0),
                        ("vd-lab-hub-mobile-dark", "lab.html", (390, 844), "dark", 0, 0)):
                    ctx, pg = T.new_page(browser, base, vp, scheme)
                    pg.goto(base + page)
                    if scen:
                        pg.locator(".vd-scenario").nth(scen).click()
                    if at:
                        seek(pg, at)
                    pg.wait_for_timeout(150)
                    pg.screenshot(path=str(media / f"{name}.png"), full_page=False)
                    out.append(name)
                    ctx.close()
                # 操作影片：桌面逐步操作 MVC 請求流程；手機以觸控操作物件參考
                for vname, vp, page, plan in (("desktop", (1440, 900), "lab/request-flow.html", "flow"),
                                              ("mobile", (390, 844), "lab/object-reference.html", "ref")):
                    ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, record_video_dir=str(media),
                                              record_video_size={"width": vp[0], "height": vp[1]}, has_touch=vname == "mobile")
                    pg = ctx.new_page()
                    pg.goto(base + page)
                    pg.wait_for_timeout(700)
                    act = (lambda s: pg.locator(s).tap()) if vname == "mobile" else (lambda s: pg.locator(s).click())
                    for _ in range(6 if plan == "flow" else 10):
                        act("[data-act=next]")
                        pg.wait_for_timeout(650)
                    if plan == "flow":
                        act(".vd-scenario >> nth=1")
                        pg.wait_for_timeout(600)
                        for _ in range(12):
                            act("[data-act=next]")
                            pg.wait_for_timeout(500)
                        for _ in range(3):
                            act("[data-act=back]")
                            pg.wait_for_timeout(500)
                    else:
                        for _ in range(3):
                            act("[data-act=back]")
                            pg.wait_for_timeout(500)
                    act("[data-act=reset]")
                    pg.wait_for_timeout(800)
                    video = pg.video
                    ctx.close()
                    dest = media / f"vd-operation-{vname}.webm"
                    if dest.exists():
                        dest.unlink()
                    Path(video.path()).rename(dest)
                    out.append(dest.name)
                return True, "、".join(out)
            R.check("VD-14", "截圖（桌面／手機、淺色／深色）與操作影片（本機）", shots)
    finally:
        srv.shutdown()


def write_report(R: T.Runner, started: str, only: str):
    ok = all(r["ok"] for r in R.results)
    data = {"name": "feature-browser", "started": started, "only": only, "result": "PASS" if ok else "FAIL",
            "passed": sum(r["ok"] for r in R.results), "total": len(R.results), "results": R.results}
    (EVIDENCE / "feature-browser-latest.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = [f"# 功能瀏覽器測試（Playwright／Chromium）", "", f"- 開始：{started}", f"- 範圍：{only}",
             f"- 結果：{data['result']}（{data['passed']}/{data['total']}）", "", "| 編號 | 項目 | 結果 | 細節 |", "|---|---|---|---|"]
    for r in R.results:
        detail = str(r["detail"]).replace("|", "／").replace("\n", " ")
        lines.append(f"| {r['id']} | {r['title']} | {'PASS' if r['ok'] else 'FAIL'} | {detail} |")
    (EVIDENCE / "feature-browser-latest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=("all", "vd", "kg", "ux"), default="all")
    ap.add_argument("--no-media", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from playwright.sync_api import sync_playwright
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    R = T.Runner()
    site = ROOT / "build" / "preview"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        if args.only in ("all", "vd"):
            print("Visual Debugger（build/preview）")
            run_vd(browser, site, None if args.no_media else EVIDENCE / "phase5.5", R)
        if args.only in ("all", "kg"):
            try:
                import graph_browser_test as G  # Phase 5.7
            except ImportError:
                G = None
            if G:
                print("Knowledge Graph")
                G.run_kg(browser, ROOT, None if args.no_media else EVIDENCE / "obsidian-graph" / "after", R)
        if args.only in ("all", "ux"):
            import ux_scenario_test as U  # Phase 5.5R／5.7R
            print("使用者情境（build/preview）")
            U.run_ux(browser, ROOT, R)
        browser.close()
    ok = write_report(R, started, args.only)
    print(f"{'PASS' if ok else 'FAIL'} {sum(r['ok'] for r in R.results)}/{len(R.results)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
