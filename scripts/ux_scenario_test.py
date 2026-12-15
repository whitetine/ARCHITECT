"""Phase 5.5R／5.7R 使用者情境測試（UX-*），由 feature_browser_test.py 呼叫（--only ux 或 all）。

每一項模擬一個學習者實際會做的事（第一次進入、逐步看完、追蹤參考、追蹤請求、找一個概念……），
檢查的是「看得到、看得懂、操作得到」的結果，而不是只檢查元素存在。
資料以頁面內嵌的 #vd-data 與 assets/graph.json 為準（由建置產生），不在測試中另寫一份答案。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import site_browser_test as T  # noqa: E402

DATA_JS = "() => JSON.parse(document.getElementById('vd-data').textContent)"
TOP_JS = "(sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom)]; }"


def experiments(site: Path) -> list[str]:
    return sorted(p.stem for p in (site / "lab").glob("*.html"))


def step_to(pg, n: int):
    """以使用者看得到的控制項跳到第 n 步（1 起算）。"""
    btn = pg.locator(f".vd-stepbtn[data-i='{n - 1}']")
    if btn.count() and btn.is_visible():
        btn.click()
    else:
        pg.locator("[data-act=seek]").fill(str(n))


def pick_scenario(pg, data: dict, sid: str) -> dict:
    i = next(k for k, s in enumerate(data["scenarios"]) if s["id"] == sid)
    if i:
        pg.locator(".vd-scenario").nth(i).click()
    return data["scenarios"][i]


def run_ux(browser, root: Path, R: T.Runner):
    site = root / "build" / "preview"
    srv, base, _ = T.serve(site)
    exps = experiments(site)
    try:
        def first_entry():
            bad, rows = [], []
            for e in exps:
                for vp in ((1440, 900), (390, 844)):
                    ctx, pg = T.new_page(browser, base, vp)
                    pg.goto(base + f"lab/{e}.html")
                    story = pg.evaluate(TOP_JS, ".vd-story")
                    bar = pg.evaluate(TOP_JS, ".vd-toolbar")
                    sim = pg.locator(".vd-meta .sim-note, .vd-meta").first.is_visible()
                    text = pg.locator("[data-step-text]").text_content().strip()
                    if vp[0] > 1000:
                        if bar[0] > 560:
                            bad.append(f"{e} 桌面控制列在 {bar[0]}px（第一屏外或太低）")
                        if story[0] > vp[1] - 120:
                            bad.append(f"{e} 桌面說明在 {story[0]}px")
                    else:
                        if story[0] > vp[1] - 120:
                            bad.append(f"{e} 手機說明在 {story[0]}px（第一屏看不到）")
                        if bar[1] > vp[1] + 1:
                            bad.append(f"{e} 手機控制列不在畫面內 {bar}")
                    if not sim or not text or len(text) > 60:
                        bad.append(f"{e} 模擬標示 {sim}／說明長度 {len(text)}")
                    rows.append((e, vp[0], bar[0], story[0]))
                    ctx.close()
            d = [r for r in rows if r[1] > 1000]
            m = [r for r in rows if r[1] < 1000]
            return not bad, (f"{len(exps)} 個實驗：桌面控制列最低 {max(r[2] for r in d)}px、說明最低 {max(r[3] for r in d)}px；"
                             f"手機說明最低 {max(r[3] for r in m)}px（第一屏內）；每步說明 ≤ 60 字、教學模擬標示可見" if not bad else "；".join(bad[:6]))
        R.check("UX-01", "第一次進入實驗：第一屏就看得到教學模擬標示、控制列與第 1 步的簡短說明（桌面與手機）", first_entry)

        def step_through():
            bad, total = [], 0
            ctx, pg = T.new_page(browser, base)
            for e in exps:
                pg.goto(base + f"lab/{e}.html")
                data = pg.evaluate(DATA_JS)
                for si, sc in enumerate(data["scenarios"]):
                    if si:
                        pg.locator(".vd-scenario").nth(si).click()
                    for k, s in enumerate(sc["steps"]):
                        step_to(pg, k + 1)
                        cur = pg.locator(".vd-stepbtn[aria-current=step]").get_attribute("data-i")
                        items = pg.locator("[data-diff] li").count()   # 前 4 項＋「其他 n 項變化」裡的其餘項目
                        none = pg.locator("[data-diff] .vd-diff-none").count()
                        want = len(s.get("diff") or [])
                        if cur != str(k):
                            bad.append(f"{e}/{sc['id']} 第 {k + 1} 步按鈕未標示目前")
                        if (want and items != want) or (not want and not none):
                            bad.append(f"{e}/{sc['id']} 第 {k + 1} 步變化 {items}（應為 {want}）")
                        total += 1
            ctx.close()
            return not bad, f"{total} 步：用步驟按鈕從第 1 步走到最後，每一步都標示目前位置，並列出這一步的變化（或說明沒有變化）" if not bad else "；".join(bad[:6])
        R.check("UX-02", "逐步看完：以步驟按鈕從第 1 步到最後一步，每步標示目前位置並列出「之前 → 之後」的變化", step_through)

        def reference_change():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/object-reference.html")
            data = pg.evaluate(DATA_JS)
            steps = data["scenarios"][0]["steps"]
            k = next(i for i, s in enumerate(steps) if "只複製參考" in s["explain"])
            step_to(pg, k + 1)
            pg.wait_for_timeout(150)
            arrows = pg.eval_on_selector_all(".vd-arrows path.vd-arrow-ref", "ps => ps.map(p => p.getAttribute('data-arrow'))")
            chips = pg.locator(".vd-ref").all_inner_texts()
            changed = pg.locator(".vd-mem tr.is-changed, .vd-mem .is-changed").count()
            diff = pg.locator("[data-diff]").inner_text()
            step_to(pg, k + 2)
            pg.wait_for_timeout(150)
            diff2 = pg.locator("[data-diff]").inner_text()
            ctx.close()
            same_target = len(arrows) >= 2 and len(set(arrows)) == 1
            ok = same_target and len(chips) >= 2 and changed >= 1 and "→" in diff and diff2
            return ok, f"「只複製參考」那一步：{len(arrows)} 條箭頭都指向 {set(arrows)}；參考標籤 {chips}；變更標示 {changed} 處；變化「{diff.splitlines()[-1][:40]}」"
        R.check("UX-03", "參考變化：兩個變數指向同一物件時畫出兩條指向同一物件的箭頭，並標示這一步改了哪個變數", reference_change)

        def mvc_flow():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/request-flow.html")
            data = pg.evaluate(DATA_JS)
            bad, seen_resp, phases = [], False, []
            for si, sc in enumerate(data["scenarios"]):
                if si:
                    pg.locator(".vd-scenario").nth(si).click()
                for k, s in enumerate(sc["steps"]):
                    step_to(pg, k + 1)
                    lane = pg.locator(".vd-lane.is-current").get_attribute("data-stage")
                    phase = pg.locator("[data-phase]").text_content()
                    carry = pg.locator("[data-packet-text]").text_content()
                    if lane != s["stage"]:
                        bad.append(f"{sc['id']} 第 {k + 1} 步目前在 {lane}（應為 {s['stage']}）")
                    if ("Response" in phase) != (s["phase"] == "response"):
                        bad.append(f"{sc['id']} 第 {k + 1} 步方向「{phase[:12]}」≠ {s['phase']}")
                    if (s.get("carry") or "") != carry:
                        bad.append(f"{sc['id']} 第 {k + 1} 步攜帶「{carry}」≠「{s.get('carry')}」")
                    seen_resp |= s["phase"] == "response"
                    phases.append(s["phase"][0])
            svc_note = pg.locator("#vd").inner_text()
            ctx.close()
            ok = not bad and seen_resp and "不要求 Service" in svc_note
            return ok, (f"{len(phases)} 步：目前所在的層、Request／Response 方向與攜帶的資料都與每一步一致（{''.join(phases)}）；Service 標示為可選"
                        if ok else "；".join(bad[:6]) + f"；Service 說明：{svc_note[-60:]}")
        R.check("UX-04", "MVC 請求流程：每一步標出目前在哪一層、資料往伺服器還是回到瀏覽器、帶著什麼資料；Service 不被教成必要", mvc_flow)

        def model_binding():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/model-binding.html")
            data = pg.evaluate(DATA_JS)
            sc = pick_scenario(pg, data, "route-vs-form")
            n = len(sc["steps"])
            step_to(pg, n)
            pg.wait_for_timeout(150)
            rows = pg.evaluate("""() => [...document.querySelectorAll('.vd-src')].map(r => [r.closest('.vd-src-group').querySelector('.vd-src-title').textContent,
                r.querySelector('code').textContent, r.className.replace('vd-src ', '')])""")
            param = pg.locator('[data-bind-target="id"]').inner_text()
            arrows = pg.eval_on_selector_all(".vd-arrows path", "ps => ps.map(p => p.getAttribute('class'))")
            http = pg.locator('.vd-panel[data-panel="http"]').inner_text()
            pg.locator(".vd-scenario").nth(next(k for k, s in enumerate(data["scenarios"]) if s["id"] == "invalid")).click()
            sc2 = next(s for s in data["scenarios"] if s["id"] == "invalid")
            step_to(pg, len(sc2["steps"]))
            ms = pg.locator('.vd-panel[data-panel="modelstate"]').inner_text()
            bad_props = pg.locator(".vd-prop.is-bad").count()
            ctx.close()
            form_id = [r for r in rows if r[1].lower() == "id" and r[2] == "is-bound"]
            route_id = [r for r in rows if r[1].lower() == "id" and r[2] == "is-shadowed"]
            ok = (form_id and route_id and "1" in param and any("shadow" in (a or "") for a in arrows) and "403" in http
                  and bad_props >= 1 and ("無效" in ms or "False" in ms or "錯誤" in ms))
            return ok, (f"POST /Guestbooks/Edit/2＋表單 Id=1：表單的 Id 被採用 {bool(form_id)}、路由的 id 未採用 {bool(route_id)}、參數「{param.strip()}」、"
                        f"未採用的值以不同線型畫出 {any('shadow' in (a or '') for a in arrows)}、回應含 403 {'403' in http}；驗證失敗情境標出錯誤欄位 {bad_props} 個")
        R.check("UX-05", "Model Binding：表單、路由、查詢字串各自對應到哪個參數或屬性；同名時看得出誰優先（HT-25 情境）；驗證失敗時 ModelState 標出錯誤", model_binding)

        def ef_tracking():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/change-tracking.html")
            data = pg.evaluate(DATA_JS)
            steps = data["scenarios"][0]["steps"]
            k = next(i for i, s in enumerate(steps) if len(s.get("sql") or []) > len(steps[i - 1].get("sql") or []) and i and
                     any(q.lstrip().upper().startswith(("UPDATE", "INSERT", "DELETE")) for q in s["sql"]))
            step_to(pg, k)
            neq_before = pg.locator(".vd-neq").count()
            states_before = pg.locator(".vd-states li.is-current").all_inner_texts()
            step_to(pg, k + 1)
            neq_after = pg.locator(".vd-neq").count()
            states_after = pg.locator(".vd-states li.is-current").all_inner_texts()
            wall = pg.locator(".vd-ef").inner_text()
            ctx.close()
            ok = neq_before > 0 and neq_after == 0 and "SaveChanges" in wall and states_before != states_after
            return ok, f"SaveChanges 前：記憶體 ≠ 資料庫 {neq_before} 處、狀態 {states_before}；之後：{neq_after} 處、狀態 {states_after}"
        R.check("UX-06", "EF6 變更追蹤：SaveChanges 之前標出記憶體與資料庫不同的欄位，之後一致；實體狀態看得出改變", ef_tracking)

        g = json.loads((site / "assets" / "graph.json").read_text(encoding="utf-8"))

        def graph_find():
            ctx, pg = T.new_page(browser, base, motion="reduce")
            pg.goto(base + "graph.html")
            pg.wait_for_selector(".kg.is-ready")
            pg.fill("#kg-search", "模型繫結")
            pg.press("#kg-search", "Enter")
            pg.wait_for_function("() => document.getElementById('kg').getAttribute('data-selected') === 'K-model-binding'", timeout=5000)
            pg.wait_for_timeout(200)
            box = pg.locator('.kg-node[data-id="K-model-binding"] .kg-shape').bounding_box()
            svg = pg.locator(".kg-svg").bounding_box()
            free_right = pg.evaluate("""() => { const d = document.querySelector('[data-kg-detail]'), c = document.querySelector('.kg-canvas').getBoundingClientRect();
                return d.hidden || getComputedStyle(d).position !== 'absolute' ? c.right : d.getBoundingClientRect().left - 4; }""")
            centred = abs((box["x"] + box["width"] / 2) - (svg["x"] + free_right) / 2) < 40
            title = pg.locator(".kg-detail-title").text_content()
            link = pg.locator(".kg-detail a.btn").get_attribute("href")
            ctx.close()
            ok = centred and "Model Binding" in title and link.endswith("lessons/K-model-binding.html")
            return ok, f"搜尋「模型繫結」→ Enter：Model Binding 移到畫面中央（避開右側摘要）{centred}；右側顯示「{title}」與「前往文章」（{link}）"
        R.check("UX-07", "在圖譜找一個概念：以中文搜尋後直接定位到畫面中央，旁邊有摘要與前往文章", graph_find)

        def graph_expand():
            # 原本的「展開第二層」改為局部圖譜的深度（1～3 層）：更深一層的頁面以淡色區分，並可收回
            ctx, pg = T.new_page(browser, base, motion="reduce")
            pg.goto(base + "graph.html#local=O03")
            pg.wait_for_selector(".kg.is-ready")
            n0 = pg.locator(".kg-nodes .kg-node").count()
            pg.click("[data-kg-act=settings]")
            pg.eval_on_selector('[data-kg-depth][value="2"]', "c => c.closest('details').open = true")
            pg.locator('[data-kg-depth][value="2"]').check()
            n1 = pg.locator(".kg-nodes .kg-node").count()
            second = pg.locator(".kg-nodes .kg-node.is-far").count()
            bar = pg.locator("[data-kg-local-depth]").text_content()
            pg.locator('[data-kg-depth][value="1"]').check()
            n2 = pg.locator(".kg-nodes .kg-node").count()
            ctx.close()
            ok = n1 > n0 and second == n1 - n0 and "深度 2" in bar and n2 == n0
            return ok, f"O03：一層 {n0} 個節點 → 深度 2 共 {n1} 個（第二層 {second} 個以淡色標示，資訊列「{bar.strip()}」）→ 改回 1 層 {n2} 個"
        R.check("UX-08", "展開節點：以一頁為中心時可展開第二層、第二層與一階有區別，並可收回", graph_expand)

        def graph_views():
            ctx, pg = T.new_page(browser, base, motion="reduce")
            pg.goto(base + "graph.html#local=M03")
            pg.wait_for_selector(".kg.is-ready")
            pg.click("[data-kg-view=path]")
            path_center = pg.get_attribute("#kg", "data-center")
            current = pg.locator(".kg-col.is-center-col .kg-pill").get_attribute("data-id")
            pg.click("[data-kg-view=global]")
            glob = pg.evaluate("() => [document.getElementById('kg').getAttribute('data-selected'), document.querySelectorAll('.kg-nodes .kg-node').length, location.hash]")
            pg.fill("#kg-search", "類別與物件")
            pg.press("#kg-search", "Enter")
            pg.locator(".kg-detail [data-kg-goto^='path:']").click()
            back_path = pg.get_attribute("#kg", "data-center")
            url = pg.url
            ctx.close()
            ok = (path_center == "M03" and current == "M03" and glob[0] == "M03" and glob[1] > 40 and glob[2] == "#global=M03"
                  and back_path == "O02" and url.endswith("#path=O02"))
            return ok, (f"局部 M03 → 學習路徑仍以 M03 為目前頁 {current}；全域圖譜保留選取 {glob[0]}（{glob[1]} 個節點、{glob[2]}）；"
                        f"全域中選 O02 →「學習路徑」→ {back_path}（{url.split('/')[-1]}）")
        R.check("UX-09", "切換檢視：局部圖譜、學習路徑與全域圖譜之間切換時保留目前的頁面，網址可分享", graph_views)

        def mobile_dark():
            bad, rows = [], []
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark", has_touch=True, is_mobile=True)
            pg = ctx.new_page()
            for e in exps:
                pg.goto(base + f"lab/{e}.html")
                data = pg.evaluate(DATA_JS)
                for si, sc in enumerate(data["scenarios"]):
                    if si:
                        pg.locator(".vd-scenario").nth(si).tap()
                    for _ in range(len(sc["steps"]) - 1):
                        pg.locator("[data-act=next]").tap(timeout=5000)
                        bar = pg.evaluate(TOP_JS, ".vd-toolbar")
                        w = pg.evaluate("() => innerWidth")
                        if bar[1] > 845 or w > 390:
                            bad.append(f"{e}/{sc['id']} 控制列 {bar}、版面寬 {w}")
                            break
                rows.append(e)
            pg.goto(base + "graph.html")
            pg.wait_for_selector(".kg.is-ready")
            layout = pg.get_attribute("#kg", "data-layout")
            ow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            c = pg.evaluate(T.CONTRAST_JS)
            ctx.close()
            ok = not bad and layout == "tall" and ow <= 1 and not c["fails"]
            return ok, (f"深色手機：{len(rows)} 個實驗的每個情境都以觸控走完，控制列一直留在畫面底部、版面寬度不超過 390px；圖譜直式 {layout}、無溢出、對比不足 {len(c['fails'])}"
                        if ok else "；".join(bad[:5]) + f"；圖譜 {layout} 溢出 {ow} 對比 {c['fails'][:2]}")
        R.check("UX-10", "手機＋深色：以觸控走完所有實驗與情境，控制列不被推出畫面；圖譜直式、無溢出、對比合格", mobile_dark)

        def keyboard_jump():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab/class-object.html")
            data = pg.evaluate(DATA_JS)
            k = next(i for i, x in enumerate(data["scenarios"][0]["steps"]) if x.get("note") and i >= 2)
            pg.locator(f".vd-stepbtn[data-i='{k}']").focus()
            pg.keyboard.press("Enter")
            s = pg.get_attribute("#vd", "data-step")
            live = pg.locator("[data-live]").inner_text()
            pg.locator("details.vd-more > summary").first.focus()
            pg.keyboard.press("Enter")
            opened = pg.locator("details.vd-more").get_attribute("open") is not None
            ctx.close()
            ok = s == str(k + 1) and live.startswith(f"第 {k + 1} 步") and opened
            return ok, f"Tab 到第 {k + 1} 步的按鈕按 Enter → 第 {s} 步、朗讀「{live[:16]}…」；進階說明可用鍵盤展開 {opened}"
        R.check("UX-11", "鍵盤：直接跳到任一步（步驟按鈕）並朗讀；進階說明可用鍵盤展開", keyboard_jump)

        def regression():
            bad = []
            ctx, pg = T.new_page(browser, base)
            for p, want in (("index.html", ".book-item"), ("lessons/O02.html", ".rel-labs a"), ("lessons/M04.html", "main h1"),
                            ("lab.html", ".vd-card"), ("explore.html", "a[href='graph.html']")):
                pg.goto(base + p)
                if not pg.locator(want).count():
                    bad.append(f"{p} 缺 {want}")
            if pg._errors:
                bad.append(f"console {pg._errors[:2]}")
            ctx.close()
            return not bad, "首頁書本、文章頁的實驗入口、M04 文章、互動實驗入口、知識庫的圖譜入口都正常，無 console error" if not bad else "；".join(bad)
        R.check("UX-12", "首頁與文章頁回歸：改版不影響首頁、文章頁、實驗入口與知識庫", regression)
    finally:
        srv.shutdown()
