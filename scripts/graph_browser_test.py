"""Phase 5.7 Knowledge Graph 的瀏覽器測試（KG-*），由 feature_browser_test.py 呼叫。

- 正式站（docs/，只含已發布文章）：節點數、無外洩、篩選、搜尋、選取、拖曳、縮放、鍵盤、替代清單、字級與對比、手機。
- 多章節：在暫存專案加入虛構的 CH99（tests/fixtures/chapter2）後建置正式站，檢查跨章節關聯與 draft 單元不外洩。
- 效能：以 page.route 換成 600 個節點的合成資料（只在測試中，不寫入任何網站）。
截圖與影片寫入 reports/evidence/phase5.7/（本機，不進 Git）。
"""
from __future__ import annotations

import json
import math
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import site_browser_test as T  # noqa: E402

READY = ".kg.is-ready"
STATE_JS = r"""
() => {
  const r = document.getElementById('kg');
  const nodes = [...document.querySelectorAll('.kg-node')];
  const vis = nodes.filter(n => !n.hasAttribute('data-hidden'));
  const edges = [...document.querySelectorAll('.kg-edge')];
  const visE = edges.filter(e => !e.hasAttribute('data-hidden'));
  return {
    shown: r.getAttribute('data-shown'), zoom: parseFloat(r.getAttribute('data-zoom')), layout: r.getAttribute('data-layout'),
    nodes: nodes.length, visible: vis.length, edges: edges.length, visibleEdges: visE.length,
    ids: vis.map(n => n.getAttribute('data-id')),
    selected: nodes.filter(n => n.classList.contains('is-selected')).map(n => n.getAttribute('data-id')),
    neighbors: nodes.filter(n => n.classList.contains('is-neighbor')).map(n => n.getAttribute('data-id')),
    status: document.querySelector('[data-kg-status]').textContent,
    detail: document.querySelector('[data-kg-detail]').textContent,
    active: document.activeElement && document.activeElement.getAttribute('data-id'),
  };
}
"""
POS_JS = "(id) => document.querySelector(`.kg-node[data-id=\"${id}\"]`).getAttribute('transform')"
CENTER_JS = """(id) => { const r = document.querySelector(`.kg-node[data-id="${id}"] .kg-shape`).getBoundingClientRect();
  return [r.x + r.width / 2, r.y + r.height / 2]; }"""


def synthetic_graph(n_chapters=6, vols=5, per_vol=20) -> dict:
    """約 600 個節點、1500 條關聯的合成資料（只用於效能測試）。"""
    nodes, edges = [], []
    for c in range(n_chapters):
        cid = f"CHX{c}"
        nodes.append({"id": cid, "type": "chapter", "title": f"合成章節 {c}", "label": cid, "summary": "", "chapter": cid,
                      "volume": None, "url": None, "x": 0, "y": c * 900 - 420, "tx": c * 900, "ty": -300})
        for v in range(vols):
            vid = f"{cid}-v{v}"
            nodes.append({"id": vid, "type": "volume", "title": f"冊 {v}", "label": f"第 {v + 1} 冊", "summary": "", "chapter": cid,
                          "volume": vid, "color": "oop", "url": None, "x": v * 520 - 1040, "y": c * 900, "tx": c * 900, "ty": v * 560})
            edges.append({"from": vid, "to": cid, "type": "belongs-to"})
            for i in range(per_vol):
                nid = f"{vid}-n{i}"
                a = 2 * math.pi * i / per_vol
                t = "lesson" if i % 3 else "concept"
                nodes.append({"id": nid, "type": t, "title": f"節點 {c}-{v}-{i}", "label": nid, "summary": "合成資料", "chapter": cid,
                              "volume": vid, "color": "oop", "url": None,
                              "x": v * 520 - 1040 + 200 * math.cos(a), "y": c * 900 + 200 * math.sin(a),
                              "tx": c * 900 + 200 * math.cos(a), "ty": v * 560 + 200 * math.sin(a)})
                edges.append({"from": nid, "to": vid, "type": "belongs-to"})
                if i:
                    edges.append({"from": f"{vid}-n{i - 1}", "to": nid, "type": "prerequisite"})
                if i > 2:
                    edges.append({"from": nid, "to": f"{vid}-n{(i * 7) % per_vol}", "type": "related"})
    edges = [e for e in edges if e["from"] != e["to"]]
    return {"schema_version": 2, "chapters": [{"id": f"CHX{c}", "label": f"CHX{c}", "title": f"合成章節 {c}"} for c in range(n_chapters)],
            "nodes": nodes, "edges": edges}


