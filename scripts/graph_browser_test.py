"""Knowledge Graph 的瀏覽器測試（KG-*），由 feature_browser_test.py 呼叫。

Obsidian-inspired 改版（OG-D1～）把 Phase 5.7R 的「焦點／學習路徑／全覽」改為「全域圖譜／局部圖譜／學習路徑」，
並以 d3-force 做即時力導向。每一項測試保留原本的驗收意義，改動的原因寫在 reports/obsidian-graph-redesign.md §7。

- 正式站（docs/，只含已發布文章）：節點數、無外洩、一對頁面一條線、篩選、搜尋定位、選取與滑過高亮、拖曳與物理、縮放與平移、
  鍵盤、替代清單、名稱不重疊、效能、字級與對比、手機觸控、reduced-motion、入口、學習路徑、深層連結與設定、第三方檔案。
- 多章節：在暫存專案加入虛構的 CH99（tests/fixtures/chapter2）後建置正式站，檢查跨章節關聯與 draft 單元不外洩。
- 效能：以 page.route 換成 636 個節點的合成資料（只在測試中，不寫入任何網站）。
截圖與影片寫入 reports/evidence/obsidian-graph/after/（本機，不進 Git）。
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import site_browser_test as T  # noqa: E402

READY = ".kg.is-ready"
VENDOR = "vendor/d3-force-3.0.0.bundle.min.js"
STATE_JS = r"""
() => {
  const r = document.getElementById('kg');
  const nodes = [...document.querySelectorAll('.kg-nodes .kg-node')];
  const det = document.querySelector('[data-kg-detail]');
  return {
    view: r.getAttribute('data-view'), center: r.getAttribute('data-center'), selected: r.getAttribute('data-selected'),
    hover: r.getAttribute('data-hover'), shown: r.getAttribute('data-shown'), sim: r.getAttribute('data-sim'),
    ticks: +r.getAttribute('data-ticks'), labels: r.getAttribute('data-labels'),
    zoom: parseFloat(r.getAttribute('data-zoom')), layout: r.getAttribute('data-layout'),
    ids: nodes.map(n => n.getAttribute('data-id')),
    lit: nodes.filter(n => n.classList.contains('is-lit')).map(n => n.getAttribute('data-id')),
    active: r.classList.contains('has-active'),
    edges: [...document.querySelectorAll('.kg-edge')].map(e => [e.getAttribute('data-a'), e.getAttribute('data-b'), e.getAttribute('class')]),
    status: document.querySelector('[data-kg-status]').textContent,
    detailHidden: det.hidden, detail: det.textContent,
    groups: [...document.querySelectorAll('.kg-detail-rel dt')].map(d => d.textContent),
    focus: document.activeElement && document.activeElement.getAttribute('data-id'),
    hash: location.hash,
  };
}
"""
# 名稱互相重疊、名稱壓在其他節點圖形上、名稱超出畫布
OVERLAP_JS = r"""
() => {
  const vis = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && cs.display !== 'none' && cs.visibility !== 'hidden'; };
  const cv = document.querySelector('.kg-canvas').getBoundingClientRect();
  const labels = [...document.querySelectorAll('.kg-nodes .kg-label')].filter(vis).map(e => [e.closest('.kg-node'), e.getBoundingClientRect()]);
  const shapes = [...document.querySelectorAll('.kg-nodes .kg-shape')].filter(vis).map(e => [e.closest('.kg-node'), e.getBoundingClientRect()]);
  const hit = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
  // 浮在畫布上的面板（詳細資訊、設定）：名稱不得被它蓋住
  const panels = [...document.querySelectorAll('[data-kg-detail], [data-kg-settings]')].filter(p => !p.hidden && getComputedStyle(p).position === 'absolute').map(p => p.getBoundingClientRect());
  const faded = g => +getComputedStyle(g).opacity < 0.5;
  let overlaps = 0, onShapes = 0, outside = 0, underPanel = 0;
  for (let i = 0; i < labels.length; i++) for (let j = i + 1; j < labels.length; j++) if (hit(labels[i][1], labels[j][1])) overlaps++;
  labels.forEach(([g, a]) => {
    // 中心頁／滑過或選取中的頁面，名稱可以蓋在淡化（不透明度 0.2）的背景節點上；其他名稱一律不得壓在任何節點上
    const prio = g.classList.contains('is-center') || g.classList.contains('is-active');
    if (shapes.some(([h, b]) => h !== g && hit(a, b) && !(prio && faded(h)))) onShapes++;
    if (a.left < cv.left - 1 || a.right > cv.right + 1 || a.top < cv.top - 1 || a.bottom > cv.bottom + 1) outside++;
    if (panels.some(p => hit(a, p))) underPanel++; });
  const px = labels.length ? Math.min(...[...document.querySelectorAll('.kg-nodes .kg-label')].filter(vis).map(t => {
    const m = t.getScreenCTM(); return parseFloat(getComputedStyle(t).fontSize) * Math.hypot(m.a, m.b); })) : 0;
  return { labels: labels.length, overlaps, onShapes, outside, underPanel, px };
}
"""
CENTER_JS = """(id) => { const r = document.querySelector(`.kg-node[data-id="${id}"] .kg-shape`).getBoundingClientRect();
  return [r.x + r.width / 2, r.y + r.height / 2]; }"""
POS_JS = "(id) => document.querySelector(`.kg-node[data-id=\"${id}\"]`).getAttribute('transform')"
ALLPOS_JS = "() => Object.fromEntries([...document.querySelectorAll('.kg-nodes .kg-node')].map(n => [n.getAttribute('data-id'), n.getAttribute('transform')]))"
# 畫布中離所有節點最遠的空白點（用於點空白處、拖曳背景）
BLANK_JS = r"""
() => {
  const sv = document.querySelector('.kg-svg').getBoundingClientRect();
  const cv = document.querySelector('.kg-canvas').getBoundingClientRect();
  const pts = [...document.querySelectorAll('.kg-nodes .kg-node .kg-shape, .kg-nodes .kg-node:not(.is-label-off) .kg-label')].map(e => e.getBoundingClientRect());
  let best = null, bd = -1;
  const top = Math.max(sv.top, 0), bottom = Math.min(sv.bottom, innerHeight);
  for (let x = sv.left + 20; x < sv.right - 20; x += 17) for (let y = top + 20; y < bottom - 20; y += 17) {
    let d = Infinity;
    for (const r of pts) { const dx = Math.max(r.left - x, 0, x - r.right), dy = Math.max(r.top - y, 0, y - r.bottom); d = Math.min(d, Math.hypot(dx, dy)); }
    const el = document.elementFromPoint(x, y);
    if (d > bd && el && (el === document.querySelector('.kg-svg') || el.closest('.kg-edges'))) { bd = d; best = [x, y]; }
  }
  return best;
}
"""


def pairs_of(g: dict, nid: str, rels=("prerequisite", "related", "backlink")) -> dict[str, set]:
    """nid 的鄰居與原因（以節點對合併；改版後內文連結預設也顯示，OG-D4）。"""
    out: dict[str, set] = {}
    for e in g["edges"]:
        if e["type"] not in rels:
            continue
        if e["from"] == nid:
            out.setdefault(e["to"], set()).add(e["type"])
        elif e["to"] == nid:
            out.setdefault(e["from"], set()).add(e["type"])
    return out


def pair_keys(g: dict, rels=("prerequisite", "related", "backlink")) -> set:
    return {tuple(sorted((e["from"], e["to"]))) for e in g["edges"] if e["type"] in rels}


def strongest(g: dict) -> dict:
    """每對頁面在畫面上畫成哪一種線（先修 → 相關 → 內文連結）。"""
    rank = {"prerequisite": 0, "related": 1, "backlink": 2}
    out: dict = {}
    for e in g["edges"]:
        if e["type"] in rank:
            k = tuple(sorted((e["from"], e["to"])))
            if k not in out or rank[e["type"]] < rank[out[k]]:
                out[k] = e["type"]
    return out


def bfs(g: dict, start: str, depth: int, rels=("prerequisite", "related", "backlink")) -> set:
    adj: dict[str, set] = {}
    for a, b in pair_keys(g, rels):
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    seen, frontier = {start}, {start}
    for _ in range(depth):
        frontier = {y for x in frontier for y in adj.get(x, ())} - seen
        seen |= frontier
    return seen


def synthetic_graph(n_chapters=6, vols=5, per_vol=20) -> dict:
    """636 個節點、1680 條關聯的合成資料（只用於效能測試）。"""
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


def open_graph(browser, base, vp=(1440, 900), scheme="light", motion="reduce", touch=False, hash_="", query=""):
    """預設以 reduced-motion 開啟：模擬一次算完、鏡頭立即到位，測試不必等動畫（動畫另由 KG-05／09／18 測）。"""
    if touch:
        ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme=scheme, reduced_motion=motion,
                                  has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg._errors = []  # type: ignore[attr-defined]
        pg.on("pageerror", lambda e: pg._errors.append(str(e)))
    else:
        ctx, pg = T.new_page(browser, base, vp, scheme, motion)
    pg.goto(base + "graph.html" + query + hash_)
    pg.wait_for_selector(READY)
    if motion == "reduce":
        pg.wait_for_timeout(120)
    return ctx, pg


def wait_idle(pg, timeout=20000):
    """等模擬冷卻；冷卻時若鏡頭沒被動過，會以 380 ms 的動畫重新符合畫面，所以再等 450 ms。"""
    pg.wait_for_function("() => document.getElementById('kg').getAttribute('data-sim') === 'idle'", timeout=timeout)
    pg.wait_for_timeout(450)


def ctrl(pg, selector):
    """設定面板的控制項：展開面板與它所在的區塊（面板預設收合、區塊不全部展開）。"""
    if not pg.locator("[data-kg-settings]").is_visible():
        pg.click("[data-kg-act=settings]")
    pg.eval_on_selector(selector, "c => { const d = c.closest('details'); if (d) d.open = true; }")
    return pg.locator(selector)


def close_settings(pg):
    if pg.locator("[data-kg-settings]").is_visible():
        pg.click("[data-kg-act=settings]")


# 在頁面內計時：觸發操作到下一個影格（包含同步計算、樣式與版面），不含測試程式的往返
TIMED_CLICK_JS = """(sel) => new Promise(res => { const t = performance.now(); document.querySelector(sel).click();
  requestAnimationFrame(() => requestAnimationFrame(() => res(Math.round(performance.now() - t)))); })"""
TIMED_KEY_JS = """([sel, key]) => new Promise(res => { const t = performance.now();
  document.querySelector(sel).dispatchEvent(new KeyboardEvent('keydown', {key, bubbles: true}));
  requestAnimationFrame(() => requestAnimationFrame(() => res(Math.round(performance.now() - t)))); })"""


def to_bar(pg):
    pg.evaluate("() => document.querySelector('.kg-bar').scrollIntoView({block: 'start', behavior: 'instant'})")
    pg.wait_for_timeout(120)


def run_kg(browser, root: Path, media: Path | None, R: T.Runner):
    docs = root / "docs"
    srv, base, outside = T.serve(docs)
    g = json.loads((docs / "assets" / "graph.json").read_text(encoding="utf-8"))
    by = {n["id"]: n for n in g["nodes"]}
    published = {p.stem for p in (docs / "lessons").glob("*.html")}
    pages = [n["id"] for n in g["nodes"] if n["type"] in ("lesson", "concept")]
    belongs = [e for e in g["edges"] if e["type"] == "belongs-to"]
    kind_of = strongest(g)
    n_lines = len(pair_keys(g)) + len(belongs)
    try:
        def load():
            bad = []
            for vp in ((1440, 900), (390, 844)):
                ctx, pg = open_graph(browser, base, vp, motion="no-preference")
                wait_idle(pg)
                st = pg.evaluate(STATE_JS)
                count = int(pg.get_attribute("#kg", "data-count"))
                json_articles = {n["id"] for n in g["nodes"] if n["type"] in ("lesson", "concept")}
                if count != len(g["nodes"]):
                    bad.append(f"data-count {count} ≠ graph.json {len(g['nodes'])}")
                if json_articles != published:
                    bad.append(f"文章節點與正式站文章不一致：多 {sorted(json_articles - published)[:3]} 少 {sorted(published - json_articles)[:3]}")
                if st["view"] != "global" or set(st["ids"]) != set(by):
                    bad.append(f"{vp[0]}px 預設 {st['view']}，畫出 {len(st['ids'])} 個節點 ≠ {len(by)}")
                if len(st["edges"]) != n_lines:
                    bad.append(f"{vp[0]}px 畫出 {len(st['edges'])} 條線 ≠ {n_lines}（{len(pair_keys(g))} 對頁面＋{len(belongs)} 條「屬於」）")
                if not st["detailHidden"] or pg.locator("[data-kg-settings]").is_visible():
                    bad.append(f"{vp[0]}px 預設不應展開詳細資訊或設定面板")
                if pg._errors:
                    bad.append(f"console: {pg._errors[:2]}")
                ow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if ow > 1:
                    bad.append(f"{vp[0]}px 水平溢出 {ow}px")
                ctx.close()
            return not bad, (f"{len(g['nodes'])} 個節點（文章 {len(published)}）、{len(g['edges'])} 條關聯 → 預設全域圖譜畫出全部 {len(by)} 個節點、"
                             f"{n_lines} 條線（{len(pair_keys(g))} 對頁面各一條＋{len(belongs)} 條「屬於」）；詳細資訊與設定預設收合；模擬冷卻後停止；"
                             "桌面與手機無 console error、無溢出" if not bad else "；".join(bad))
        R.check("KG-01", "正式站載入：節點數等於 graph.json，文章節點＝正式站已發布文章；預設為全域力導向圖譜、畫出全部頁面；詳細資訊與設定收合；無 console error、無水平溢出", load)

        def filters():
            ctx, pg = open_graph(browser, base)
            settings_hidden = not pg.locator("[data-kg-settings]").is_visible()
            pg.click("[data-kg-act=settings]")
            expanded = pg.get_attribute("[data-kg-act=settings]", "aria-expanded")
            open_sections = pg.eval_on_selector_all("details.kg-set", "ds => ds.filter(d => d.open).length")
            n_sections = pg.locator("details.kg-set").count()
            s0 = pg.evaluate(STATE_JS)
            keys = [tuple(sorted((a, b))) for a, b, c in s0["edges"] if "belongs-to" not in c]
            one_per_pair = len(keys) == len(set(keys)) == len(pair_keys(g))
            kinds_ok = all(f"kg-edge-{kind_of[tuple(sorted((a, b)))]}" in c for a, b, c in s0["edges"] if "belongs-to" not in c)
            pre_dir = all(any(e["type"] == "prerequisite" and e["from"] == a and e["to"] == b for e in g["edges"])
                          for a, b, c in s0["edges"] if "kg-edge-prerequisite" in c)
            pre_marker = pg.eval_on_selector_all(".kg-edge-prerequisite", "es => es.length > 0 && es.every(e => e.getAttribute('marker-end'))")
            style = pg.evaluate("""() => Object.fromEntries(['prerequisite','related','backlink','belongs-to'].map(t => { const e = document.querySelector('.kg-edge-' + t);
                const s = getComputedStyle(e); return [t, [s.strokeDasharray, +s.opacity, parseFloat(s.strokeWidth)]]; }))""")
            dash_ok = (style["prerequisite"][0] == "none" and style["related"][0] not in ("none", style["backlink"][0]) and style["backlink"][0] != "none")
            faint_ok = style["belongs-to"][1] < style["backlink"][1] < style["related"][1] <= style["prerequisite"][1] <= 0.7
            thin_ok = max(v[2] for v in style.values()) <= 1.01
            ctrl(pg, '[data-kg-rel][value="backlink"]').uncheck()
            s1 = pg.evaluate(STATE_JS)
            want1 = len(pair_keys(g, ("prerequisite", "related"))) + len(belongs)
            pg.locator('[data-kg-rel][value="related"]').uncheck()
            pg.locator('[data-kg-rel][value="belongs-to"]').uncheck()
            s2 = pg.evaluate(STATE_JS)
            only_pre = all("kg-edge-prerequisite" in c for _, _, c in s2["edges"]) and len(s2["edges"]) == len(pair_keys(g, ("prerequisite",)))
            pg.locator('[data-kg-type][value="concept"]').uncheck()
            s3 = pg.evaluate(STATE_JS)
            no_concepts = not any(by[i]["type"] == "concept" for i in s3["ids"]) and len(s3["ids"]) == sum(1 for n in g["nodes"] if n["type"] != "concept")
            chapter_boxes = pg.locator("[data-kg-chapter]").count()
            pg.click("[data-kg-act=defaults]")
            s4 = pg.evaluate(STATE_JS)
            ctx.close()
            n_ch = len(g["chapters"])
            ok = (settings_hidden and expanded == "true" and open_sections < n_sections and one_per_pair and kinds_ok and pre_dir and pre_marker
                  and dash_ok and faint_ok and thin_ok and len(s1["edges"]) == want1 and set(s1["ids"]) == set(by) and only_pre and no_concepts
                  and chapter_boxes == (n_ch if n_ch > 1 else 0) and len(s4["edges"]) == n_lines and len(s4["ids"]) == len(by))
            return ok, (f"設定面板預設收合、按「設定」展開（{open_sections}/{n_sections} 個區塊預設展開）；{len(keys)} 對頁面各一條線 {one_per_pair}，"
                        f"線型取最強關聯 {kinds_ok}、先修箭頭方向正確 {pre_dir and pre_marker}；線型／透明度／粗細 {style}；"
                        f"關閉內文連結 → {len(s1['edges'])} 條（應為 {want1}，節點不減少）；只留先修 {only_pre}；隱藏概念頁 {no_concepts}；"
                        f"章節篩選 {chapter_boxes} 個（只在多章節出現）；還原預設 → {len(s4['edges'])} 條")
        R.check("KG-02", "篩選與合併：一對頁面只畫一條線（取最強關聯，graph.json 不刪減）、先修有方向箭頭、次要關聯較淡較細；關聯類型與頁面類型篩選；設定面板預設收合、不全部展開；章節篩選只在多章節出現", filters)

        def search():
            ctx, pg = open_graph(browser, base)
            to_bar(pg)
            pg.fill("#kg-search", "封裝")
            st_text = pg.locator("[data-kg-search-status]").text_content()
            results = pg.locator("[data-kg-results] [data-kg-select]").all_text_contents()
            first = pg.locator("[data-kg-results] [data-kg-select]").first.get_attribute("data-kg-select")
            pg.press("#kg-search", "Enter")
            st = pg.evaluate(STATE_JS)
            x, y = pg.evaluate(CENTER_JS, first)
            sv = pg.locator(".kg-svg").bounding_box()
            # 桌面版的詳細資訊浮在畫布右側：「中央」是指沒被面板蓋住的區域的中央
            free_right = pg.evaluate("""() => { const d = document.querySelector('[data-kg-detail]'), c = document.querySelector('.kg-canvas').getBoundingClientRect();
                if (d.hidden || getComputedStyle(d).position !== 'absolute') return c.right; return d.getBoundingClientRect().left - 4; }""")
            centred = abs(x - (sv["x"] + free_right) / 2) < 40 and abs(y - (sv["y"] + sv["height"] / 2)) < 40
            lit_ok = st["active"] and first in st["lit"] and len(st["lit"]) > 1
            pg.fill("#kg-search", "zzzz不存在")
            none_text = pg.locator("[data-kg-search-status]").text_content()
            pg.fill("#kg-search", "M04")
            m04 = pg.locator("[data-kg-results] [data-kg-select]").first.get_attribute("data-kg-select")
            pg.click("[data-kg-act=deselect]")
            pg.click(".kg-tab[data-kg-view=local]")
            pg.fill("#kg-search", "Routing")
            pg.press("#kg-search", "Enter")
            sl = pg.evaluate(STATE_JS)
            local_ok = sl["view"] == "local" and sl["selected"] == "K-routing" and "K-routing" in sl["ids"]
            pg.click(".kg-tab[data-kg-view=path]")
            pg.fill("#kg-search", "Model Binding")
            pg.press("#kg-search", "Enter")
            path_center = pg.locator(".kg-col.is-center-col .kg-pill").get_attribute("data-id")
            ctx.close()
            ok = (any("封裝與抽象" in r for r in results) and st["selected"] == first and not st["detailHidden"] and by[first]["title"] in st["detail"]
                  and centred and lit_ok and "沒有符合" in none_text and m04 == "M04" and local_ok and path_center == "K-model-binding")
            return ok, (f"「封裝」：{st_text}，{results[:4]}；Enter → 選取 {st['selected']}、移到畫面中央（避開詳細資訊）{centred}、標出 {len(st['lit']) - 1} 個直接關聯、"
                        f"顯示摘要；無結果「{none_text}」；M04 → {m04}；局部圖譜中搜尋 Routing → {sl['view']}／{sl['selected']}；學習路徑中搜尋 → {path_center}")
        R.check("KG-03", "搜尋：中文與單元編號都能找到；Enter 在圖上定位第一筆（移到中央、高亮、顯示摘要）；無結果有文字提示；局部圖譜與學習路徑中也能定位", search)

        def select():
            ctx, pg = open_graph(browser, base)
            to_bar(pg)
            x, y = pg.evaluate(CENTER_JS, "O03")
            pg.mouse.move(x, y)
            sh = pg.evaluate(STATE_JS)
            want_lit = {"O03"} | set(pairs_of(g, "O03")) | {e["to"] for e in belongs if e["from"] == "O03"} | {e["from"] for e in belongs if e["to"] == "O03"}
            dim = pg.evaluate("""() => { const n = [...document.querySelectorAll('.kg-nodes .kg-node')].find(n => !n.classList.contains('is-lit'));
                return n ? +getComputedStyle(n).opacity : null; }""")
            hover_ok = sh["hover"] == "O03" and sh["active"] and set(sh["lit"]) == want_lit and sh["detailHidden"] and dim is not None and dim < 0.5
            bx, by_ = pg.evaluate(BLANK_JS)
            pg.mouse.move(bx, by_)
            pg.wait_for_timeout(60)
            out = pg.evaluate(STATE_JS)
            restored = out["hover"] == "" and not out["active"]
            pg.mouse.click(x, y)
            ss = pg.evaluate(STATE_JS)
            reasons = pg.locator(".kg-chip-why").count()
            bx, by_ = pg.evaluate(BLANK_JS)          # 詳細資訊已展開：重新找一個不在面板上的空白點
            pg.mouse.move(bx, by_)
            pg.wait_for_timeout(60)
            kept = pg.evaluate(STATE_JS)["active"]
            pg.mouse.click(bx, by_)
            sd = pg.evaluate(STATE_JS)
            x, y = pg.evaluate(CENTER_JS, "O03")
            pg.mouse.dblclick(x, y)
            sl = pg.evaluate(STATE_JS)
            pg.goto(base + "graph.html#global=O03")
            pg.wait_for_selector(READY)
            href = pg.locator(".kg-detail a.btn").get_attribute("href")
            pg.locator(".kg-detail a.btn").click()
            pg.wait_for_load_state()
            arrived = pg.url.endswith("lessons/O03.html") and "封裝與抽象" in pg.title()
            ctx.close()
            ok = (hover_ok and restored and ss["selected"] == "O03" and not ss["detailHidden"] and "#global=O03" in ss["hash"]
                  and any("建議先學" in d for d in ss["groups"]) and any("相關" in d for d in ss["groups"]) and reasons > 0 and kept
                  and sd["selected"] == "" and sd["detailHidden"] and not sd["active"]
                  and sl["view"] == "local" and sl["center"] == "O03" and set(sl["ids"]) == bfs(g, "O03", 1) and arrived)
            return ok, (f"滑過 O03：標出自己與 {len(sh['lit']) - 1} 個直接關聯（應為 {len(want_lit) - 1}）、其他節點淡化到 {dim}、詳細資訊不展開；移開恢復 {restored}；"
                        f"點選 → 詳細資訊 {ss['groups']}、原因標籤 {reasons} 個、網址 {ss['hash']}；選取中移開滑鼠仍保持高亮 {kept}；點空白處取消選取 {sd['detailHidden']}；"
                        f"連按兩下 → {sl['view']}／{sl['center']}（{len(sl['ids'])} 個節點＝一層 BFS）；前往文章 {href} → 到達 {arrived}")
        R.check("KG-04", "滑過與選取：滑過一頁標出它與直接關聯、其餘淡化，移開恢復；點選顯示摘要、分組關聯與原因；點空白取消；連按兩下進入局部圖譜；可前往文章", select)

        def zoom_pan_drag():
            ctx, pg = open_graph(browser, base, motion="no-preference")
            wait_idle(pg)
            to_bar(pg)
            z0 = pg.evaluate(STATE_JS)["zoom"]
            box = pg.locator(".kg-svg").bounding_box()
            y0 = pg.evaluate("() => scrollY")
            pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + 60)
            pg.mouse.wheel(0, 300)
            y1, last = y0, None
            for _ in range(20):
                pg.wait_for_timeout(100)
                y1 = pg.evaluate("() => scrollY")
                if y1 == last:
                    break
                last = y1
            z_plain = pg.evaluate(STATE_JS)["zoom"]
            hint = pg.locator("[data-kg-wheel-hint]").is_visible()
            to_bar(pg)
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
            pg.click("[data-kg-act=fit]")
            pg.wait_for_timeout(500)
            zf = pg.evaluate(STATE_JS)["zoom"]
            view0 = pg.get_attribute(".kg-view", "transform")
            bx, by_ = pg.evaluate(BLANK_JS)
            pg.mouse.move(bx, by_)
            pg.mouse.down()
            pg.mouse.move(bx + 90, by_ + 50, steps=6)
            pg.mouse.up()
            view1 = pg.get_attribute(".kg-view", "transform")
            panned = view1 != view0 and pg.evaluate(STATE_JS)["selected"] == ""
            pg.click("[data-kg-act=fit]")
            pg.wait_for_timeout(500)
            # 拖曳節點：被拖的節點跟著指標，相鄰節點經由連結力一起移動；放開後模擬冷卻並停止
            nid = "M04"
            nb = sorted(pairs_of(g, nid))[0]
            before = pg.evaluate(ALLPOS_JS)
            x, y = pg.evaluate(CENTER_JS, nid)
            pg.mouse.move(x, y)
            pg.mouse.down()
            pg.mouse.move(x + 60, y + 45, steps=8)
            running = pg.evaluate(STATE_JS)["sim"]
            nx, ny = pg.evaluate(CENTER_JS, nid)
            follows = abs(nx - (x + 60)) < 3 and abs(ny - (y + 45)) < 3
            pg.wait_for_timeout(500)
            pg.mouse.up()
            wait_idle(pg)
            after = pg.evaluate(ALLPOS_JS)
            moved = [i for i in before if before[i] != after[i]]
            t_idle = pg.evaluate(STATE_JS)["ticks"]
            pg.wait_for_timeout(1000)
            t_later = pg.evaluate(STATE_JS)["ticks"]
            still = pg.evaluate(ALLPOS_JS) == after
            sel_after = pg.evaluate(STATE_JS)["selected"]
            for _ in range(16):
                pg.click("[data-kg-act=zoom-out]")
            zmin = pg.evaluate(STATE_JS)["zoom"]
            m = pg.evaluate(OVERLAP_JS)
            pg.click("[data-kg-act=reset]")
            wait_idle(pg)
            zr = pg.evaluate(STATE_JS)["zoom"]
            ctx.close()
            ok = (y1 > y0 + 100 and abs(z_plain - z0) < 1e-3 and hint and z1 > z0 * 1.3 and z2 < z1 and z3 > z2 and abs(zf - z0) < 0.05
                  and panned and running == "running" and follows and nid in moved and nb in moved and len(moved) > 5
                  and t_idle == t_later and still and sel_after == "" and (m["labels"] == 0 or m["px"] >= 13.99) and zr > zmin)
            return ok, (f"一般滾輪：頁面捲動 {y0}→{y1}、縮放不變 {z_plain}、提示 {hint}；Ctrl＋滾輪 {z0}→{z1}；按鈕 −/+ {z2}/{z3}；符合畫面 → {zf}；"
                        f"拖曳空白處平移 {panned}；拖曳 M04：模擬 {running}、節點跟著指標 {follows}、放開後 {len(moved)} 個節點經由物理移動（含鄰居 {nb} {nb in moved}），"
                        f"冷卻後 ticks 不再增加 {t_idle}={t_later}、位置不變 {still}、拖曳不會選取 {sel_after == ''}；縮到最小 {zmin} 時名稱 {round(m['px'], 1)}px（顯示 {m['labels']} 個）；重設 → {zr}")
        R.check("KG-05", "拖曳、縮放與平移：一般滾輪捲動頁面（無滾輪陷阱並提示）、Ctrl＋滾輪與按鈕縮放、符合畫面；拖曳空白處平移；拖曳節點時鄰居隨物理移動、放開後冷卻停止；縮到最小名稱仍 ≥ 14px；重設重新排列", zoom_pan_drag)

        def keyboard():
            ctx, pg = open_graph(browser, base)
            pg.focus("#kg-search")
            ok_focus = False
            for _ in range(20):
                pg.keyboard.press("Tab")
                if pg.evaluate("() => !!document.activeElement.closest('.kg-node')"):
                    ok_focus = True
                    break
            first = pg.evaluate(STATE_JS)["focus"]
            seq = [first]
            for k in ("ArrowLeft", "ArrowDown", "ArrowRight", "ArrowUp"):
                pg.keyboard.press(k)
                seq.append(pg.evaluate(STATE_JS)["focus"])
            pick = next((x for x in reversed(seq) if x and by[x]["type"] in ("lesson", "concept")), first)
            pg.locator(f'.kg-node[data-id="{pick}"]').focus()
            pg.keyboard.press("Enter")
            s1 = pg.evaluate(STATE_JS)
            z0 = s1["zoom"]
            pg.keyboard.press("+")
            z1 = pg.evaluate(STATE_JS)["zoom"]
            pg.keyboard.press("0")
            z2 = pg.evaluate(STATE_JS)["zoom"]
            pg.keyboard.press("l")
            s2 = pg.evaluate(STATE_JS)
            other = next(i for i in s2["ids"] if i != pick and by[i]["type"] in ("lesson", "concept"))
            pg.locator(f'.kg-node[data-id="{other}"]').focus()
            pg.keyboard.press("L")
            s3 = pg.evaluate(STATE_JS)
            pg.keyboard.press("Escape")
            s4 = pg.evaluate(STATE_JS)
            pg.locator(".kg-tab[aria-selected=true]").focus()
            pg.keyboard.press("ArrowRight")
            view = pg.evaluate(STATE_JS)["view"]
            pg.keyboard.press("ArrowLeft")
            pg.keyboard.press("ArrowLeft")
            view2 = pg.evaluate(STATE_JS)["view"]
            pg.locator(f'.kg-node[data-id="{pick}"]').focus()
            pg.keyboard.press("Enter")
            pg.keyboard.press("Enter")
            try:
                pg.wait_for_url(f"**/lessons/{pick}.html", timeout=5000)
            except Exception:  # noqa: BLE001
                pass
            arrived = pg.url.endswith(f"lessons/{pick}.html")
            ctx.close()
            ok = (ok_focus and first and len(set(x for x in seq if x)) >= 3 and s1["selected"] == pick and not s1["detailHidden"]
                  and z1 > z0 and z2 < z1 and s2["view"] == "local" and s2["center"] == pick and s3["center"] == other
                  and s4["center"] == pick and s4["focus"] == pick and view == "path" and view2 == "global" and arrived)
            return ok, (f"Tab 進入圖譜，焦點在 {first}；方向鍵 {seq}；Enter → 選取 {s1['selected']}；+ {z0}→{z1}、0 → {z2}；L → 局部 {s2['center']}；"
                        f"在局部中 L → {s3['center']}；Esc 回到 {s4['center']}（焦點 {s4['focus']}）；分頁方向鍵 → {view} → {view2}；已選取時 Enter 開啟文章 {arrived}")
        R.check("KG-06", "鍵盤：Tab 進入、方向鍵在節點間移動、Enter 選取、再按 Enter 開啟文章、L 進入局部圖譜、Esc 回到上一個中心、+／-／0 縮放、分頁方向鍵切換", keyboard)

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
            bad, checked, rows = [], 0, []

            def chk(pg, tag):
                nonlocal checked
                pg.wait_for_timeout(100)   # 名稱在下一個影格重新排列；剛縮放時 Chromium 回報的 SVG 文字矩陣會晚一個影格更新
                m = pg.evaluate(OVERLAP_JS)
                checked += 1
                if m["overlaps"] or m["onShapes"] or m["outside"] or m["underPanel"] or (m["labels"] and m["px"] < 13.99):
                    bad.append(f"{tag}：重疊 {m['overlaps']}、壓在圖形上 {m['onShapes']}、超出畫布 {m['outside']}、被面板蓋住 {m['underPanel']}、{round(m['px'], 1)}px")
                return m
            for vp in ((1440, 900), (390, 844)):
                ctx, pg = open_graph(browser, base, vp)
                to_bar(pg)
                m0 = chk(pg, f"{vp[0]} 全域")
                for _ in range(2):   # 手機版隱藏 −／＋ 按鈕（改用雙指縮放），這裡直接觸發同一個動作
                    pg.evaluate("() => document.querySelector('[data-kg-act=zoom-in]').click()")
                m1 = chk(pg, f"{vp[0]} 全域放大")
                pg.click("[data-kg-act=fit]")
                for nid in ("M04", "K-model-binding", "O01"):
                    x, y = pg.evaluate(CENTER_JS, nid)
                    pg.mouse.move(x, y)
                    chk(pg, f"{vp[0]} 滑過 {nid}")
                ctrl(pg, "[data-kg-set=labels]").select_option("more")
                close_settings(pg)
                m2 = chk(pg, f"{vp[0]} 顯示更多名稱")
                rows.append(f"{vp[0]}px 全域 {m0['labels']}／放大 {m1['labels']}／「更多」{m2['labels']} 個名稱")
                ctx.close()
            for vp, depths in (((1440, 900), (1, 3)), ((390, 844), (1,))):
                ctx, pg = open_graph(browser, base, vp)
                for d in depths:
                    for nid in pages:
                        pg.goto(base + f"graph.html?d={d}&c={nid}#local={nid}")
                        pg.wait_for_selector(READY)
                        pg.wait_for_timeout(150)     # 第一次 ResizeObserver 會重新符合畫面，名稱在下一個影格重新排列
                        if d != 1:
                            ctrl(pg, f'[data-kg-depth][value="{d}"]').check()
                            close_settings(pg)
                        m = chk(pg, f"{vp[0]} 局部 {nid} 深度 {d}")
                        if pg.evaluate(STATE_JS)["center"] != nid:
                            bad.append(f"{nid} 不是中心")
                        lab_center = pg.locator(f'.kg-node[data-id="{nid}"]').evaluate("n => !n.classList.contains('is-label-off')")
                        if not lab_center:
                            bad.append(f"{vp[0]} 局部 {nid} 深度 {d}：中心頁名稱被隱藏")
                        del m
                if pg._errors:
                    bad.append(f"console {pg._errors[:2]}")
                ctx.close()
            return not bad, (f"{checked} 個畫面（全域預設／放大／滑過／更多名稱 × 桌面與手機；局部圖譜 {len(pages)} 個中心 × 桌面深度 1、3 與手機深度 1）："
                             f"名稱重疊 0、壓在其他圖形上 0（中心頁名稱可蓋在淡化的背景節點上）、超出畫布 0、被面板蓋住 0、名稱 ≥ 14px、中心頁名稱一律顯示；{'；'.join(rows)}" if not bad else "；".join(bad[:6]))
        R.check("KG-08", "資訊密度：名稱依縮放、選取與碰撞漸進顯示，所有狀態（全域、放大、滑過、更多名稱；每一頁的局部圖譜深度 1／3；桌面與手機）名稱不重疊、不壓在節點上、不超出畫布、不被面板蓋住、不縮小；局部圖譜的中心頁一定有名稱", density)

        def perf():
            big = synthetic_graph()
            ctx, pg = T.new_page(browser, base)
            pg.add_init_script("""window.__lt = []; try { new PerformanceObserver(l => l.getEntries().forEach(e => window.__lt.push(e.duration)))
                .observe({type: 'longtask', buffered: true}); } catch (e) {}
                window.__frames = []; (function f(t) { if (!window.__frames) return; window.__frames.push(t); requestAnimationFrame(f); })(performance.now());""")
            pg.route("**/assets/graph.json", lambda route: route.fulfill(status=200, content_type="application/json",
                                                                         body=json.dumps(big, ensure_ascii=False)))
            cdp = ctx.new_cdp_session(pg)
            cdp.send("Performance.enable")
            t0 = time.time()
            pg.goto(base + "graph.html")
            pg.wait_for_selector(READY)
            ready_ms = round((time.time() - t0) * 1000)
            render_ms = int(pg.get_attribute("#kg", "data-render-ms"))
            wait_idle(pg, 40000)
            settle_ms = int(pg.get_attribute("#kg", "data-settle-ms"))
            ticks = int(pg.get_attribute("#kg", "data-ticks"))
            frames = pg.evaluate("() => window.__frames.slice()")
            gaps = sorted(b - a for a, b in zip(frames, frames[1:]))
            p50 = round(statistics.median(gaps), 1)
            p95 = round(gaps[int(len(gaps) * 0.95)], 1)
            longtasks = pg.evaluate("() => window.__lt.slice()")
            # 冷卻後：2 秒內不應再計算（ticks 不變、CPU 時間接近 0）
            pg.evaluate("() => { window.__frames = null; }")
            m0 = {m["name"]: m["value"] for m in cdp.send("Performance.getMetrics")["metrics"]}
            t_a = int(pg.get_attribute("#kg", "data-ticks"))
            pg.wait_for_timeout(2000)
            m1 = {m["name"]: m["value"] for m in cdp.send("Performance.getMetrics")["metrics"]}
            t_b = int(pg.get_attribute("#kg", "data-ticks"))
            idle_cpu = round((m1["TaskDuration"] - m0["TaskDuration"]) * 1000)
            t2 = time.time()
            pg.fill("#kg-search", "節點 3-2-1")
            search_ms = round((time.time() - t2) * 1000)
            locate_ms = pg.evaluate(TIMED_CLICK_JS, "[data-kg-results] [data-kg-select]")
            pg.wait_for_timeout(500)   # 等定位的鏡頭動畫（380 ms）結束；動畫期間無頭瀏覽器以軟體繪製整張 636 節點的 SVG，會拖慢下一個影格
            local_ms = pg.evaluate(TIMED_KEY_JS, [".kg-node.is-selected", "l"])
            wait_idle(pg)
            path_ms = pg.evaluate(TIMED_CLICK_JS, ".kg-tab[data-kg-view=path]")
            global_ms = pg.evaluate(TIMED_CLICK_JS, ".kg-tab[data-kg-view=global]")
            wait_idle(pg, 40000)
            # 拖曳一個節點時的影格間隔（636 個節點同時模擬）
            pg.evaluate("() => { window.__frames = []; (function f(t) { if (window.__frames) { window.__frames.push(t); requestAnimationFrame(f); } })(performance.now()); }")
            to_bar(pg)
            x, y = pg.evaluate(CENTER_JS, "CHX2-v2")
            pg.mouse.move(x, y)
            pg.mouse.down()
            for i in range(30):
                pg.mouse.move(x + i * 3, y + i * 2)
                pg.wait_for_timeout(16)
            pg.mouse.up()
            dframes = pg.evaluate("() => window.__frames.slice()")
            pg.evaluate("() => { window.__frames = null; }")
            dg = sorted(b - a for a, b in zip(dframes, dframes[1:]))
            drag_p95 = round(dg[int(len(dg) * 0.95)], 1) if dg else None
            shown = pg.get_attribute("#kg", "data-shown")
            errs = list(pg._errors)
            ctx.close()
            ok = (render_ms < 1500 and ready_ms < 3000 and settle_ms < 15000 and search_ms < 1000 and locate_ms < 1000 and local_ms < 1000
                  and path_ms < 1000 and global_ms < 1500 and t_a == t_b and idle_cpu < 150 and not errs and shown.startswith(f"{len(big['nodes'])}/"))
            res = {"nodes": len(big["nodes"]), "edges": len(big["edges"]), "ready_ms": ready_ms, "render_ms": render_ms, "settle_ms": settle_ms, "ticks": ticks,
                   "frame_p50_ms": p50, "frame_p95_ms": p95, "longtasks": len(longtasks), "longtask_max_ms": round(max(longtasks), 1) if longtasks else 0,
                   "idle_cpu_ms_2s": idle_cpu, "idle_ticks_delta": t_b - t_a, "search_ms": search_ms, "locate_ms": locate_ms, "local_ms": local_ms,
                   "path_ms": path_ms, "global_ms": global_ms, "drag_frame_p95_ms": drag_p95}
            (ROOT / "reports" / "evidence").mkdir(parents=True, exist_ok=True)
            (ROOT / "reports" / "evidence" / "kg-perf-latest.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return ok, (f"{len(big['nodes'])} 個節點、{len(big['edges'])} 條關聯：可操作 {ready_ms} ms（初次繪製 {render_ms} ms）、模擬 {ticks} 步 {settle_ms} ms 後停止；"
                        f"模擬期間影格間隔 p50 {p50} ms／p95 {p95} ms、長任務 {len(longtasks)} 個（最長 {res['longtask_max_ms']} ms）；"
                        f"冷卻後 2 秒 CPU {idle_cpu} ms、ticks 增加 {t_b - t_a}；搜尋 {search_ms} ms、定位 {locate_ms} ms、局部圖譜 {local_ms} ms、"
                        f"學習路徑 {path_ms} ms、回到全域 {global_ms} ms；拖曳時影格 p95 {drag_p95} ms" + (f"；錯誤 {errs[:2]}" if errs else ""))
        R.check("KG-09", "大量節點效能：636 個節點的合成資料（只在測試中）1.5 秒內繪製、模擬自動停止、冷卻後不再耗用 CPU；搜尋、定位、切換模式流暢；記錄影格與長任務", perf)

        def fonts_contrast():
            rows, bad = [], []
            for vname, vp in (("desktop", (1440, 900)), ("mobile", (390, 844))):
                for scheme in ("light", "dark"):
                    ctx, pg = open_graph(browser, base, vp, scheme)
                    for state in ("global", "selected", "local-2", "settings", "path"):
                        if state == "selected":
                            pg.locator("#kg-search").fill("M04")
                            pg.press("#kg-search", "Enter")
                        elif state == "local-2":
                            pg.keyboard.press("l")
                            ctrl(pg, '[data-kg-depth][value="2"]').check()
                            close_settings(pg)
                        elif state == "settings":
                            pg.click("[data-kg-act=settings]")
                            pg.eval_on_selector_all("details.kg-set", "ds => ds.forEach(d => d.open = true)")
                        elif state == "path":
                            close_settings(pg)
                            pg.click("[data-kg-view=path]")
                        pg.wait_for_timeout(120)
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
        R.check("KG-10", "字級與對比：桌面／手機 × 淺色／深色 × 全域／選取／局部深度 2／設定面板／學習路徑，渲染字級 ≥ 10px、圖譜文字 ≥ 12px、對比達 WCAG AA", fonts_contrast)

        def mobile():
            ctx, pg = open_graph(browser, base, (390, 844), touch=True)
            st = pg.evaluate(STATE_JS)
            sizes = pg.evaluate("""() => [...document.querySelectorAll('.kg-tab, .kg-bar .kg-btn, #kg-search')].filter(b => b.getClientRects().length && getComputedStyle(b).display !== 'none').map(b => {
                const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })""")
            hit = pg.evaluate("() => { const r = document.querySelector('.kg-nodes .kg-node .kg-hit').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }")
            touch_action = pg.evaluate("() => getComputedStyle(document.querySelector('.kg-svg')).touchAction")
            pg.locator(".kg-canvas").scroll_into_view_if_needed()
            # 單指在空白處上下滑：頁面捲動，不被圖譜攔截
            bx, by_ = pg.evaluate(BLANK_JS)
            cdp = ctx.new_cdp_session(pg)
            y0 = pg.evaluate("() => scrollY")
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": bx, "y": by_}]})
            for i in range(1, 9):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": bx, "y": by_ - i * 25}]})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            pg.wait_for_timeout(500)
            y1 = pg.evaluate("() => scrollY")
            view_same = pg.evaluate(STATE_JS)["zoom"] == st["zoom"]
            pg.locator(".kg-canvas").scroll_into_view_if_needed()
            nid = next(i for i in ("M04", "M03", "O03") if pg.locator(f'.kg-node[data-id="{i}"]:not(.is-label-off)').count())
            lab = pg.locator(f'.kg-node[data-id="{nid}"] .kg-label').bounding_box()
            pg.touchscreen.tap(lab["x"] + lab["width"] * 0.7, lab["y"] + lab["height"] / 2)   # 點名稱（不是圖形）
            sel = pg.evaluate(STATE_JS)["selected"]
            detail_below = pg.evaluate("() => document.querySelector('.kg-detail').getBoundingClientRect().top >= document.querySelector('.kg-canvas').getBoundingClientRect().bottom - 1")
            x, y = pg.evaluate(CENTER_JS, nid)
            pg.touchscreen.tap(x, y)
            pg.wait_for_timeout(120)
            pg.touchscreen.tap(x, y)
            sl = pg.evaluate(STATE_JS)
            pg.locator("[data-kg-act=max]").tap()
            pg.wait_for_timeout(400)
            mx = pg.evaluate("() => { const r = document.querySelector('.kg-canvas').getBoundingClientRect(); return [document.getElementById('kg').classList.contains('is-max'), Math.round(r.height), getComputedStyle(document.documentElement).overflow]; }")
            pg.locator("[data-kg-act=max]").tap()
            ow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            ctx.close()
            ok = (st["layout"] == "tall" and all(w >= 44 and h >= 44 for w, h in sizes) and hit[0] >= 44 and "pan" in touch_action
                  and y1 > y0 + 60 and view_same and sel == nid and detail_below and sl["view"] == "local" and sl["center"] == nid
                  and mx[0] and mx[1] > 844 * 0.6 and mx[2] == "hidden" and ow <= 1)
            return ok, (f"直式版面 {st['layout']}；控制項尺寸 {sizes}；節點點擊範圍 {hit}；touch-action {touch_action}；單指在空白處滑動 → 頁面捲動 {y0}→{y1}、圖不縮放 {view_same}；"
                        f"點名稱 → 選取 {sel}、詳細資訊在圖下方 {detail_below}；點兩下 → {sl['view']}／{sl['center']}；最大化 {mx}；溢出 {ow}px")
        R.check("KG-11", "手機（390×844、觸控）：直式版面、控制項與節點點擊範圍 ≥ 44px、單指在空白處捲動頁面不被攔截、點名稱即選取、點兩下進入局部圖譜、詳細資訊在圖下方、可最大化、無水平溢出", mobile)

        def motion_offline():
            ctx, pg = T.new_page(browser, base, motion="reduce")
            reqs = []
            pg.on("request", lambda r: reqs.append(r.url))
            pg.goto(base + "graph.html")
            pg.wait_for_selector(READY)
            sim_at_ready = pg.evaluate(STATE_JS)["sim"]
            p0 = pg.evaluate(ALLPOS_JS)
            pg.wait_for_timeout(800)
            p1 = pg.evaluate(ALLPOS_JS)
            pg.locator("#kg-search").fill("M04")
            pg.press("#kg-search", "Enter")
            z_now = pg.evaluate(STATE_JS)["zoom"]
            p2 = pg.evaluate(ALLPOS_JS)
            pg.wait_for_timeout(500)
            z_later = pg.evaluate(STATE_JS)["zoom"]
            p3 = pg.evaluate(ALLPOS_JS)
            dur = pg.evaluate("() => getComputedStyle(document.querySelector('.kg-node')).transitionDuration")
            foreign = [u for u in reqs if not u.startswith(base)]
            vendor = any(u.endswith("assets/" + VENDOR) for u in reqs)
            ctx.close()
            short = all(float(x.rstrip("ms").rstrip("s") or 0) <= 0.01 for x in dur.split(", "))
            ok = sim_at_ready == "idle" and p0 == p1 and p2 == p3 and z_now == z_later and short and vendor and not foreign and not outside
            return ok, (f"reduced-motion：載入時模擬已一次算完（{sim_at_ready}）、0.8 秒內節點不自行移動 {p0 == p1}；搜尋定位立即完成（縮放 {z_now}={z_later}、節點不動 {p2 == p3}）；"
                        f"轉場 {dur}；{len(reqs)} 個請求都在本站（d3-force 由本站 assets/{VENDOR} 提供 {vendor}；無 Azure、無 CDN）"
                        if not foreign else f"外部請求 {foreign[:3]}")
        R.check("KG-12", "prefers-reduced-motion：模擬一次算完、沒有自動移動與鏡頭動畫；只讀取本站的靜態檔（d3-force 隨網站提供，不呼叫 API、不使用外部 CDN）", motion_offline)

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
            chain = set()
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
            shown = {i for _, ids in cols for i in ids}
            arrows = pg.eval_on_selector_all(".kg-cols .kg-overlay path.kg-ov", "ps => ps.length")
            note = pg.locator("[data-kg-path-note]").text_content()
            net_hidden = not pg.locator("[data-kg-pane=net]").is_visible()
            pg.click("[data-kg-act=whole]")
            pg.wait_for_timeout(200)
            whole_cols = pg.locator(".kg-col").count()
            whole_pages = pg.locator(".kg-col .kg-pill").count()
            ctx.close()
            n_pages = sum(1 for n in g["nodes"] if n["type"] in ("lesson", "concept") and n["chapter"] == by["M04"]["chapter"])
            ok = (st["view"] == "path" and set(colmap.get("建議先學", [])) == pre and set(colmap.get("學完可接著學", [])) == nxt
                  and colmap.get("目前這一頁") == ["M04"] and shown == chain | {"M04"} and arrows > 0 and "不代表先後順序" in note
                  and net_hidden and whole_cols > 2 and whole_pages == n_pages)
            return ok, (f"M04：建議先學 {colmap.get('建議先學')}、學完可接著學 {colmap.get('學完可接著學')}、欄位 {[t for t, _ in cols]}；"
                        f"路徑中的 {len(shown)} 頁＝先修鏈 {len(chain) + 1} 頁（不含只是「相關」的頁面）、箭頭 {arrows} 條；"
                        f"說明「{note[:28]}…」；力導向圖隱藏 {net_hidden}；整章路線 {whole_cols} 個階段、{whole_pages} 頁（應為 {n_pages}）")
        R.check("KG-16", "學習路徑：只用「建議先學」關聯分欄（先備 → 目前 → 後續），相關不當成先修，有方向箭頭與資料限制說明；可顯示整章路線", path_view)

        def deep_links():
            bad, notes = [], []
            ctx, pg = open_graph(browser, base)
            for h_, view, center, selected, rewritten in (
                    ("#global", "global", "", "", "#global"),
                    ("#global=M04", "global", "", "M04", "#global=M04"),
                    ("#local=M04", "local", "M04", "M04", "#local=M04"),
                    ("#path=M04", "path", "M04", "", "#path=M04"),
                    ("#focus=O03", "local", "O03", "O03", "#local=O03"),        # Phase 5.7R 舊網址
                    ("#atlas", "global", "", "", "#global")):
                pg.goto(base + f"graph.html?h={h_[1:]}{h_}")
                pg.wait_for_selector(READY)
                s = pg.evaluate(STATE_JS)
                sel_ok = (s["selected"] == selected) if view != "path" else True
                if s["view"] != view or (view != "global" and s["center"] != center) or not sel_ok or s["hash"] != rewritten:
                    bad.append(f"{h_} → {s['view']}／{s['center']}／{s['selected']}／{s['hash']}")
                notes.append(f"{h_}→{s['hash']}")
            # 局部圖譜深度：節點集合＝Python 依 graph.json 計算的 BFS，且隨深度單調增加
            pg.goto(base + "graph.html?d#local=M04")
            pg.wait_for_selector(READY)
            sizes = []
            for d in (1, 2, 3):
                ctrl(pg, f'[data-kg-depth][value="{d}"]').check()
                s = pg.evaluate(STATE_JS)
                want = bfs(g, "M04", d)
                sizes.append(len(s["ids"]))
                if set(s["ids"]) != want:
                    bad.append(f"深度 {d}：{len(s['ids'])} 個 ≠ BFS {len(want)}")
            bar = pg.locator("[data-kg-local-bar]").text_content()
            # 力：斥力與連結距離改變排列範圍
            ctrl(pg, '[data-kg-depth][value="1"]').check()
            close_settings(pg)
            pg.click(".kg-tab[data-kg-view=global]")
            spread = "() => { const xs = [...document.querySelectorAll('.kg-nodes .kg-node')].map(n => n.getAttribute('transform').match(/[-\\d.]+/g).map(Number)); const cx = xs.reduce((a, b) => a + b[0], 0) / xs.length, cy = xs.reduce((a, b) => a + b[1], 0) / xs.length; return xs.reduce((a, b) => a + Math.hypot(b[0] - cx, b[1] - cy), 0) / xs.length; }"
            sp0 = pg.evaluate(spread)
            ctrl(pg, "[data-kg-set=repel]").fill("500")
            ctrl(pg, "[data-kg-set=distance]").fill("160")
            sp1 = pg.evaluate(spread)
            out = pg.locator('[data-kg-out="repel"]').text_content()
            ctrl(pg, "[data-kg-set=arrows]").uncheck()
            arrows_off = pg.eval_on_selector_all(".kg-edge[marker-end]", "es => es.length")
            ctrl(pg, "[data-kg-set=line]").fill("2")
            line_w = pg.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.kg-edge-prerequisite')).strokeWidth)")
            ctrl(pg, "[data-kg-set=size]").fill("1.5")
            r_big = pg.evaluate("() => +document.querySelector('.kg-node[data-id=O02] .kg-shape').getAttribute('r')")
            pg.click("[data-kg-act=defaults]")
            sp2 = pg.evaluate(spread)
            r_def = pg.evaluate("() => +document.querySelector('.kg-node[data-id=O02] .kg-shape').getAttribute('r')")
            arrows_back = pg.eval_on_selector_all(".kg-edge[marker-end]", "es => es.length")
            close_settings(pg)
            # 最大化與 Esc
            pg.click("[data-kg-act=max]")
            pg.wait_for_timeout(400)
            mx = pg.evaluate("() => [document.getElementById('kg').classList.contains('is-max'), Math.round(document.querySelector('.kg-canvas').getBoundingClientRect().height), innerHeight, getComputedStyle(document.documentElement).overflow]")
            box = pg.locator(".kg-svg").bounding_box()
            z0 = pg.evaluate(STATE_JS)["zoom"]
            pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            pg.mouse.wheel(0, -200)
            z1 = pg.evaluate(STATE_JS)["zoom"]
            pg.locator(".kg-tab[aria-selected=true]").focus()
            pg.keyboard.press("Escape")
            un = pg.evaluate("() => document.getElementById('kg').classList.contains('is-max')")
            # 章節節點：名稱附上 title_note（IL-D5）
            note_want = g["chapters"][0].get("title_note") or ""
            ch = g["chapters"][0]["id"]
            pg.goto(base + f"graph.html?n#global={ch}")
            pg.wait_for_selector(READY)
            note_shown = pg.locator(".kg-detail-sum").text_content() if note_want else ""
            ctx.close()
            ok = (not bad and sizes == sorted(sizes) and sizes[0] < sizes[2] and "深度 3" in bar and sp1 > sp0 * 1.2 and out == "500"
                  and arrows_off == 0 and line_w > 1.5 and r_big > r_def * 1.2 and abs(sp2 - sp0) < sp0 * 0.1 and arrows_back > 0
                  and mx[0] and mx[1] > mx[2] * 0.6 and mx[3] == "hidden" and z1 > z0 and not un and note_shown == note_want)
            return ok, (f"深層連結 {notes}；局部深度 1/2/3 → {sizes} 個節點（＝BFS、單調增加）、資訊列「{bar.strip()}」；斥力 500＋距離 160 → 平均半徑 {round(sp0)}→{round(sp1)}；"
                        f"關閉箭頭 {arrows_off}、線條 2 倍 {line_w}px、節點 1.5 倍 {round(r_def, 1)}→{round(r_big, 1)}px；還原預設 → 半徑 {round(sp2)}、箭頭 {arrows_back}；"
                        f"最大化 {mx}、最大化時滾輪直接縮放 {z0}→{z1}、Esc 還原 {not un}；章節附註「{note_shown}」" if ok else "；".join(bad) + f"；sizes {sizes} bar {bar!r} spread {sp0:.0f}->{sp1:.0f}->{sp2:.0f} out {out} arrows {arrows_off}/{arrows_back} line {line_w} r {r_def}->{r_big} max {mx} zoom {z0}->{z1} un {un} note {note_shown!r}")
        R.check("KG-17", "三種模式與深層連結：#global／#local／#path 直接開啟，舊網址 #focus／#atlas 轉到局部／全域；局部深度＝BFS；設定（斥力、距離、箭頭、線條、節點大小、還原預設）實際改變圖面；最大化與 Esc；章名附註可見", deep_links)

        def physics():
            vendor = docs / "assets" / VENDOR
            manifest = json.loads((root / "templates" / "assets" / "vendor" / "third-party.json").read_text(encoding="utf-8"))
            sha = hashlib.sha256(vendor.read_bytes()).hexdigest()
            want_sha = manifest["bundle"]["sha256"]
            lic = (docs / "assets" / "vendor" / "LICENSE-d3.txt").exists()
            pos = []
            for _ in range(2):
                ctx, pg = open_graph(browser, base)
                api = pg.evaluate("() => ['forceSimulation','forceLink','forceManyBody','forceCenter','forceCollide','forceX','forceY'].every(k => typeof d3[k] === 'function')")
                pos.append(pg.evaluate(ALLPOS_JS))
                ctx.close()
            ctx, pg = open_graph(browser, base, motion="no-preference")
            running = pg.evaluate(STATE_JS)["sim"]
            wait_idle(pg)
            ticks = pg.evaluate(STATE_JS)["ticks"]
            a = pg.evaluate(ALLPOS_JS)
            pg.wait_for_timeout(1500)
            b = pg.evaluate(ALLPOS_JS)
            t2 = pg.evaluate(STATE_JS)["ticks"]
            settle = pg.get_attribute("#kg", "data-settle-ms")
            ctx.close()
            ok = sha == want_sha and lic and api and pos[0] == pos[1] and running == "running" and a == b and ticks == t2 and ticks > 50
            return ok, (f"assets/{VENDOR} sha256 {sha[:16]}… ＝ third-party.json {sha == want_sha}、授權檔 {lic}；d3-force API {api}；"
                        f"同一資料兩次排列完全相同 {pos[0] == pos[1]}；載入時模擬 {running} → {ticks} 步、{settle} ms 後停止，之後 1.5 秒位置與步數不變 {a == b and ticks == t2}")
        R.check("KG-18", "力導向物理：d3-force 檔案與授權紀錄一致；排列可重現；模擬在載入時執行、冷卻後自動停止且不再移動", physics)

        if media is not None:
            def shots():
                media.mkdir(parents=True, exist_ok=True)
                out = []

                def snap(name, vp, scheme, h_="", act=None):
                    ctx, pg = open_graph(browser, base, vp, scheme, motion="no-preference", hash_=h_)
                    wait_idle(pg)
                    to_bar(pg)
                    if act:
                        act(pg)
                    pg.wait_for_timeout(250)
                    pg.screenshot(path=str(media / f"{name}.png"), full_page=False)
                    out.append(name)
                    ctx.close()

                def hover(nid):
                    def f(pg):
                        x, y = pg.evaluate(CENTER_JS, nid)
                        pg.mouse.move(x, y)
                    return f

                def settings(pg):
                    pg.click("[data-kg-act=settings]")
                snap("kg-desktop-light-global", (1440, 900), "light")
                snap("kg-desktop-dark-global", (1440, 900), "dark")
                snap("kg-desktop-light-hover", (1440, 900), "light", act=hover("M04"))
                snap("kg-desktop-dark-selected", (1440, 900), "dark", "#global=K-model-binding")
                snap("kg-desktop-light-local", (1440, 900), "light", "#local=M04")
                snap("kg-desktop-light-path", (1440, 900), "light", "#path=M04")
                snap("kg-desktop-light-settings", (1440, 900), "light", act=settings)
                snap("kg-mobile-light-global", (390, 844), "light")
                snap("kg-mobile-dark-local", (390, 844), "dark", "#local=O03")
                for clip, script in (("drag", "drag"), ("hover", "hover"), ("modes", "modes"), ("search", "search")):
                    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=str(media),
                                              record_video_size={"width": 1440, "height": 900})
                    pg = ctx.new_page()
                    pg.goto(base + "graph.html")
                    pg.wait_for_selector(READY)
                    to_bar(pg)
                    pg.wait_for_timeout(3500 if script == "drag" else 1500)
                    if script == "drag":
                        for nid, dx, dy in (("M04", 160, 90), ("O01", -140, -60), ("K-model-binding", 120, -110)):
                            x, y = pg.evaluate(CENTER_JS, nid)
                            pg.mouse.move(x, y)
                            pg.mouse.down()
                            for i in range(1, 31):
                                pg.mouse.move(x + dx * i / 30, y + dy * i / 30)
                                pg.wait_for_timeout(30)
                            pg.mouse.up()
                            pg.wait_for_timeout(1800)
                    elif script == "hover":
                        for nid in ("M04", "O03", "K-model-binding", "W01", "M02"):
                            x, y = pg.evaluate(CENTER_JS, nid)
                            pg.mouse.move(x, y, steps=12)
                            pg.wait_for_timeout(1100)
                        bx, by_ = pg.evaluate(BLANK_JS)
                        pg.mouse.move(bx, by_, steps=10)
                        pg.wait_for_timeout(900)
                    elif script == "modes":
                        x, y = pg.evaluate(CENTER_JS, "M03")
                        pg.mouse.click(x, y)
                        pg.wait_for_timeout(1200)
                        pg.mouse.dblclick(x, y)
                        pg.wait_for_timeout(3500)
                        ctrl(pg, '[data-kg-depth][value="2"]').check()
                        pg.wait_for_timeout(2500)
                        close_settings(pg)
                        pg.click(".kg-tab[data-kg-view=path]")
                        pg.wait_for_timeout(2200)
                        pg.click(".kg-tab[data-kg-view=global]")
                        pg.wait_for_timeout(3500)
                    else:
                        pg.locator("#kg-search").press_sequentially("Model Binding", delay=90)
                        pg.wait_for_timeout(900)
                        pg.press("#kg-search", "Enter")
                        pg.wait_for_timeout(2000)
                        pg.locator("#kg-search").fill("")
                        pg.locator("#kg-search").press_sequentially("封裝", delay=120)
                        pg.wait_for_timeout(900)
                        pg.locator("[data-kg-results] [data-kg-select]").first.click()
                        pg.wait_for_timeout(1500)
                        pg.locator(".kg-detail [data-kg-goto^='local:']").click()
                        pg.wait_for_timeout(3000)
                    video = pg.video
                    ctx.close()
                    dest = media / f"kg-{clip}.webm"
                    if dest.exists():
                        dest.unlink()
                    Path(video.path()).rename(dest)
                    out.append(dest.name)
                return True, "、".join(out)
            R.check("KG-14", "截圖（桌面／手機、淺色／深色、全域／滑過／選取／局部／學習路徑／設定）與操作影片（拖曳、滑過、切換模式、搜尋定位；本機）", shots)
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
                ctx, pg = open_graph(browser, b2, hash_="#local=CH99-O01")
                st = pg.evaluate(STATE_JS)
                cross = pg.eval_on_selector_all(".kg-edge.is-cross", "es => es.length")
                chapters = pg.locator("[data-kg-chapter]").count()
                pg.click(".kg-tab[data-kg-view=global]")
                all_ids = pg.evaluate(STATE_JS)["ids"]
                ctrl(pg, '[data-kg-chapter="CH08"]').uncheck()
                after = pg.evaluate(STATE_JS)
                pg.click(".kg-tab[data-kg-view=local]")
                after_local = pg.evaluate(STATE_JS)
                text = pg.content()
                errs = list(pg._errors)
                ctx.close()
            finally:
                s2.shutdown()
        ids = {n["id"] for n in g2["nodes"]}
        ch_of = {n["id"]: n["chapter"] for n in g2["nodes"]}
        ok = ("CH99-O01" in ids and "CH99-O02" not in ids and "CH99" in ids and cross >= 2 and chapters == 2
              and "O01" in st["ids"] and "K-model-binding" in st["ids"] and set(all_ids) == ids
              and set(after["ids"]) == {i for i in ids if ch_of[i] == "CH99"}
              and after_local["ids"] and all(ch_of[i] == "CH99" for i in after_local["ids"]) and not errs
              and "測試單元二" not in text[text.index('id="kg"'):])
        return ok, (f"CH99 published：章節篩選 {chapters} 個；局部 CH99-O01：{sorted(st['ids'])}，跨章節關聯 {cross} 條；全域畫出 {len(all_ids)} 個節點（＝graph.json）；"
                    f"draft 的 CH99-O02 不在 graph.json 與頁面；只看 CH99 → 全域 {after['ids']}、局部 {after_local['ids']}")
    R.check("KG-15", "多章節（虛構 CH99 fixture）：跨章節先修與相關關聯、章節篩選（全域與局部）、draft 單元不外洩", multi)
