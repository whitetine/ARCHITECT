"""Knowledge Graph（Phase 5.7）：由 Wiki 資料產生知識圖譜的資料、版面與非圖形替代清單。

資料來源（不另外維護節點清單）：
- wiki/chapters.yaml（章節、冊）與各章 curriculum（單元、先修）→ Chapter、Volume、Lesson 節點與 belongs-to／prerequisite 關聯
- 文章 front matter（kind、title、summary、prerequisites、related）→ Concept 節點、prerequisite／related 關聯
- 正文的站內連結（wikilib.compute_backlinks，即 wiki/_backlinks.json）→ backlink 關聯
只收錄「本次建置收錄」的文章（正式站＝已發布）與可見章節；未收錄的文章不產生節點，也不出現在任何關聯中。

建置時計算確定性的初始位置（無亂數）；瀏覽器以 d3-force 從這些位置開始模擬（Obsidian-inspired 改版），所以每次開啟的結果相同。
"""
from __future__ import annotations

import hashlib
import html
import math

SCHEMA_VERSION = 2
NODE_TYPES = ("chapter", "volume", "lesson", "concept")
EDGE_TYPES = ("prerequisite", "related", "belongs-to", "backlink")
NODE_LABEL = {"chapter": "章節", "volume": "冊", "lesson": "課程單元", "concept": "概念頁"}
EDGE_LABEL = {"prerequisite": "先修", "related": "相關", "belongs-to": "屬於", "backlink": "內文連結"}


def esc(s: object) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def build_data(curriculum: dict, stages: list[dict], included: dict, backlinks: dict, track_of, lesson_dir: str = "lessons") -> dict:
    """curriculum：已依可見章節過濾；stages：build.journey_stages(curriculum)；included：{id: Article}；
    backlinks：{目標: [來源]}；track_of(article) → track id。"""
    nodes: dict[str, dict] = {}
    edges: dict[tuple[str, str, str], dict] = {}
    chapters = {c["id"]: c for c in curriculum.get("chapters") or []}
    lesson_chapter = {l["id"]: l.get("chapter") for l in curriculum.get("lessons", [])}

    def add_edge(a: str, b: str, t: str):
        if a == b or a not in nodes or b not in nodes:
            return
        if t == "related" and (b, a, t) in edges:          # 相關是雙向的：只留一條，標示 mutual
            edges[(b, a, t)]["mutual"] = True
            return
        if (a, b, t) in edges:
            return
        cross = nodes[a]["chapter"] != nodes[b]["chapter"] and t != "belongs-to"
        edges[(a, b, t)] = {"from": a, "to": b, "type": t, **({"cross_chapter": True} if cross else {})}

    track_volume: dict[str, str] = {}
    for st in stages:
        cid = st.get("chapter") or "CH08"
        ch = chapters.get(cid, {"id": cid, "label": cid})
        if cid not in nodes:
            nodes[cid] = {"id": cid, "type": "chapter", "title": ch.get("title") or ch.get("label") or cid,
                          "label": ch.get("label") or cid, "summary": ch.get("title_note") or "",
                          "chapter": cid, "volume": None, "url": None}
        vid = f"vol-{st['anchor']}"
        nodes[vid] = {"id": vid, "type": "volume", "title": st["zh"], "label": f"第 {int(st['num'])} 冊", "summary": st.get("blurb") or "",
                      "chapter": cid, "volume": vid, "color": st.get("color"), "url": f"learn.html#stage-{st['anchor']}"}
        for t in st["tracks"]:
            track_volume[t] = vid
        add_edge(vid, cid, "belongs-to")
        for l in st["units"]:
            if l["id"] not in included:
                continue
            a = included[l["id"]]
            nodes[l["id"]] = {"id": l["id"], "type": "lesson", "title": str(a.meta.get("title")), "label": l["id"],
                              "summary": str(a.meta.get("summary") or ""), "chapter": cid, "volume": vid,
                              "color": st.get("color"), "url": f"{lesson_dir}/{l['id']}.html"}
            add_edge(l["id"], vid, "belongs-to")
    for aid in sorted(included):
        a = included[aid]
        if a.meta.get("kind") != "concept":
            continue
        vid = track_volume.get(track_of(a))
        if not vid:
            continue
        cid = nodes[vid]["chapter"]
        nodes[aid] = {"id": aid, "type": "concept", "title": str(a.meta.get("title")), "label": str(a.meta.get("title")),
                      "summary": str(a.meta.get("summary") or ""), "chapter": cid, "volume": vid,
                      "color": nodes[vid].get("color"), "url": f"{lesson_dir}/{aid}.html"}
        add_edge(aid, vid, "belongs-to")
    # 先修：curriculum 與 front matter（箭頭由先修指向後續）
    for l in curriculum.get("lessons", []):
        for p in l.get("prerequisites") or []:
            add_edge(str(p), l["id"], "prerequisite")
    for aid in sorted(included):
        a = included[aid]
        for p in a.meta.get("prerequisites") or []:
            add_edge(str(p), aid, "prerequisite")
        for r in a.meta.get("related") or []:
            add_edge(aid, str(r), "related")
    # 內文連結（backlinks）：來源文章的正文連到目標
    for target in sorted(backlinks):
        for src in sorted(backlinks[target]):
            if src in included:
                add_edge(src, target, "backlink")
    del lesson_chapter
    out_nodes = list(nodes.values())
    layout(out_nodes, list(edges.values()), tall=True)          # 直式（手機）版面 → tx, ty
    for n in out_nodes:
        n["tx"], n["ty"] = n.pop("x"), n.pop("y")
    layout(out_nodes, list(edges.values()))                     # 橫式版面 → x, y
    return {"schema_version": SCHEMA_VERSION, "generated_by": "scripts/build.py",
            "node_types": list(NODE_TYPES), "edge_types": list(EDGE_TYPES),
            "chapters": [{"id": c["id"], "label": c.get("label"), "title": c.get("title"), "title_note": c.get("title_note")}
                         for c in curriculum.get("chapters") or [] if c["id"] in nodes],
            "nodes": out_nodes, "edges": sorted(edges.values(), key=lambda e: (e["type"], e["from"], e["to"]))}