def open_graph(browser, base, vp=(1440, 900), scheme="light", motion="no-preference", touch=False):
    if touch:
        ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme=scheme, reduced_motion=motion,
                                  has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg._errors = []  # type: ignore[attr-defined]
        pg.on("pageerror", lambda e: pg._errors.append(str(e)))
    else:
        ctx, pg = T.new_page(browser, base, vp, scheme, motion)
    pg.goto(base + "graph.html")
    pg.wait_for_selector(READY)
    return ctx, pg


def run_kg(browser, root: Path, media: Path | None, R: T.Runner):
    docs = root / "docs"
    srv, base, outside = T.serve(docs)
    g = json.loads((docs / "assets" / "graph.json").read_text(encoding="utf-8"))
    published = {p.stem for p in (docs / "lessons").glob("*.html")}
    try:
        def load():
            bad = []
            for vp in ((1440, 900), (390, 844)):
                ctx, pg = open_graph(browser, base, vp)
                st = pg.evaluate(STATE_JS)
                dom_articles = {i for i in pg.eval_on_selector_all(".kg-node.kg-lesson, .kg-node.kg-concept", "ns => ns.map(n => n.getAttribute('data-id'))")}
                if st["nodes"] != len(g["nodes"]):
                    bad.append(f"{vp[0]}px DOM 節點 {st['nodes']} ≠ graph.json {len(g['nodes'])}")
                if dom_articles != published:
                    bad.append(f"文章節點與正式站文章不一致：多 {sorted(dom_articles - published)[:3]} 少 {sorted(published - dom_articles)[:3]}")
                if pg._errors:
                    bad.append(f"console: {pg._errors[:2]}")
                ow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if ow > 1:
                    bad.append(f"{vp[0]}px 水平溢出 {ow}px")
                ctx.close()
            return not bad, (f"{len(g['nodes'])} 個節點（文章 {len(published)}）、{len(g['edges'])} 條關聯；桌面與手機無 console error、無溢出"
                             if not bad else "；".join(bad))
        R.check("KG-01", "正式站載入：節點數等於 graph.json，課程單元與概念頁節點＝正式站的已發布文章，無 console error、無水平溢出", load)

        def filters():
            ctx, pg = open_graph(browser, base)
            s0 = pg.evaluate(STATE_JS)
            backlink_default = pg.locator('[data-kg-rel][value="backlink"]').is_checked()
            hidden_back = pg.eval_on_selector_all(".kg-edge-backlink", "es => es.every(e => e.hasAttribute('data-hidden'))")
            pg.click(".kg-filters > summary")
            pg.locator('[data-kg-type][value="concept"]').uncheck()
            s1 = pg.evaluate(STATE_JS)
            concepts = sum(1 for n in g["nodes"] if n["type"] == "concept")
            pg.locator('[data-kg-type][value="concept"]').check()
            pg.locator('[data-kg-rel][value="backlink"]').check()
            s2 = pg.evaluate(STATE_JS)
            pg.locator('[data-kg-rel][value="related"]').uncheck()
            rel_hidden = pg.eval_on_selector_all(".kg-edge-related", "es => es.every(e => e.hasAttribute('data-hidden'))")
            pre_marker = pg.eval_on_selector_all(".kg-edge-prerequisite", "es => es.every(e => e.getAttribute('marker-end'))")
            dash = pg.evaluate("""() => ['prerequisite','related','backlink'].map(t => {
                const e = document.querySelector('.kg-edge-' + t); return e ? getComputedStyle(e).strokeDasharray : null; })""")
            chapter_boxes = pg.locator("[data-kg-chapter]").count()
            pg.locator("[data-kg-chapter]").first.uncheck()
            s3 = pg.evaluate(STATE_JS)
            ctx.close()
            n_back = sum(1 for e in g["edges"] if e["type"] == "backlink")
            ok = (not backlink_default and hidden_back and s1["visible"] == s0["visible"] - concepts
                  and s2["visibleEdges"] == s0["visibleEdges"] + n_back and rel_hidden and pre_marker
                  and dash[0] == "none" and dash[1] != "none" and dash[2] != "none" and dash[1] != dash[2]
                  and chapter_boxes == len(g["chapters"]) and s3["visible"] == 0)
            return ok, (f"預設 {s0['shown']}（內文連結預設關閉 {not backlink_default}）；隱藏概念頁 → {s1['visible']} 個節點；"
                        f"開啟內文連結 +{s2['visibleEdges'] - s0['visibleEdges']} 條；先修＝實線箭頭、相關＝{dash[1]}、內文連結＝{dash[2]}；"
                        f"章節篩選 {chapter_boxes} 個，取消後 {s3['visible']} 個節點")
        R.check("KG-02", "篩選：節點類型、關聯類型（先修與相關分開、線型不同）、章節；內文連結預設不顯示", filters)

        def search():
            ctx, pg = open_graph(browser, base)
            pg.fill("#kg-search", "封裝")
            pg.wait_for_timeout(50)
            st_text = pg.locator("[data-kg-search-status]").text_content()
            results = pg.locator("[data-kg-results] [data-kg-select]").all_text_contents()
            matches = pg.locator(".kg-node.is-match").count()
            pg.press("#kg-search", "Enter")
            st = pg.evaluate(STATE_JS)
            pg.fill("#kg-search", "zzzz不存在")
            none_text = pg.locator("[data-kg-search-status]").text_content()
            pg.fill("#kg-search", "M04")
            m04 = pg.locator("[data-kg-results] [data-kg-select]").first.get_attribute("data-kg-select")
            ctx.close()
            ok = "封裝與抽象" in results and matches >= 2 and st["selected"] and "封裝" in st["detail"] and "沒有符合" in none_text and m04 == "M04"
            return ok, f"「封裝」：{st_text}，{results[:4]}；Enter 選取 {st['selected']}；無結果提示「{none_text}」；M04 → {m04}"
        R.check("KG-03", "節點搜尋：中文與單元編號都能找到；Enter 選取第一筆；無結果時有文字提示", search)

        def select():
            ctx, pg = open_graph(browser, base)
            pg.click('.kg-node[data-id="O03"]', force=True)
            st = pg.evaluate(STATE_JS)
            expected = set()
            for e in g["edges"]:
                if e["type"] == "backlink":
                    continue          # 預設不顯示
                if e["from"] == "O03":
                    expected.add(e["to"])
                if e["to"] == "O03":
                    expected.add(e["from"])
            dim = pg.evaluate("""() => { const n = [...document.querySelectorAll('.kg-node')].find(x =>
                 !x.classList.contains('is-selected') && !x.classList.contains('is-neighbor')); return n ? parseFloat(getComputedStyle(n).opacity) : 1; }""")
            active = pg.locator(".kg-edge.is-active").count()
            groups = pg.locator(".kg-detail-rel dt").all_text_contents()
            href = pg.locator(".kg-detail a.text-link").get_attribute("href")
            pg.locator(".kg-detail a.text-link").click()
            pg.wait_for_load_state()
            arrived = pg.url.endswith("lessons/O03.html") and "封裝與抽象" in pg.title()
            ctx.close()
            ok = st["selected"] == ["O03"] and set(st["neighbors"]) == expected and dim < 0.5 and active > 0 and arrived \
                and any("建議先學" in x for x in groups) and any("相關" in x for x in groups)
            return ok, (f"選取 O03：一階鄰居 {len(st['neighbors'])} 個（應為 {len(expected)}）、標亮關聯 {active} 條、其他節點不透明度 {dim}；"
                        f"分組 {groups}；文章連結 {href} → 到達 {arrived}")
        R.check("KG-04", "選取節點：標亮一階鄰居與其關聯、其餘淡化；顯示摘要與分組關聯；可前往文章", select)

        def drag_zoom():
            ctx, pg = open_graph(browser, base)
            pg.evaluate("() => document.querySelector('.kg-bar').scrollIntoView({block: 'start'})")
            z0 = pg.evaluate(STATE_JS)["zoom"]
            box = pg.locator(".kg-svg").bounding_box()
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            pg.mouse.move(cx, cy)
            pg.mouse.wheel(0, -400)
            z1 = pg.evaluate(STATE_JS)["zoom"]
            pg.click("[data-kg-act=zoom-out]")
            z2 = pg.evaluate(STATE_JS)["zoom"]
            view0 = pg.get_attribute(".kg-view", "transform")
            pg.mouse.move(box["x"] + 12, box["y"] + 40)
            pg.mouse.down()
            pg.mouse.move(box["x"] + 112, box["y"] + 100, steps=6)
            pg.mouse.up()
            view1 = pg.get_attribute(".kg-view", "transform")
            pg.click("[data-kg-act=reset]")
            box = pg.locator(".kg-svg").bounding_box()
            nid = next(i for i in ("O01", "O02", "M04", "K-model-binding", "W01")
                       if (lambda c: box["x"] + 30 < c[0] < box["x"] + box["width"] - 30 and box["y"] + 30 < c[1] < min(box["y"] + box["height"], 900) - 50)(pg.evaluate(CENTER_JS, i)))
            p0 = pg.evaluate(POS_JS, nid)
            x, y = pg.evaluate(CENTER_JS, nid)
            pg.mouse.move(x, y)
            pg.mouse.down()
            pg.mouse.move(x + 60, y + 40, steps=6)
            pg.mouse.up()
            p1 = pg.evaluate(POS_JS, nid)
            sel_after_drag = pg.evaluate(STATE_JS)["selected"]
            pg.click("[data-kg-act=reset]")
            p2 = pg.evaluate(POS_JS, nid)
            z3 = pg.evaluate(STATE_JS)["zoom"]
            ctx.close()
            ok = z1 > z0 * 1.3 and z2 < z1 and view1 != view0 and p1 != p0 and p2 == p0 and abs(z3 - z0) < 1e-3 and not sel_after_drag
            return ok, (f"滾輪 {z0}→{z1}；縮小 → {z2}；平移 {view0 != view1}；拖曳節點 {nid} {p0} → {p1}（拖曳不會選取）；"
                        f"重設 → {p2}、縮放 {z3}")
        R.check("KG-05", "拖曳節點、平移、滾輪與按鈕縮放；「重設」還原視角與節點位置", drag_zoom)

        def keyboard():
            ctx, pg = open_graph(browser, base)
            pg.focus("#kg-search")
            seq, ok_focus = [], False
            for _ in range(12):
                pg.keyboard.press("Tab")
                a = pg.evaluate("() => document.activeElement.closest('.kg-node') ? document.activeElement.getAttribute('data-id') : null")
                if a:
                    ok_focus = True
                    seq.append(a)
                    break
            vis_focus = pg.evaluate("() => getComputedStyle(document.activeElement.querySelector('.kg-shape')).strokeWidth")
            for k in ("ArrowDown", "ArrowRight", "ArrowLeft"):
                pg.keyboard.press(k)
                seq.append(pg.evaluate(STATE_JS)["active"])
            pg.keyboard.press("Enter")
            st = pg.evaluate(STATE_JS)
            pressed = pg.evaluate("() => document.activeElement.getAttribute('aria-pressed')")
            z0 = st["zoom"]
            pg.keyboard.press("+")
            z1 = pg.evaluate(STATE_JS)["zoom"]
            pg.keyboard.press("0")
            pg.keyboard.press("Escape")
            cleared = not pg.evaluate(STATE_JS)["selected"]
            # 選取一個文章節點後再按 Enter：開啟文章
            pg.locator('.kg-node[data-id="M04"]').focus()
            pg.keyboard.press("Enter")
            pg.keyboard.press("Enter")
            try:
                pg.wait_for_url("**/lessons/M04.html", timeout=5000)
            except Exception:  # noqa: BLE001
                pass
            arrived = pg.url.endswith("lessons/M04.html")
            ctx.close()
            ok = ok_focus and len(set(x for x in seq if x)) >= 3 and st["selected"] == [seq[-1]] and pressed == "true" \
                and z1 > z0 and cleared and arrived
            return ok, (f"Tab 進入圖譜 {ok_focus}（焦點框 {vis_focus}）；方向鍵 {seq}；Enter 選取 {st['selected']}；"
                        f"+ 縮放 {z0}→{z1}；Esc 取消 {cleared}；選取後再按 Enter 開啟文章 {arrived}")
        R.check("KG-06", "鍵盤：Tab 進入、方向鍵在節點間移動、Enter 選取、再按 Enter 開啟文章、Esc 取消、+／-／0 縮放", keyboard)

        def text_list():
            ctx = browser.new_context(java_script_enabled=False, viewport={"width": 1440, "height": 900})
            pg = ctx.new_page()
            pg.goto(base + "graph.html")
            hidden_tool = not pg.locator("#kg").is_visible()
            items = pg.eval_on_selector_all("#kg-list [id^=kg-item-]", "es => es.map(e => e.id.slice(8))")
            want = {n["id"] for n in g["nodes"] if n["type"] != "chapter"}
            heads = pg.locator("#kg-list h3").all_text_contents()
            pg.locator('#kg-item-O02 .kg-li-head a').click()
            pg.wait_for_load_state()
            arrived = pg.url.endswith("lessons/O02.html")
            ctx.close()
            # 有 JavaScript 時，清單中的關聯連結跳到該項目
            ctx2, pg2 = open_graph(browser, base)
            pg2.locator('#kg-item-O03 .kg-li-rel a').first.click()
            jumped = pg2.evaluate("() => location.hash")
            ctx2.close()
            ok = hidden_tool and set(items) == want and arrived and jumped.startswith("#kg-item-") and heads
            return ok, (f"無 JavaScript：互動圖隱藏 {hidden_tool}，清單 {len(items)} 項（應為 {len(want)}）、章節標題 {heads}；"
                        f"清單文章連結可到達 {arrived}；清單內關聯連結 → {jumped}")
        R.check("KG-07", "非圖形替代介面：文字版關聯清單列出所有節點與關聯；沒有 JavaScript 也能閱讀並前往文章", text_list)

        def density():
            ctx, pg = open_graph(browser, base)
            minor_vis = pg.evaluate("() => [...document.querySelectorAll('.kg-label-minor')].filter(t => getComputedStyle(t).display !== 'none').length")
            major_vis = pg.evaluate("() => [...document.querySelectorAll('.kg-chapter .kg-label, .kg-volume .kg-label')].filter(t => getComputedStyle(t).display !== 'none').length")
            op = pg.evaluate("() => Math.max(...[...document.querySelectorAll('.kg-edge:not([data-hidden])')].map(e => parseFloat(getComputedStyle(e).opacity)))")
            for _ in range(3):
                pg.click("[data-kg-act=zoom-in]")
            minor_zoom = pg.evaluate("() => [...document.querySelectorAll('.kg-label-minor')].filter(t => getComputedStyle(t).display !== 'none').length")
            ctx.close()
            n_major = sum(1 for n in g["nodes"] if n["type"] in ("chapter", "volume"))
            ok = minor_vis == 0 and major_vis == n_major and op <= 0.75 and minor_zoom > 0
            return ok, f"預設只顯示章節與冊的名稱 {major_vis} 個（單元與概念 {minor_vis} 個）；關聯線最大不透明度 {op}；放大後顯示 {minor_zoom} 個名稱"
        R.check("KG-08", "預設資訊量適中：只顯示章節與冊的名稱、關聯線低對比；放大、懸停或選取後才顯示細節", density)

        def perf():
            big = synthetic_graph()
            ctx, pg = T.new_page(browser, base)
            pg.route("**/assets/graph.json", lambda route: route.fulfill(status=200, content_type="application/json",
                                                                         body=json.dumps(big, ensure_ascii=False)))
            t0 = time.time()
            pg.goto(base + "graph.html")
            pg.wait_for_selector(READY)
            load_ms = round((time.time() - t0) * 1000)
            render_ms = int(pg.get_attribute("#kg", "data-render-ms"))
            st = pg.evaluate(STATE_JS)
            box = pg.locator(".kg-svg").bounding_box()
            pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            t1 = time.time()
            for _ in range(20):
                pg.mouse.wheel(0, -60)
            pg.evaluate("() => new Promise(r => requestAnimationFrame(() => r()))")
            zoom_ms = round((time.time() - t1) * 1000 / 20, 1)
            t2 = time.time()
            pg.fill("#kg-search", "節點 3-2")
            search_ms = round((time.time() - t2) * 1000)
            t3 = time.time()
            pg.locator(".kg-node").nth(300).dispatch_event("pointerdown", {"pointerId": 1, "clientX": 0, "clientY": 0})
            pg.locator(".kg-node").nth(300).dispatch_event("pointerup", {"pointerId": 1, "clientX": 0, "clientY": 0})
            sel_ms = round((time.time() - t3) * 1000)
            errs = list(pg._errors)
            ctx.close()
            ok = st["nodes"] == len(big["nodes"]) and render_ms < 1500 and zoom_ms < 100 and search_ms < 1000 and not errs
            return ok, (f"{len(big['nodes'])} 個節點、{len(big['edges'])} 條關聯：初次繪製 {render_ms} ms（載入至可操作 {load_ms} ms）、"
                        f"每次滾輪縮放 {zoom_ms} ms、搜尋 {search_ms} ms、選取 {sel_ms} ms")
        R.check("KG-09", "大量節點效能：約 600 個節點的合成資料（只在測試中）仍可在 1.5 秒內繪製並流暢縮放、搜尋", perf)

        def fonts_contrast():
            rows, bad = [], []
            for vname, vp in (("desktop", (1440, 900)), ("mobile", (390, 844))):
                for scheme in ("light", "dark"):
                    ctx, pg = open_graph(browser, base, vp, scheme)
                    for state in ("default", "selected"):
                        if state == "selected":
                            pg.locator('.kg-node[data-id="M04"]').dispatch_event("pointerdown", {"pointerId": 1})
                            pg.locator('.kg-node[data-id="M04"]').dispatch_event("pointerup", {"pointerId": 1})
                            pg.click(".kg-filters > summary")
                        f = pg.evaluate(T.FONT_JS)
                        c = pg.evaluate(T.CONTRAST_JS)
                        small = pg.evaluate("""() => [...document.querySelectorAll('.kg *, .kg-list *')].filter(e => {
                            const own=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()); if(!own) return false;
                            const r=e.getBoundingClientRect(); if(!r.width) return false;
                            if(e.closest('.visually-hidden,[hidden],[data-hidden]')) return false;
                            const s=getComputedStyle(e); if(s.display==='none'||s.visibility==='hidden') return false;
                            let px=parseFloat(s.fontSize); if(e instanceof SVGElement){const m=e.getScreenCTM(); px*=m?Math.hypot(m.a,m.b):1;}
                            return px < 11.99; }).map(e => e.textContent.trim().slice(0,12))""")
                        rows.append((vname, scheme, state, f["min"], c["total_fails"], len(small)))
                        bad += [f"{vname}/{scheme}/{state} 「{x['text']}」{round(x['px'], 1)}px" for x in f["under10"]]
                        bad += [f"{vname}/{scheme}/{state} 對比 {x['text']} {x['ratio']}<{x['need']}" for x in c["fails"]]
                        bad += [f"{vname}/{scheme}/{state} 小於 12px：{small[:3]}"] if small else []
                    for p in ("lab.html", "explore.html"):
                        pg.goto(base + p)
                        c = pg.evaluate(T.CONTRAST_JS)
                        bad += [f"{vname}/{scheme} {p} 對比 {x['text']} {x['ratio']}" for x in c["fails"]]
                    ctx.close()
            mins = min(r[3] for r in rows)
            return not bad, f"{len(rows)} 個組合；最小字級 {mins}px；圖譜與清單的文字都 ≥ 12px；對比不足 0 處" if not bad else "；".join(bad[:6])
        R.check("KG-10", "字級與對比：桌面／手機 × 淺色／深色 × 預設／選取，渲染字級 ≥ 10px、圖譜文字 ≥ 12px、對比達 WCAG AA", fonts_contrast)

        def mobile():
            ctx, pg = open_graph(browser, base, (390, 844), touch=True)
            st = pg.evaluate(STATE_JS)
            sizes = pg.evaluate("""() => [...document.querySelectorAll('.kg-btn, .kg-filters > summary, #kg-search')].map(b => {
                const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })""")
            hit = pg.evaluate("() => { const r = document.querySelector('.kg-lesson .kg-hit').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }")
            pg.locator('.kg-node[data-id="O01"]').scroll_into_view_if_needed()
            x, y = pg.evaluate(CENTER_JS, "O01")
            pg.touchscreen.tap(x, y)
            sel = pg.evaluate(STATE_JS)["selected"]
            detail_below = pg.evaluate("() => document.querySelector('.kg-detail').getBoundingClientRect().top >= document.querySelector('.kg-canvas').getBoundingClientRect().bottom - 1")
            ow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            ctx.close()
            ok = st["layout"] == "tall" and all(w >= 44 and h >= 44 for w, h in sizes) and hit[0] >= 44 and sel == ["O01"] and detail_below and ow <= 1
            return ok, f"直式版面 {st['layout']}；控制項尺寸 {sizes}；節點點擊範圍 {hit}；觸控選取 {sel}；詳細資訊在圖下方 {detail_below}；溢出 {ow}px"
        R.check("KG-11", "手機（390×844、觸控）：直式版面、控制項與節點點擊範圍 ≥ 44px、觸控選取、無水平溢出", mobile)

        def motion_offline():
            ctx, pg = open_graph(browser, base, motion="reduce")
            reqs = []
            pg.on("request", lambda r: reqs.append(r.url))
            pg.reload()
            pg.wait_for_selector(READY)
            pg.click('.kg-node[data-id="O01"]', force=True)
            dur = pg.evaluate("() => getComputedStyle(document.querySelector('.kg-btn')).transitionDuration")
            foreign = [u for u in reqs if not u.startswith(base)]
            ctx.close()
            short = all(float(x.rstrip("ms").rstrip("s") or 0) <= 0.01 for x in dur.split(", "))
            return short and not foreign and not outside, f"reduced-motion 轉場 {dur}；{len(reqs)} 個請求都在本站（無 Azure、無 CDN）" if not foreign else f"外部請求 {foreign[:3]}"
        R.check("KG-12", "prefers-reduced-motion 無轉場；只讀取本站的靜態檔（不呼叫 API、不使用外部 CDN）", motion_offline)

        def entries():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab.html")
            pg.locator('a[href="graph.html"]').first.click()
            pg.wait_for_selector(READY)
            from_lab = pg.url.endswith("graph.html")
            pg.goto(base + "explore.html")
            pg.locator('a[href="graph.html"]').first.click()
            pg.wait_for_selector(READY)
            from_explore = pg.url.endswith("graph.html")
            cur = pg.locator('.primary-nav a[aria-current="page"]').text_content()
            pg.goto(base + "index.html")
            home_kg = pg.locator(".kg").count()
            ctx.close()
            return from_lab and from_explore and home_kg == 0, f"互動實驗 → 圖譜 {from_lab}；知識庫 → 圖譜 {from_explore}；導覽標示「{cur}」；首頁沒有完整圖譜介面 {home_kg == 0}"
        R.check("KG-13", "入口：從互動實驗與知識庫都能到達知識圖譜；首頁不放完整功能介面", entries)

        if media is not None:
            def shots():
                media.mkdir(parents=True, exist_ok=True)
                out = []
                for name, vp, scheme, act in (
                        ("kg-desktop-light", (1440, 900), "light", None),
                        ("kg-desktop-dark", (1440, 900), "dark", None),
                        ("kg-desktop-light-selected", (1440, 900), "light", "M04"),
                        ("kg-desktop-dark-selected", (1440, 900), "dark", "K-model-binding"),
                        ("kg-mobile-light", (390, 844), "light", None),
                        ("kg-mobile-dark-selected", (390, 844), "dark", "O03")):
                    ctx, pg = open_graph(browser, base, vp, scheme)
                    if act:
                        pg.locator(f'.kg-node[data-id="{act}"]').dispatch_event("pointerdown", {"pointerId": 1})
                        pg.locator(f'.kg-node[data-id="{act}"]').dispatch_event("pointerup", {"pointerId": 1})
                    pg.locator("#kg").scroll_into_view_if_needed()
                    pg.wait_for_timeout(150)
                    pg.screenshot(path=str(media / f"{name}.png"), full_page=False)
                    out.append(name)
                    ctx.close()
                for vname, vp in (("desktop", (1440, 900)), ("mobile", (390, 844))):
                    ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, record_video_dir=str(media),
                                              record_video_size={"width": vp[0], "height": vp[1]}, has_touch=vname == "mobile")
                    pg = ctx.new_page()
                    pg.goto(base + "graph.html")
                    pg.wait_for_selector(READY)
                    pg.locator("#kg").scroll_into_view_if_needed()
                    pg.wait_for_timeout(600)
                    pg.fill("#kg-search", "Model")
                    pg.wait_for_timeout(700)
                    pg.press("#kg-search", "Enter")
                    pg.wait_for_timeout(900)
                    pg.fill("#kg-search", "")
                    pg.click("[data-kg-act=zoom-in]")
                    pg.wait_for_timeout(500)
                    pg.click("[data-kg-act=zoom-in]")
                    pg.wait_for_timeout(700)
                    box = pg.locator(".kg-svg").bounding_box()
                    pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] - 20)
                    pg.mouse.down()
                    pg.mouse.move(box["x"] + box["width"] / 2 + 80, box["y"] + box["height"] - 120, steps=15)
                    pg.mouse.up()
                    pg.wait_for_timeout(600)
                    x, y = pg.evaluate(CENTER_JS, "O03")
                    if 0 < x < vp[0] and 0 < y < vp[1]:
                        pg.mouse.click(x, y)
                    pg.wait_for_timeout(900)
                    pg.keyboard.press("ArrowRight")
                    pg.wait_for_timeout(500)
                    pg.keyboard.press("Enter")
                    pg.wait_for_timeout(900)
                    pg.click("[data-kg-act=reset]")
                    pg.wait_for_timeout(900)
                    video = pg.video
                    ctx.close()
                    dest = media / f"kg-operation-{vname}.webm"
                    if dest.exists():
                        dest.unlink()
                    Path(video.path()).rename(dest)
                    out.append(dest.name)
                return True, "、".join(out)
            R.check("KG-14", "截圖（桌面／手機、淺色／深色、選取前後）與操作影片（本機）", shots)
    finally:
        srv.shutdown()

    # ---------------------------------------------------------------- 多章節（虛構 CH99，暫存專案）
    def multi():
        sys.path.insert(0, str(root / "tests"))
        import build as B
        from test_phase5_chapters import add_chapter2, copy_repo
        with tempfile.TemporaryDirectory(prefix="architect-kgb-") as tmp:
            r2 = copy_repo(Path(tmp))
            add_chapter2(r2, "published")
            B.build(r2, "production")
            s2, b2, _ = T.serve(r2 / "docs")
            try:
                ctx, pg = open_graph(browser, b2)
                ids = pg.eval_on_selector_all(".kg-node", "ns => ns.map(n => n.getAttribute('data-id'))")
                cross = pg.eval_on_selector_all(".kg-edge.is-cross", "es => es.length")
                chapters = pg.locator("[data-kg-chapter]").count()
                pg.click('.kg-node[data-id="CH99-O01"]', force=True)
                st = pg.evaluate(STATE_JS)
                pg.click(".kg-filters > summary")
                pg.locator('[data-kg-chapter="CH08"]').uncheck()
                after = pg.evaluate(STATE_JS)
                text = pg.content()
                ctx.close()
            finally:
                s2.shutdown()
        ok = ("CH99-O01" in ids and "CH99-O02" not in ids and "CH99" in ids and cross >= 2 and chapters == 2
              and "O01" in st["neighbors"] and "K-model-binding" in st["neighbors"]
              and all(i.startswith("CH99") or i.startswith("vol-ch99") for i in after["ids"])
              and "測試單元二" not in text[text.index('id="kg"'):])
        return ok, (f"CH99 published：章節篩選 {chapters} 個；跨章節關聯 {cross} 條；CH99-O01 的一階鄰居含 O01（先修）與 K-model-binding（相關）"
                    f" {sorted(st['neighbors'])}；draft 的 CH99-O02 不在圖中；只看 CH99 → {after['ids']}")
    R.check("KG-15", "多章節（虛構 CH99 fixture）：跨章節先修與相關關聯、章節篩選、draft 單元不外洩", multi)
