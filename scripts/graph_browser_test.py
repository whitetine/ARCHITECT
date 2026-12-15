"""Phase 5.7 Knowledge Graph 的瀏覽器測試（KG-*），由 feature_browser_test.py 呼叫（Phase 5.7R 改寫為三種檢視）。

- 正式站（docs/，只含已發布文章）：節點數、無外洩、篩選與節點對合併、搜尋定位、以節點為中心、縮放與平移、鍵盤、替代清單、
  資訊密度（名稱不重疊）、字級與對比、手機、學習路徑、三種檢視與深層連結。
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
  return {
    view: r.getAttribute('data-view'), center: r.getAttribute('data-center'), shown: r.getAttribute('data-shown'),
    zoom: parseFloat(r.getAttribute('data-zoom')), layout: r.getAttribute('data-layout'),
    ids: nodes.map(n => n.getAttribute('data-id')),
    edges: [...document.querySelectorAll('.kg-edge')].length,
    status: document.querySelector('[data-kg-status]').textContent,
    detail: document.querySelector('[data-kg-detail]').textContent,
    groups: [...document.querySelectorAll('.kg-detail-rel dt')].map(d => d.textContent),
    active: document.activeElement && document.activeElement.getAttribute('data-id'),
  };
}
"""
# 名稱互相重疊、名稱壓在其他節點圖形上（Phase 5.7R 人工驗收的主要問題）
OVERLAP_JS = r"""
() => {
  const vis = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && cs.display !== 'none' && cs.visibility !== 'hidden'; };
  const labels = [...document.querySelectorAll('.kg-label')].filter(vis).map(e => [e.closest('.kg-node'), e.getBoundingClientRect()]);
  const shapes = [...document.querySelectorAll('.kg-shape')].filter(vis).map(e => [e.closest('.kg-node'), e.getBoundingClientRect()]);
  const hit = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
  let overlaps = 0, onShapes = 0;
  for (let i = 0; i < labels.length; i++) for (let j = i + 1; j < labels.length; j++) if (hit(labels[i][1], labels[j][1])) overlaps++;
  labels.forEach(([g, a]) => { if (shapes.some(([h, b]) => h !== g && hit(a, b))) onShapes++; });
  return { labels: labels.length, overlaps, onShapes };
}
"""
CENTER_JS = """(id) => { const r = document.querySelector(`.kg-node[data-id="${id}"] .kg-shape`).getBoundingClientRect();
  return [r.x + r.width / 2, r.y + r.height / 2]; }"""
POS_JS = "(id) => document.querySelector(`.kg-node[data-id=\"${id}\"]`).getAttribute('transform')"


def pairs_of(g: dict, nid: str, rels=("prerequisite", "related")) -> dict[str, set]:
    """nid 的鄰居與原因（以節點對合併；預設不含內文連結）。"""
    out: dict[str, set] = {}
    for e in g["edges"]:
        if e["type"] not in rels:
            continue
        if e["from"] == nid:
            out.setdefault(e["to"], set()).add(e["type"])
        elif e["to"] == nid:
            out.setdefault(e["from"], set()).add(e["type"])
    return out


def wait_center(pg, nid: str):
    pg.wait_for_function("(id) => document.getElementById('kg').getAttribute('data-center') === id", arg=nid, timeout=5000)
    pg.wait_for_timeout(380)   # 移動動畫 320 ms


def go_center(pg, nid: str, title: str):
    """以搜尋前往（使用者的操作方式）。"""
    pg.fill("#kg-search", title)
    pg.locator(f'[data-kg-results] [data-kg-select="{nid}"]').click()
    wait_center(pg, nid)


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



def open_graph(browser, base, vp=(1440, 900), scheme="light", motion="no-preference", touch=False, hash_=""):
    if touch:
        ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme=scheme, reduced_motion=motion,
                                  has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg._errors = []  # type: ignore[attr-defined]
        pg.on("pageerror", lambda e: pg._errors.append(str(e)))
    else:
        ctx, pg = T.new_page(browser, base, vp, scheme, motion)
    pg.goto(base + "graph.html" + hash_)
    pg.wait_for_selector(READY)
    pg.wait_for_timeout(400)
    return ctx, pg