def _jitter(key: str) -> tuple[float, float]:
    h = hashlib.sha256(key.encode("utf-8")).digest()
    return (h[0] / 255 - 0.5) * 60, (h[1] / 255 - 0.5) * 60


def layout(nodes: list[dict], edges: list[dict], iterations: int = 260, tall: bool = False) -> None:
    """確定性的力導向配置：冊為錨點（橫式：每章一列；直式：每章一欄、冊由上而下），單元與概念受冊吸引、
    彼此排斥，先修與相關關聯為彈簧。"""
    chapters = sorted({n["chapter"] for n in nodes}, key=lambda c: next(i for i, n in enumerate(nodes) if n["chapter"] == c))
    vols = [n for n in nodes if n["type"] == "volume"]
    anchor: dict[str, tuple[float, float]] = {}
    for ci, cid in enumerate(chapters):
        cv = [v for v in vols if v["chapter"] == cid]
        width = max(1, len(cv) - 1) * 520
        for vi, v in enumerate(cv):
            anchor[v["id"]] = (ci * 900, vi * 560) if tall else (vi * 520 - width / 2, ci * 900)
        ch = next(n for n in nodes if n["id"] == cid)
        anchor[cid] = (0, ci * 900 - 420)
        ch["x"], ch["y"] = anchor[cid]
    for v in vols:
        v["x"], v["y"] = anchor[v["id"]]
    movable = [n for n in nodes if n["type"] in ("lesson", "concept")]
    by_vol: dict[str, list[dict]] = {}
    for n in movable:
        by_vol.setdefault(n["volume"], []).append(n)
    for vid, group in by_vol.items():
        ax, ay = anchor[vid]
        for i, n in enumerate(group):
            ang = 2 * math.pi * i / max(1, len(group)) + 0.3
            jx, jy = _jitter(n["id"])
            n["x"], n["y"] = ax + 170 * math.cos(ang) + jx, ay + 170 * math.sin(ang) + jy
    pos = {n["id"]: n for n in nodes}
    springs = [(e["from"], e["to"], 0.012 if e["type"] == "prerequisite" else 0.006)
               for e in edges if e["type"] in ("prerequisite", "related") and e["from"] in pos and e["to"] in pos]
    temp = 40.0
    for it in range(iterations):
        disp = {n["id"]: [0.0, 0.0] for n in movable}
        for i, a in enumerate(movable):
            for b in movable[i + 1:]:
                dx, dy = a["x"] - b["x"], a["y"] - b["y"]
                d2 = dx * dx + dy * dy + 0.01
                if d2 > 360000:
                    continue
                f = 5200.0 / d2
                disp[a["id"]][0] += dx * f
                disp[a["id"]][1] += dy * f
                disp[b["id"]][0] -= dx * f
                disp[b["id"]][1] -= dy * f
            ax, ay = anchor[a["volume"]]
            dx, dy = ax - a["x"], ay - a["y"]
            dist = math.hypot(dx, dy)
            if dist > 150:                                   # 冊的吸引：留在自己的冊附近
                disp[a["id"]][0] += dx * 0.05
                disp[a["id"]][1] += dy * 0.05
            elif dist < 130:                                 # 不壓在冊的標籤上
                disp[a["id"]][0] -= dx * 0.08
                disp[a["id"]][1] -= dy * 0.08
        for s, t, k in springs:
            a, b = pos[s], pos[t]
            dx, dy = b["x"] - a["x"], b["y"] - a["y"]
            for n, sign in ((a, 1), (b, -1)):
                if n["id"] in disp:
                    disp[n["id"]][0] += sign * dx * k
                    disp[n["id"]][1] += sign * dy * k
        for n in movable:
            dx, dy = disp[n["id"]]
            d = math.hypot(dx, dy)
            if d > 0:
                step = min(d, temp)
                n["x"] += dx / d * step
                n["y"] += dy / d * step
        temp = max(2.0, temp * 0.985)
    if not tall:                                             # 橫式：垂直方向拉開，讓水平的標籤有空間、畫面比例接近顯示區
        for n in movable:
            ay = anchor[n["volume"]][1]
            n["y"] = ay + (n["y"] - ay) * 1.8
    for cid in chapters:                                     # 章節放在該章所有節點的上方，避免壓在單元上
        members = [n for n in nodes if n["chapter"] == cid and n["type"] != "chapter"]
        ch = pos[cid]
        if members:
            vx = [n["x"] for n in members if n["type"] == "volume"]
            ch["x"] = sum(vx) / max(1, len(vx))
            ch["y"] = min(n["y"] for n in members) - 140
    for n in nodes:
        n["x"], n["y"] = round(n["x"], 1), round(n["y"], 1)


def relations_of(data: dict) -> dict[str, dict[str, list[str]]]:
    """每個節點的關聯，依顯示用的分組：先修（指向我的 prerequisite）、後續、相關、內文提到（我連出）、被提到、屬於、包含。"""
    rel: dict[str, dict[str, list[str]]] = {n["id"]: {} for n in data["nodes"]}

    def put(nid, key, other):
        rel[nid].setdefault(key, [])
        if other not in rel[nid][key]:
            rel[nid][key].append(other)

    for e in data["edges"]:
        a, b, t = e["from"], e["to"], e["type"]
        if t == "prerequisite":
            put(b, "prereq", a)
            put(a, "next", b)
        elif t == "related":
            put(a, "related", b)
            put(b, "related", a)
        elif t == "backlink":
            put(a, "links", b)
            put(b, "linked_by", a)
        elif t == "belongs-to":
            put(a, "parent", b)
            put(b, "children", a)
    return rel


REL_GROUPS = (("parent", "屬於"), ("prereq", "建議先學"), ("next", "學完可接著學"), ("related", "相關"),
              ("links", "內文提到"), ("linked_by", "被這些頁面提到"), ("children", "包含"))


def list_html(data: dict) -> str:
    """非圖形化的替代介面：依章節與冊列出每個節點及其關聯（無 JavaScript 也可用）。"""
    by_id = {n["id"]: n for n in data["nodes"]}
    rel = relations_of(data)

    def link(nid: str) -> str:
        n = by_id[nid]
        name = n["title"] if n["type"] != "volume" else f'{n["label"]}：{n["title"]}'
        if n["type"] == "chapter":
            name = f'{n["label"]}：{n["title"]}' if n["title"] != n["label"] else n["label"]
        return f'<a href="#kg-item-{esc(nid)}" data-kg-node="{esc(nid)}">{esc(name)}</a>'

    def item(n: dict) -> str:
        groups = []
        for key, label in REL_GROUPS:
            ids = rel[n["id"]].get(key) or []
            if key == "children" and n["type"] == "chapter":
                continue
            if ids:
                groups.append(f'<div><dt>{label}</dt><dd>{"、".join(link(i) for i in ids)}</dd></div>')
        title = (f'<a href="{esc(n["url"])}">{esc(n["title"])}</a>' if n["url"] and n["type"] in ("lesson", "concept")
                 else esc(n["title"]))
        kind = NODE_LABEL[n["type"]] + (f' {esc(n["label"])}' if n["type"] == "lesson" else "")
        return (f'<li id="kg-item-{esc(n["id"])}" data-node-type="{esc(n["type"])}"><p class="kg-li-head"><span class="kg-li-kind">{kind}</span>'
                f'{title}</p>' + (f'<dl class="kg-li-rel">{"".join(groups)}</dl>' if groups else "") + "</li>")

    parts = []
    for ch in [n for n in data["nodes"] if n["type"] == "chapter"]:
        head = f'{ch["label"]}：{ch["title"]}' if ch["title"] != ch["label"] else ch["label"]
        parts.append(f'<section class="kg-list-chapter" aria-labelledby="kg-list-{esc(ch["id"])}">'
                     f'<h3 id="kg-list-{esc(ch["id"])}">{esc(head)}</h3>'
                     + (f'<p class="kg-li-note">{esc(ch["summary"])}</p>' if ch["summary"] else ""))
        for v in [n for n in data["nodes"] if n["type"] == "volume" and n["chapter"] == ch["id"]]:
            members = [n for n in data["nodes"] if n["volume"] == v["id"] and n["type"] in ("lesson", "concept")]
            parts.append(f'<h4 id="kg-item-{esc(v["id"])}">{esc(v["label"])}：{esc(v["title"])}</h4>'
                         f'<ul class="kg-list-items">{"".join(item(n) for n in members)}</ul>')
        parts.append("</section>")
    return "".join(parts)