def run_kg(browser, root: Path, media: Path | None, R: T.Runner):
    docs = root / "docs"
    srv, base, outside = T.serve(docs)
    g = json.loads((docs / "assets" / "graph.json").read_text(encoding="utf-8"))
    by = {n["id"]: n for n in g["nodes"]}
    published = {p.stem for p in (docs / "lessons").glob("*.html")}
    first_page = next(n["id"] for n in g["nodes"] if n["type"] in ("lesson", "concept"))
    try:
        def load():
            bad = []
            for vp in ((1440, 900), (390, 844)):
                ctx, pg = open_graph(browser, base, vp)
                st = pg.evaluate(STATE_JS)
                count = int(pg.get_attribute("#kg", "data-count"))
                json_articles = {n["id"] for n in g["nodes"] if n["type"] in ("lesson", "concept")}
                expect = {first_page} | set(pairs_of(g, first_page))
                if count != len(g["nodes"]):
                    bad.append(f"data-count {count} ≠ graph.json {len(g['nodes'])}")
                if json_articles != published:
                    bad.append(f"文章節點與正式站文章不一致：多 {sorted(json_articles - published)[:3]} 少 {sorted(published - json_articles)[:3]}")
                if st["center"] != first_page or set(st["ids"]) != expect:
                    bad.append(f"{vp[0]}px 焦點 {st['center']} 顯示 {sorted(st['ids'])} ≠ {sorted(expect)}")
                pg.click("[data-kg-view=atlas]")
                pills = set(pg.eval_on_selector_all(".kg-atlas .kg-pill", "ps => ps.map(p => p.getAttribute('data-id'))"))
                if pills != published:
                    bad.append(f"全覽的頁面 {len(pills)} ≠ 正式站文章 {len(published)}")
                if pg._errors:
                    bad.append(f"console: {pg._errors[:2]}")
                ow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if ow > 1:
                    bad.append(f"{vp[0]}px 水平溢出 {ow}px")
                ctx.close()
            return not bad, (f"{len(g['nodes'])} 個節點（文章 {len(published)}）、{len(g['edges'])} 條關聯；預設焦點 {first_page}＋{len(pairs_of(g, first_page))} 個鄰居；"
                             f"全覽列出全部 {len(published)} 頁；桌面與手機無 console error、無溢出" if not bad else "；".join(bad))
        R.check("KG-01", "正式站載入：節點數等於 graph.json，文章節點＝正式站已發布文章；焦點檢視只畫中心與一階鄰居，全覽列出全部頁面；無 console error、無水平溢出", load)

        def filters():
            ctx, pg = open_graph(browser, base, hash_="#focus=M04")
            s0 = pg.evaluate(STATE_JS)
            want0 = pairs_of(g, "M04")
            backlink_default = pg.locator('[data-kg-rel][value="backlink"]').is_checked()
            one_per_pair = s0["edges"] == len(s0["ids"]) - 1
            pre_marker = pg.eval_on_selector_all(".kg-edge-prerequisite", "es => es.length > 0 && es.every(e => e.getAttribute('marker-end'))")
            dash = pg.evaluate("""() => ['prerequisite','related'].map(t => { const e = document.querySelector('.kg-edge-' + t); return e ? getComputedStyle(e).strokeDasharray : null; })""")
            pg.click(".kg-filters > summary")
            pg.locator('[data-kg-rel][value="backlink"]').check()
            pg.wait_for_timeout(400)
            s1 = pg.evaluate(STATE_JS)
            want1 = pairs_of(g, "M04", ("prerequisite", "related", "backlink"))
            back_dash = pg.evaluate("() => { const e = document.querySelector('.kg-edge-backlink'); return e ? getComputedStyle(e).strokeDasharray : null; }")
            pg.locator('[data-kg-rel][value="related"]').uncheck()
            pg.locator('[data-kg-rel][value="backlink"]').uncheck()
            pg.wait_for_timeout(400)
            s2 = pg.evaluate(STATE_JS)
            want2 = pairs_of(g, "M04", ("prerequisite",))
            chapter_boxes = pg.locator("[data-kg-chapter]").count()
            ctx.close()
            n_ch = len(g["chapters"])
            ok = (not backlink_default and set(s0["ids"]) == {"M04"} | set(want0) and one_per_pair and pre_marker
                  and dash[0] == "none" and dash[1] not in (None, "none")
                  and set(s1["ids"]) == {"M04"} | set(want1) and back_dash not in (None, "none", dash[1])
                  and set(s2["ids"]) == {"M04"} | set(want2) and chapter_boxes == (n_ch if n_ch > 1 else 0))
            return ok, (f"M04：預設 {len(s0['ids']) - 1} 個鄰居、{s0['edges']} 條線（一對頁面一條 {one_per_pair}；內文連結預設關閉 {not backlink_default}）；"
                        f"開啟內文連結 → {len(s1['ids']) - 1} 個；只看先修 → {len(s2['ids']) - 1} 個；先修＝實線箭頭、相關＝{dash[1]}、內文連結＝{back_dash}；"
                        f"章節篩選 {chapter_boxes} 個（只在多章節出現）")
        R.check("KG-02", "篩選與合併：關聯類型（先修與相關分開、線型不同）、一對頁面只畫一條線、內文連結預設不顯示；章節篩選只在多章節出現", filters)

        def search():
            ctx, pg = open_graph(browser, base)
            pg.fill("#kg-search", "封裝")
            st_text = pg.locator("[data-kg-search-status]").text_content()
            results = pg.locator("[data-kg-results] [data-kg-select]").all_text_contents()
            first = pg.locator("[data-kg-results] [data-kg-select]").first.get_attribute("data-kg-select")
            pg.press("#kg-search", "Enter")
            wait_center(pg, first)
            st = pg.evaluate(STATE_JS)
            pg.fill("#kg-search", "zzzz不存在")
            none_text = pg.locator("[data-kg-search-status]").text_content()
            pg.fill("#kg-search", "M04")
            m04 = pg.locator("[data-kg-results] [data-kg-select]").first.get_attribute("data-kg-select")
            pg.click("[data-kg-view=atlas]")
            pg.fill("#kg-search", "Routing")
            pg.locator("[data-kg-results] [data-kg-select]").first.click()
            pg.wait_for_timeout(700)
            located = pg.evaluate("""() => { const p = document.querySelector('.kg-atlas .kg-pill.is-center'); if (!p) return null;
                const r = p.getBoundingClientRect(); return [p.getAttribute('data-id'), document.activeElement === p, r.top >= 0 && r.bottom <= innerHeight]; }""")
            ctx.close()
            ok = (any("封裝與抽象" in r for r in results) and st["center"] == first and by[first]["title"] in st["detail"]
                  and "沒有符合" in none_text and m04 == "M04" and located and located[0] == "K-routing" and located[1] and located[2])
            return ok, f"「封裝」：{st_text}，{results[:4]}；Enter → 以 {st['center']} 為中心；無結果「{none_text}」；M04 → {m04}；全覽中搜尋 Routing → {located}"
        R.check("KG-03", "搜尋：中文與單元編號都能找到；Enter 前往第一筆並以它為中心；無結果有文字提示；全覽中搜尋會定位到該頁", search)

        def select():
            ctx, pg = open_graph(browser, base, hash_="#focus=O03")
            dgroups = pg.evaluate(STATE_JS)["groups"]
            reasons = pg.locator(".kg-chip-why").count()
            neighbor = sorted(pairs_of(g, "O03"))[0]
            pg.locator(f'.kg-node[data-id="{neighbor}"]').click()
            wait_center(pg, neighbor)
            st = pg.evaluate(STATE_JS)
            want = {neighbor} | set(pairs_of(g, neighbor))
            pg.keyboard.press("Escape")
            pg.goto(base + "graph.html#focus=O03")
            pg.wait_for_selector(READY)
            href = pg.locator(".kg-detail a.btn").get_attribute("href")
            pg.locator(".kg-detail a.btn").click()
            pg.wait_for_load_state()
            arrived = pg.url.endswith("lessons/O03.html") and "封裝與抽象" in pg.title()
            ctx.close()
            ok = set(st["ids"]) == want and "O03" in st["ids"] and arrived and any("建議先學" in x for x in dgroups) and any("相關" in x for x in dgroups) and reasons > 0
            return ok, (f"點 O03 的鄰居 {neighbor} → 以它為中心，顯示 {len(st['ids'])} 個節點（應為 {len(want)}，含 O03）；"
                        f"O03 詳細資訊分組 {dgroups}、原因標籤 {reasons} 個；前往文章 {href} → 到達 {arrived}")
        R.check("KG-04", "選取節點：點一個鄰居就以它為中心並重新排列一階鄰居；詳細資訊顯示摘要、分組關聯與原因；可前往文章", select)

        def zoom_pan():
            ctx, pg = open_graph(browser, base, hash_="#focus=M04")
            pg.evaluate("() => document.querySelector('.kg-bar').scrollIntoView({block: 'start', behavior: 'instant'})")
            pg.wait_for_timeout(100)
            z0 = pg.evaluate(STATE_JS)["zoom"]
            box = pg.locator(".kg-svg").bounding_box()
            y0 = pg.evaluate("() => scrollY")
            pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            pg.mouse.wheel(0, 300)
            y1, last = y0, None
            for _ in range(20):                      # 等平滑捲動結束（最多 2 秒）
                pg.wait_for_timeout(100)
                y1 = pg.evaluate("() => scrollY")
                if y1 == last:
                    break
                last = y1
            z_plain = pg.evaluate(STATE_JS)["zoom"]
            hint = pg.locator("[data-kg-wheel-hint]").is_visible()
            pg.evaluate("() => document.querySelector('.kg-bar').scrollIntoView({block: 'start', behavior: 'instant'})")
            pg.wait_for_timeout(100)
            box = pg.locator(".kg-svg").bounding_box()
            pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            pg.keyboard.down("Control")
            pg.mouse.wheel(0, -300)
            pg.keyboard.up("Control")
            z1 = pg.evaluate(STATE_JS)["zoom"]
            pg.click("[data-kg-act=zoom-out]")
            z2 = pg.evaluate(STATE_JS)["zoom"]
            pg.click("[data-kg-act=zoom-in]")
            z3 = pg.evaluate(STATE_JS)["zoom"]
            box = pg.locator(".kg-svg").bounding_box()
            view0 = pg.get_attribute(".kg-view", "transform")
            pg.mouse.move(box["x"] + 14, box["y"] + 14)
            pg.mouse.down()
            pg.mouse.move(box["x"] + 114, box["y"] + 74, steps=6)
            pg.mouse.up()
            view1 = pg.get_attribute(".kg-view", "transform")
            nid = sorted(pairs_of(g, "M04"))[0]
            p0 = pg.evaluate(POS_JS, nid)
            x, y = pg.evaluate(CENTER_JS, nid)
            pg.mouse.move(x, y)
            pg.mouse.down()
            pg.mouse.move(x + 40, y + 30, steps=5)
            pg.mouse.up()
            p1 = pg.evaluate(POS_JS, nid)
            centre_after = pg.evaluate(STATE_JS)["center"]
            for _ in range(12):                                 # 縮到最小：名稱仍 ≥ 12px
                pg.click("[data-kg-act=zoom-out]")
            min_label = pg.evaluate("""() => Math.min(...[...document.querySelectorAll('.kg-label')].map(t => {
                const m = t.getScreenCTM(); return parseFloat(getComputedStyle(t).fontSize) * Math.hypot(m.a, m.b); }))""")
            pg.click("[data-kg-act=reset]")
            z4 = pg.evaluate(STATE_JS)["zoom"]
            ctx.close()
            ok = (y1 > y0 + 100 and abs(z_plain - z0) < 1e-3 and hint and z1 > z0 * 1.3 and z2 < z1 and z3 > z2
                  and view1 != view0 and p1 == p0 and centre_after == "M04" and abs(z4 - z0) < 1e-3 and min_label >= 11.99)
            return ok, (f"一般滾輪：頁面捲動 {y0}→{y1}、縮放不變 {z_plain}、提示 {hint}；Ctrl＋滾輪 {z0}→{z1}；按鈕 −/+ {z2}/{z3}；"
                        f"拖曳背景平移 {view0 != view1}；拖曳節點不移動節點 {p0 == p1}、中心仍是 {centre_after}；縮到最小時名稱 {round(min_label, 1)}px；重設 → {z4}")
        R.check("KG-05", "縮放與平移：一般滾輪捲動頁面（無滾輪陷阱並提示）、Ctrl＋滾輪與按鈕縮放（縮到最小名稱仍 ≥ 12px）、拖曳背景平移、節點固定不被拖動；「重設」還原視角", zoom_pan)

        def keyboard():
            ctx, pg = open_graph(browser, base, hash_="#focus=M04")
            pg.focus("#kg-search")
            ok_focus = False
            for _ in range(14):
                pg.keyboard.press("Tab")
                if pg.evaluate("() => !!document.activeElement.closest('.kg-node')"):
                    ok_focus = True
                    break
            first = pg.evaluate(STATE_JS)["active"]
            seq = [first]
            for k in ("ArrowLeft", "ArrowRight", "ArrowRight", "ArrowUp"):
                pg.keyboard.press(k)
                seq.append(pg.evaluate(STATE_JS)["active"])
            target = seq[-1]
            pg.keyboard.press("Enter")
            if target != "M04":
                wait_center(pg, target)
            st = pg.evaluate(STATE_JS)
            z0 = st["zoom"]
            pg.keyboard.press("+")
            z1 = pg.evaluate(STATE_JS)["zoom"]
            pg.keyboard.press("0")
            z2 = pg.evaluate(STATE_JS)["zoom"]
            pg.keyboard.press("Escape")
            wait_center(pg, "M04")
            back = pg.evaluate(STATE_JS)["center"]
            focus_back = pg.evaluate(STATE_JS)["active"]
            pg.locator(".kg-tab[aria-selected=true]").focus()
            pg.keyboard.press("ArrowRight")
            view = pg.evaluate(STATE_JS)["view"]
            pg.keyboard.press("ArrowLeft")
            pg.wait_for_timeout(400)
            pg.locator('.kg-node[data-id="M04"]').focus()
            pg.keyboard.press("Enter")
            try:
                pg.wait_for_url("**/lessons/M04.html", timeout=5000)
            except Exception:  # noqa: BLE001
                pass
            arrived = pg.url.endswith("lessons/M04.html")
            ctx.close()
            ok = (ok_focus and first == "M04" and len(set(x for x in seq if x)) >= 3 and st["center"] == target and target != "M04"
                  and z1 > z0 and abs(z2 - z0) < 1e-3 and back == "M04" and focus_back == "M04" and view == "path" and arrived)
            return ok, (f"Tab 進入圖譜，焦點在中心 {first}；方向鍵 {seq}；Enter → 以 {st['center']} 為中心；+ {z0}→{z1}、0 → {z2}；"
                        f"Esc 回到 {back}（焦點 {focus_back}）；分頁方向鍵 → {view}；中心頁 Enter 開啟文章 {arrived}")
        R.check("KG-06", "鍵盤：Tab 進入、方向鍵在節點間移動、Enter 以該頁為中心、在中心頁按 Enter 開啟文章、Esc 回到上一個中心、+／-／0 縮放、分頁方向鍵切換", keyboard)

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
            ctx2, pg2 = open_graph(browser, base)
            pg2.locator('#kg-item-O03 .kg-li-rel a').first.click()
            jumped = pg2.evaluate("() => location.hash")
            ctx2.close()
            ok = hidden_tool and set(items) == want and arrived and jumped.startswith("#kg-item-") and heads
            return ok, (f"無 JavaScript：互動圖隱藏 {hidden_tool}，清單 {len(items)} 項（應為 {len(want)}）、章節標題 {heads}；"
                        f"清單文章連結可到達 {arrived}；清單內關聯連結 → {jumped}")
        R.check("KG-07", "非圖形替代介面：文字版關聯清單列出所有節點與關聯；沒有 JavaScript 也能閱讀並前往文章", text_list)

        def density():
            bad, worst, checked = [], (0, ""), 0
            pages = [n["id"] for n in g["nodes"] if n["type"] in ("lesson", "concept")]
            for vp in ((1440, 900), (390, 844)):
                ctx, pg = open_graph(browser, base, vp)
                for expand in (False, True):
                    if expand:
                        pg.click("[data-kg-act=expand]")
                    for nid in pages:
                        if pg.evaluate(STATE_JS)["center"] != nid:
                            go_center(pg, nid, by[nid]["title"])
                        m = pg.evaluate(OVERLAP_JS)
                        checked += 1
                        if m["overlaps"] or m["onShapes"]:
                            bad.append(f"{vp[0]}px{'＋第二層' if expand else ''} {nid}：重疊 {m['overlaps']}、壓在圖形上 {m['onShapes']}")
                        n_shown = len(pg.evaluate(STATE_JS)["ids"])
                        if n_shown > worst[0]:
                            worst = (n_shown, f"{nid}{'＋第二層' if expand else ''}")
                    if pg._errors:
                        bad.append(f"console {pg._errors[:2]}")
                ctx.close()
            ctx, pg = open_graph(browser, base, hash_="#atlas")
            ov0 = pg.eval_on_selector_all(".kg-overlay path.kg-ov", "ps => ps.length")
            pg.hover('.kg-atlas .kg-pill[data-id="K-model-binding"]')
            pg.wait_for_timeout(150)
            ov1 = pg.eval_on_selector_all(".kg-overlay path.kg-ov", "ps => ps.length")
            ctx.close()
            ok = not bad and ov0 == 0 and ov1 > 0 and worst[0] < len(g["nodes"])
            return ok, (f"{checked} 個畫面（{len(pages)} 個中心 × 桌面／手機 × 有無第二層）：名稱重疊 0、壓在其他圖形上 0；最多同時顯示 {worst[0]} 個節點"
                        f"（{worst[1]}，全圖 {len(g['nodes'])}）；全覽預設不畫線 {ov0}，滑過一頁畫出 {ov1} 條" if not bad else "；".join(bad[:6]))
        R.check("KG-08", "資訊密度：焦點檢視只畫中心與鄰居，所有中心頁（桌面／手機、有無第二層）名稱不重疊也不壓在其他節點上；全覽預設不畫關聯線", density)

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
            t2 = time.time()
            pg.fill("#kg-search", "節點 3-2")
            search_ms = round((time.time() - t2) * 1000)
            pg.locator("[data-kg-results] [data-kg-select]").first.click()
            t3 = time.time()
            pg.click("[data-kg-act=expand]")
            expand_ms = round((time.time() - t3) * 1000)
            t4 = time.time()
            pg.click("[data-kg-view=atlas]")
            atlas_ms = round((time.time() - t4) * 1000)
            pills = pg.locator(".kg-atlas .kg-pill").count()
            t5 = time.time()
            pg.click("[data-kg-view=path]")
            path_ms = round((time.time() - t5) * 1000)
            errs = list(pg._errors)
            ctx.close()
            n_pages = sum(1 for n in big["nodes"] if n["type"] in ("lesson", "concept"))
            ok = pills == n_pages and render_ms < 1500 and search_ms < 1000 and expand_ms < 1000 and atlas_ms < 1500 and path_ms < 1000 and not errs
            return ok, (f"{len(big['nodes'])} 個節點、{len(big['edges'])} 條關聯：初次繪製 {render_ms} ms（載入至可操作 {load_ms} ms）、搜尋 {search_ms} ms、"
                        f"展開第二層 {expand_ms} ms、全覽 {atlas_ms} ms（{pills} 頁）、學習路徑 {path_ms} ms" + (f"；錯誤 {errs[:2]}" if errs else ""))
        R.check("KG-09", "大量節點效能：約 600 個節點的合成資料（只在測試中）仍可在 1.5 秒內繪製，搜尋、展開、切換檢視流暢", perf)

        def fonts_contrast():
            rows, bad = [], []
            for vname, vp in (("desktop", (1440, 900)), ("mobile", (390, 844))):
                for scheme in ("light", "dark"):
                    ctx, pg = open_graph(browser, base, vp, scheme, hash_="#focus=M04")
                    for state in ("focus", "focus-2nd", "path", "atlas"):
                        if state == "focus-2nd":
                            pg.click("[data-kg-act=expand]")
                            pg.click(".kg-filters > summary")
                            pg.wait_for_timeout(400)
                        elif state in ("path", "atlas"):
                            pg.click(f"[data-kg-view={state}]")
                            pg.wait_for_timeout(200)
                            if state == "atlas":
                                pg.hover('.kg-atlas .kg-pill[data-id="M04"]')
                        f = pg.evaluate(T.FONT_JS)
                        c = pg.evaluate(T.CONTRAST_JS)
                        small = pg.evaluate("""() => [...document.querySelectorAll('.kg *, .kg-list *')].filter(e => {
                            const own=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()); if(!own) return false;
                            const r=e.getBoundingClientRect(); if(!r.width) return false;
                            if(e.closest('.visually-hidden,[hidden],.kg-measure')) return false;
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
        R.check("KG-10", "字級與對比：桌面／手機 × 淺色／深色 × 焦點／第二層／學習路徑／全覽，渲染字級 ≥ 10px、圖譜文字 ≥ 12px、對比達 WCAG AA", fonts_contrast)

        def mobile():
            ctx, pg = open_graph(browser, base, (390, 844), touch=True)
            st = pg.evaluate(STATE_JS)
            sizes = pg.evaluate("""() => [...document.querySelectorAll('.kg-tab, .kg-btn, .kg-filters > summary, #kg-search')].filter(b => b.getClientRects().length).map(b => {
                const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })""")
            hit = pg.evaluate("() => { const r = document.querySelector('.kg-node .kg-hit').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }")
            touch_action = pg.evaluate("() => getComputedStyle(document.querySelector('.kg-svg')).touchAction")
            nid = sorted(pairs_of(g, first_page))[0]
            pg.locator(f'.kg-node[data-id="{nid}"]').scroll_into_view_if_needed()
            lab = pg.locator(f'.kg-node[data-id="{nid}"] .kg-label').bounding_box()
            pg.touchscreen.tap(lab["x"] + lab["width"] * 0.7, lab["y"] + lab["height"] / 2)   # 點名稱（不是圓點）
            wait_center(pg, nid)
            centre = pg.evaluate(STATE_JS)["center"]
            detail_below = pg.evaluate("() => document.querySelector('.kg-detail').getBoundingClientRect().top >= document.querySelector('.kg-canvas').getBoundingClientRect().bottom - 1")
            pg.locator(".kg-tab[data-kg-view=atlas]").tap()
            pill_sizes = pg.evaluate("() => [...document.querySelectorAll('.kg-atlas .kg-pill, .kg-vol-head')].map(p => Math.round(p.getBoundingClientRect().height))")
            ow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            ctx.close()
            ok = (st["layout"] == "tall" and all(w >= 44 and h >= 44 for w, h in sizes) and hit[0] >= 44 and "pan" in touch_action
                  and centre == nid and detail_below and min(pill_sizes) >= 44 and ow <= 1)
            return ok, (f"直式版面 {st['layout']}；控制項尺寸 {sizes}；節點點擊範圍 {hit}；touch-action {touch_action}（單指可捲動頁面）；"
                        f"點名稱 {nid} → 中心 {centre}；詳細資訊在圖下方 {detail_below}；全覽按鈕最小高度 {min(pill_sizes)}；溢出 {ow}px")
        R.check("KG-11", "手機（390×844、觸控）：直式一欄版面、控制項與節點點擊範圍 ≥ 44px、單指捲動不被攔截、點節點名稱即以它為中心、無水平溢出", mobile)

        def motion_offline():
            ctx, pg = open_graph(browser, base, motion="reduce", hash_="#focus=M04")
            reqs = []
            pg.on("request", lambda r: reqs.append(r.url))
            pg.reload()
            pg.wait_for_selector(READY)
            nid = sorted(pairs_of(g, "M04"))[0]
            pg.locator(f'.kg-node[data-id="{nid}"]').click()
            p_now = pg.evaluate(POS_JS, nid)
            pg.wait_for_timeout(500)
            p_later = pg.evaluate(POS_JS, nid)
            dur = pg.evaluate("() => getComputedStyle(document.querySelector('.kg-edge')).transitionDuration")
            foreign = [u for u in reqs if not u.startswith(base)]
            ctx.close()
            short = all(float(x.rstrip("ms").rstrip("s") or 0) <= 0.01 for x in dur.split(", "))
            instant = p_now == p_later
            return short and instant and not foreign and not outside, (f"reduced-motion：重新置中立即完成 {instant}、轉場 {dur}；{len(reqs)} 個請求都在本站（無 Azure、無 CDN）"
                                                                       if not foreign else f"外部請求 {foreign[:3]}")
        R.check("KG-12", "prefers-reduced-motion 無移動動畫；只讀取本站的靜態檔（不呼叫 API、不使用外部 CDN）", motion_offline)

        def entries():
            ctx, pg = T.new_page(browser, base)
            pg.goto(base + "lab.html")
            pg.locator('a[href="graph.html"]').first.click()
            pg.wait_for_selector(READY)
            from_lab = "graph.html" in pg.url
            pg.goto(base + "explore.html")
            pg.locator('a[href="graph.html"]').first.click()
            pg.wait_for_selector(READY)
            from_explore = "graph.html" in pg.url
            cur = pg.locator('.primary-nav a[aria-current="page"]').text_content()
            pg.goto(base + "index.html")
            home_kg = pg.locator(".kg").count()
            ctx.close()
            return from_lab and from_explore and home_kg == 0, f"互動實驗 → 圖譜 {from_lab}；知識庫 → 圖譜 {from_explore}；導覽標示「{cur}」；首頁沒有完整圖譜介面 {home_kg == 0}"
        R.check("KG-13", "入口：從互動實驗與知識庫都能到達知識圖譜；首頁不放完整功能介面", entries)

        def path_view():
            ctx, pg = open_graph(browser, base, hash_="#path=M04")
            st = pg.evaluate(STATE_JS)
            cols = pg.evaluate("""() => [...document.querySelectorAll('.kg-col')].map(c => [c.querySelector('.kg-col-title').textContent,
                [...c.querySelectorAll('.kg-pill')].map(p => p.getAttribute('data-id'))])""")
            colmap = {t: ids for t, ids in cols}
            pre = {e["from"] for e in g["edges"] if e["type"] == "prerequisite" and e["to"] == "M04"}
            nxt = {e["to"] for e in g["edges"] if e["type"] == "prerequisite" and e["from"] == "M04"}
            # 先修鏈上的所有頁面（不論距離）；只是「相關」的頁面不得出現在路徑中
            chain = set()
            frontier = {"M04"}
            for direction in ("up", "down"):
                seen, todo = set(), {"M04"}
                while todo:
                    x = todo.pop()
                    for e in g["edges"]:
                        if e["type"] != "prerequisite":
                            continue
                        y = e["from"] if direction == "up" and e["to"] == x else e["to"] if direction == "down" and e["from"] == x else None
                        if y and y not in seen:
                            seen.add(y)
                            todo.add(y)
                chain |= seen
            del frontier
            shown = {i for _, ids in cols for i in ids}
            arrows = pg.eval_on_selector_all(".kg-cols .kg-overlay path.kg-ov", "ps => ps.length")
            note = pg.locator("[data-kg-path-note]").text_content()
            pg.click("[data-kg-act=whole]")
            pg.wait_for_timeout(200)
            whole_cols = pg.locator(".kg-col").count()
            whole_pages = pg.locator(".kg-col .kg-pill").count()
            ctx.close()
            n_pages = sum(1 for n in g["nodes"] if n["type"] in ("lesson", "concept") and n["chapter"] == by["M04"]["chapter"])
            ok = (st["view"] == "path" and set(colmap.get("建議先學", [])) == pre and set(colmap.get("學完可接著學", [])) == nxt
                  and colmap.get("目前這一頁") == ["M04"] and shown == chain | {"M04"} and arrows > 0 and "不代表先後順序" in note
                  and whole_cols > 2 and whole_pages == n_pages)
            return ok, (f"M04：建議先學 {colmap.get('建議先學')}、學完可接著學 {colmap.get('學完可接著學')}、欄位 {[t for t, _ in cols]}；"
                        f"路徑中的 {len(shown)} 頁＝先修鏈 {len(chain) + 1} 頁（不含只是「相關」的頁面）、箭頭 {arrows} 條；"
                        f"說明「{note[:28]}…」；整章路線 {whole_cols} 個階段、{whole_pages} 頁（應為 {n_pages}）")
        R.check("KG-16", "學習路徑：只用「建議先學」關聯分欄（先備 → 目前 → 後續），相關不當成先修，有方向箭頭與資料限制說明；可顯示整章路線", path_view)

        def views():
            ctx, pg = open_graph(browser, base, hash_="#atlas")
            st = pg.evaluate(STATE_JS)
            sel = pg.locator(".kg-tab[aria-selected=true]").get_attribute("data-kg-view")
            pane = pg.locator("[data-kg-pane=atlas]").is_visible() and not pg.locator("[data-kg-pane=focus]").is_visible()
            note_want = g["chapters"][0].get("title_note") or ""
            note_shown = pg.locator(".kg-atlas-note").first.text_content() if note_want else ""
            head = pg.locator(".kg-vol-head").first
            vid = head.get_attribute("data-kg-toggle")
            head.click()
            collapsed = head.get_attribute("aria-expanded") == "false" and not pg.locator(f"#kg-vol-{vid}").is_visible()
            member = next(n["id"] for n in g["nodes"] if n.get("volume") == vid and n["type"] in ("lesson", "concept"))
            other = next(o for o in sorted(pairs_of(g, member)) if by[o].get("volume") != vid)
            pg.locator(f'.kg-atlas .kg-pill[data-id="{other}"]').click()
            pg.mouse.move(5, 5)
            pg.wait_for_timeout(200)
            # 關聯線的端點有一條落在收合的冊名上（聚合）
            agg = pg.evaluate("""(vid) => { const box = document.querySelector('[data-kg-atlas]').getBoundingClientRect();
                const h = document.querySelector(`[data-kg-toggle="${vid}"]`).getBoundingClientRect();
                return [...document.querySelectorAll('.kg-overlay path.kg-ov')].filter(p => { const L = p.getTotalLength();
                  return [p.getPointAtLength(0), p.getPointAtLength(L)].some(q => { const x = q.x + box.left, y = q.y + box.top;
                    return x >= h.left - 2 && x <= h.right + 2 && y >= h.top - 2 && y <= h.bottom + 2; }); }).length; }""", vid)
            pg.click("[data-kg-act=expand-all]")
            expanded = pg.locator(".kg-vol-head[aria-expanded=false]").count() == 0
            pg.locator(".kg-detail [data-kg-goto^='focus:']").click()
            pg.wait_for_timeout(400)
            st2 = pg.evaluate(STATE_JS)
            url = pg.url
            ctx.close()
            ok = (st["view"] == "atlas" and sel == "atlas" and pane and note_shown == note_want and collapsed and agg > 0
                  and expanded and st2["view"] == "focus" and st2["center"] == other and f"#focus={other}" in url)
            return ok, (f"#atlas 直接開啟全覽（分頁 {sel}、面板 {pane}）；章名附註「{note_shown}」；收合 {vid} {collapsed}；"
                        f"選取 {other} 時有 {agg} 條線聚合到收合的冊名；全部展開 {expanded}；「以它為中心」→ {st2['view']}／{st2['center']}、網址 {url.split('/')[-1]}")
        R.check("KG-17", "三種檢視與深層連結：#focus／#path／#atlas 直接開啟；全覽可收合冊、收合時關聯聚合到冊名；章名附註可見；從詳細資訊切換檢視並更新網址", views)

        if media is not None:
            def shots():
                media.mkdir(parents=True, exist_ok=True)
                out = []
                for name, vp, scheme, h in (
                        ("kg-desktop-light-focus", (1440, 900), "light", "#focus=K-model-binding"),
                        ("kg-desktop-dark-focus", (1440, 900), "dark", "#focus=M04"),
                        ("kg-desktop-light-path", (1440, 900), "light", "#path=M04"),
                        ("kg-desktop-dark-atlas", (1440, 900), "dark", "#atlas"),
                        ("kg-mobile-light-focus", (390, 844), "light", "#focus=O03"),
                        ("kg-mobile-dark-path", (390, 844), "dark", "#path=K-model-binding")):
                    ctx, pg = open_graph(browser, base, vp, scheme, hash_=h)
                    pg.locator(".kg-bar").scroll_into_view_if_needed()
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
                    pg.locator(".kg-bar").scroll_into_view_if_needed()
                    pg.wait_for_timeout(900)
                    pg.fill("#kg-search", "Model Binding")
                    pg.wait_for_timeout(800)
                    pg.press("#kg-search", "Enter")
                    pg.wait_for_timeout(1200)
                    nid = sorted(pairs_of(g, "K-model-binding"))[0]
                    pg.locator(f'.kg-node[data-id="{nid}"]').scroll_into_view_if_needed()
                    pg.locator(f'.kg-node[data-id="{nid}"]').click()
                    pg.wait_for_timeout(1200)
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(1000)
                    pg.click("[data-kg-act=expand]")
                    pg.wait_for_timeout(1200)
                    pg.click("[data-kg-view=path]")
                    pg.wait_for_timeout(1500)
                    pg.click("[data-kg-view=atlas]")
                    pg.wait_for_timeout(800)
                    pg.locator('.kg-atlas .kg-pill[data-id="M04"]').scroll_into_view_if_needed()
                    pg.locator('.kg-atlas .kg-pill[data-id="M04"]').click()
                    pg.wait_for_timeout(1500)
                    video = pg.video
                    ctx.close()
                    dest = media / f"kg-operation-{vname}.webm"
                    if dest.exists():
                        dest.unlink()
                    Path(video.path()).rename(dest)
                    out.append(dest.name)
                return True, "、".join(out)
            R.check("KG-14", "截圖（桌面／手機、淺色／深色、三種檢視）與操作影片（本機）", shots)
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
            g2 = json.loads((r2 / "docs" / "assets" / "graph.json").read_text(encoding="utf-8"))
            s2, b2, _ = T.serve(r2 / "docs")
            try:
                ctx, pg = open_graph(browser, b2, hash_="#focus=CH99-O01")
                st = pg.evaluate(STATE_JS)
                cross = pg.eval_on_selector_all(".kg-edge.is-cross", "es => es.length")
                chapters = pg.locator("[data-kg-chapter]").count()
                pg.click("[data-kg-view=atlas]")
                titles = pg.locator(".kg-atlas-title").all_text_contents()
                pg.click(".kg-tab[data-kg-view=focus]")
                pg.click(".kg-filters > summary")
                pg.locator('[data-kg-chapter="CH08"]').uncheck()
                pg.wait_for_timeout(400)
                after = pg.evaluate(STATE_JS)
                pg.click("[data-kg-view=atlas]")
                pills = pg.eval_on_selector_all(".kg-atlas .kg-pill", "ps => ps.map(p => p.getAttribute('data-id'))")
                text = pg.content()
                ctx.close()
            finally:
                s2.shutdown()
        ids = {n["id"] for n in g2["nodes"]}
        ok = ("CH99-O01" in ids and "CH99-O02" not in ids and "CH99" in ids and cross >= 2 and chapters == 2 and len(titles) == 2
              and "O01" in st["ids"] and "K-model-binding" in st["ids"]
              and all(i.startswith("CH99") for i in after["ids"]) and pills and all(i.startswith("CH99") for i in pills)
              and "測試單元二" not in text[text.index('id="kg"'):])
        return ok, (f"CH99 published：章節篩選 {chapters} 個、全覽章節 {titles}；以 CH99-O01 為中心：{sorted(st['ids'])}，跨章節關聯 {cross} 條；"
                    f"draft 的 CH99-O02 不在 graph.json 與頁面；只看 CH99 → 焦點 {after['ids']}、全覽 {pills}")
    R.check("KG-15", "多章節（虛構 CH99 fixture）：跨章節先修與相關關聯、章節篩選（焦點與全覽）、draft 單元不外洩", multi)