VIEWS = (("global", "全域圖譜", "全部頁面的知識網絡：滑過一頁會標出它的直接關聯；點一下看摘要，連按兩下進入局部圖譜。"),
         ("local", "局部圖譜", "以一頁為中心，只看它在 1～3 層內的關聯；深度在「設定」中調整。"),
         ("path", "學習路徑", "只看「建議先學」的先後順序：先備知識 → 目前這一頁 → 後續。"))
# 舊網址（Phase 5.7R）：#focus=ID → 局部圖譜、#atlas → 全域圖譜；由 graph.js 轉換
LEGACY_HASH = {"focus": "local", "atlas": "global"}


def pair_summary(data: dict) -> dict[str, int]:
    """把關聯以「節點對」合併後的數量（屬於以分群表達，不畫線）：網站畫線時一對節點只畫一條，原因全部列在詳細資訊中。"""
    pairs: dict[frozenset, set] = {}
    for e in data["edges"]:
        if e["type"] == "belongs-to":
            continue
        pairs.setdefault(frozenset((e["from"], e["to"])), set()).add(e["type"])
    return {"pairs": len(pairs), "edges": sum(1 for e in data["edges"] if e["type"] != "belongs-to")}


def _range(key: str, label: str, lo: float, hi: float, step: float, value: float, unit: str = "") -> str:
    return (f'<label class="kg-range"><span>{label}</span><input type="range" data-kg-set="{key}" min="{lo}" max="{hi}" step="{step}" value="{value}" '
            f'aria-describedby="kg-out-{key}"><output id="kg-out-{key}" data-kg-out="{key}">{value}{unit}</output></label>')


def page_body(data: dict, head_html: str) -> str:
    """graph.html 的主要內容（Obsidian-inspired 改版）：全域圖譜（預設）、局部圖譜、學習路徑＋文字版關聯清單（永遠輸出）。
    互動部分需要 JavaScript（graph.js＋本機的 d3-force）；關聯清單與「資料從哪裡來」不需要。"""
    total = len(data["nodes"])
    multi = len(data.get("chapters") or []) > 1
    ps = pair_summary(data)
    tabs = "".join(
        f'<button type="button" role="tab" class="kg-tab" id="kg-tab-{k}" data-kg-view="{k}" aria-controls="kg-stage" '
        f'aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{esc(label)}</button>'
        for i, (k, label, _) in enumerate(VIEWS))
    descs = "".join(f'<p class="kg-desc" data-kg-desc="{k}"{"" if i == 0 else " hidden"}>{esc(d)}</p>' for i, (k, _, d) in enumerate(VIEWS))
    rel_boxes = "".join(
        f'<label class="kg-check"><input type="checkbox" data-kg-rel value="{t}" checked>'
        f'<span class="kg-line kg-line-{t}" aria-hidden="true"></span><span>{EDGE_LABEL[t]}</span></label>'
        for t in ("prerequisite", "related", "backlink", "belongs-to"))
    type_boxes = "".join(
        f'<label class="kg-check"><input type="checkbox" data-kg-type value="{t}" checked>'
        f'<span class="kg-key kg-key-{t}" aria-hidden="true"></span><span>{NODE_LABEL[t]}</span></label>'
        for t in ("lesson", "concept", "volume", "chapter"))
    chapter_box = '<fieldset data-kg-filter="chapter"><legend>章節</legend></fieldset>' if multi else ""
    depth = "".join(f'<label class="kg-check"><input type="radio" name="kg-depth" data-kg-depth value="{d}"{" checked" if d == 1 else ""}><span>{d} 層</span></label>'
                    for d in (1, 2, 3))
    icon = ('<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round">{}</svg>')
    settings = "\n".join([
        '<div class="kg-settings" id="kg-settings" data-kg-settings hidden>',
        '<div class="kg-settings-head"><h2 class="kg-settings-title">圖譜設定</h2>'
        '<button type="button" class="kg-btn kg-btn-text" data-kg-act="defaults">還原預設</button></div>',
        f'<details class="kg-set" open><summary>篩選</summary><fieldset><legend>關聯種類</legend>{rel_boxes}</fieldset>'
        f'<fieldset><legend>節點分類</legend>{type_boxes}</fieldset>{chapter_box}</details>',
        f'<details class="kg-set"><summary>局部圖譜</summary><fieldset><legend>關聯深度</legend>{depth}</fieldset></details>',
        '<details class="kg-set"><summary>顯示</summary>'
        + _range("size", "節點大小", 0.6, 1.6, 0.1, 1) + _range("line", "線條粗細", 0.5, 2.5, 0.25, 1)
        + '<label class="kg-select"><span>標籤</span><select data-kg-set="labels"><option value="auto" selected>自動（依縮放與空間）</option>'
          '<option value="more">盡量顯示</option><option value="active">只在滑過或選取時</option></select></label>'
          '<label class="kg-check"><input type="checkbox" data-kg-set="arrows" checked><span>先修箭頭</span></label></details>',
        '<details class="kg-set"><summary>力</summary>'
        + _range("repel", "排斥力", 40, 500, 10, 220) + _range("distance", "連線距離", 30, 200, 5, 80) + '</details>',
        '</div>'])
    return "\n".join([
        '<main id="main" tabindex="-1" class="kg-page">',
        head_html,
        '<div class="container">',
        f'<section class="kg" id="kg" aria-label="知識圖譜（互動）" data-view="global" data-count="{total}" data-requires-js>',
        '<div class="kg-bar">',
        f'<div class="kg-tabs" role="tablist" aria-label="圖譜模式">{tabs}</div>',
        '<div class="kg-search"><label class="visually-hidden" for="kg-search">搜尋頁面</label>'
        '<svg class="icon kg-search-icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8">'
        '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>'
        '<input id="kg-search" type="search" autocomplete="off" placeholder="搜尋頁面，例如：封裝、M04" '
        'aria-describedby="kg-search-status" aria-controls="kg-results">'
        '<ul class="kg-results" id="kg-results" data-kg-results aria-label="搜尋結果" hidden></ul>'
        '<p class="kg-search-status visually-hidden" id="kg-search-status" data-kg-search-status role="status" aria-live="polite"></p></div>',
        '<div class="kg-bar-tools" role="group" aria-label="圖譜工具">'
        '<button type="button" class="kg-btn kg-btn-text" data-kg-act="settings" aria-expanded="false" aria-controls="kg-settings">'
        + icon.format('<circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/>')
        + '<span>設定</span></button>'
        '<span class="kg-zoom" data-kg-net-only><button type="button" class="kg-btn" data-kg-act="zoom-out" aria-label="縮小（快速鍵 -）">−</button>'
        '<button type="button" class="kg-btn" data-kg-act="zoom-in" aria-label="放大（快速鍵 +）">+</button>'
        '<button type="button" class="kg-btn kg-btn-text" data-kg-act="fit" aria-label="符合畫面（快速鍵 0）">符合畫面</button>'
        '<button type="button" class="kg-btn kg-btn-text" data-kg-act="reset" aria-label="重設版面與視角">重設</button></span>'
        '<button type="button" class="kg-btn kg-btn-icon" data-kg-act="max" aria-pressed="false" aria-label="最大化圖譜（Esc 還原）">'
        + icon.format('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>') + '</button>'
        '</div>',
        '</div>',
        descs,
        '<div class="kg-stage" id="kg-stage" role="tabpanel" aria-labelledby="kg-tab-global">',
        settings,
        '<div class="kg-main">',
        # 全域與局部圖譜：同一個 SVG（力導向）
        '<div class="kg-pane kg-net" data-kg-pane="net">',
        '<div class="kg-local-bar" data-kg-local-bar hidden><span>局部圖譜：</span><strong data-kg-local-name></strong>'
        '<span class="kg-local-depth" data-kg-local-depth></span>'
        '<button type="button" class="kg-btn kg-btn-text" data-kg-goto="global">回到全域圖譜</button></div>',
        '<div class="kg-canvas">'
        '<svg class="kg-svg" role="group" aria-label="知識網絡。以 Tab 進入後用方向鍵在頁面之間移動，Enter 選取並顯示摘要，再按一次 Enter 開啟文章；L 進入局部圖譜；Esc 取消選取。">'
        '<defs><marker id="kg-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        '<path d="M0 0 10 5 0 10Z" class="kg-arrow"/></marker>'
        '<marker id="kg-arrow-lit" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        '<path d="M0 0 10 5 0 10Z" class="kg-arrow-lit"/></marker></defs>'
        '<g class="kg-view"><g class="kg-edges"></g><g class="kg-nodes"></g></g></svg>'
        '<p class="kg-wheel-hint" data-kg-wheel-hint hidden>按住 Ctrl 再滾動滑鼠滾輪可以縮放（最大化時可直接縮放）</p></div>',
        '<p class="kg-legend"><span><span class="kg-key kg-key-lesson" aria-hidden="true"></span>課程單元</span>'
        '<span><span class="kg-key kg-key-concept" aria-hidden="true"></span>概念頁</span>'
        '<span><span class="kg-key kg-key-volume" aria-hidden="true"></span>冊</span>'
        '<span><span class="kg-key kg-key-chapter" aria-hidden="true"></span>章節</span>'
        '<span><span class="kg-line kg-line-prerequisite" aria-hidden="true"></span>建議先學（箭頭指向後續）</span>'
        '<span><span class="kg-line kg-line-related" aria-hidden="true"></span>相關</span>'
        '<span><span class="kg-line kg-line-backlink" aria-hidden="true"></span>只有內文連結</span>'
        '<span><span class="kg-line kg-line-belongs-to" aria-hidden="true"></span>屬於</span></p>',
        '</div>',
        # 學習路徑：HTML 欄位＋SVG 箭頭（方向性版面，不使用力導向）
        '<div class="kg-pane kg-path" data-kg-pane="path" hidden>'
        '<div class="kg-tools"><button type="button" class="kg-btn kg-btn-text" data-kg-act="whole" aria-pressed="false">顯示整章的路線</button></div>'
        '<div class="kg-cols-wrap"><div class="kg-cols" data-kg-cols data-arrows></div></div>'
        '<p class="kg-path-note" data-kg-path-note></p></div>',
        '</div>',
        '<aside class="kg-detail" data-kg-detail aria-label="選取的頁面" hidden></aside>',
        '</div>',
        f'<p class="kg-status" data-kg-status role="status" aria-live="polite">載入中（{total} 個節點）…</p>',
        '</section>',
        '<section class="section kg-list" id="kg-list" aria-labelledby="kg-list-title">',
        '<h2 id="kg-list-title">關聯清單（文字版）</h2>',
        '<p class="kg-list-lede">與上方圖譜相同的資料，依章節與冊列出每一頁的先修、相關與內文連結；可用鍵盤或螢幕閱讀器瀏覽。</p>',
        list_html(data),
        '</section>',
        '<section class="section kg-about" aria-labelledby="kg-about-title"><h2 id="kg-about-title">資料從哪裡來</h2><ul>'
        '<li>章節與冊來自章節設定；單元與「建議先學」來自各章的課程路線；相關與先修也來自每篇文章開頭的設定。</li>'
        '<li>「內文連結」是文章正文實際連到的其他頁面。</li>'
        f'<li>同一對頁面之間常同時有先修、相關與內文連結（{ps["edges"]} 條關聯只連接 {ps["pairs"]} 對頁面）；'
        '圖上每一對只畫一條線，依「建議先學 → 相關 → 內文連結」取最強的一種，其餘原因列在選取後的說明中。「屬於哪一冊」畫成最淡的細線。</li>'
        '<li>節點位置由瀏覽器中的力導向模擬計算（d3-force），只為了閱讀方便，不代表難度或重要性；節點大小依關聯數量有限度地放大。</li></ul></section>',
        '</div></main>',
    ])
