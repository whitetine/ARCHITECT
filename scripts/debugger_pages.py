"""Visual Debugger 頁面的 HTML（Phase 5.5）：由 scripts/build.py 呼叫。

頁面伺服端只輸出「不會變的部分」：程式碼（含語法高亮與行號）、面板骨架、文字版全部步驟（無 JavaScript 時的替代內容）。
每一步的狀態以 JSON 嵌在頁面中（<script type="application/json">），assets/debugger.js 只負責顯示第 n 步；
不使用 eval、不執行任何程式碼，也不連線任何 API。
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiments as EX  # noqa: E402
import highlight as H  # noqa: E402

LAB_DIR = "lab"
CHECK_KIND_LABEL = {"compiled": "建置", "output": "執行輸出", "log": "執行紀錄", "test": "測試"}

ICONS = {
    "reset": '<path d="M4 4v6h6" /><path d="M5.5 15a7 7 0 1 0 1.2-7.3L4 10" />',
    "back": '<path d="M15 5 8 12l7 7" />',
    "next": '<path d="m9 5 7 7-7 7" />',
    "play": '<path d="M8 5v14l11-7Z" />',
    "pause": '<path d="M8 5v14M16 5v14" />',
}


def esc(s: object) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def icon(name: str) -> str:
    return (f'<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def site_experiments(paths, included_ids: set[str], visible_chapters: set[str] | None) -> list[dict]:
    """本次建置要輸出的實驗：章節可見，且至少一篇對應文章收錄於本次建置；文章連結只保留收錄的文章。"""
    exps, errors = EX.load_experiments(paths)
    if errors:
        raise EX.ExperimentError("; ".join(f"{f}: {m}" for f, m in errors))
    out = []
    for e in exps:
        if visible_chapters is not None and e["chapter"] not in visible_chapters:
            continue
        links = [a for a in e["articles"] if a in included_ids]
        if not links:
            continue
        out.append({**e, "links": links})
    return out


def experiments_for_article(exps: list[dict], aid: str) -> list[dict]:
    return [e for e in exps if aid in e["links"]]


def verification_html(e: dict) -> str:
    """驗證狀態（必須讓直接進入的讀者看得到，AGENTS §9）：一行摘要，細節可展開。"""
    v = e["verification"]
    ok = v["status"] == "verified"
    badge = ('<span class="vd-verified"><span aria-hidden="true">✔</span>已驗證</span>' if ok else
             '<span class="vd-unverified"><span aria-hidden="true">⚠</span>尚未驗證</span>')
    text = ("程式碼取自已建置的範例專案，步驟與實際執行紀錄一致" if ok else
            "步驟與實際執行結果的比對沒有全部通過，請勿當作正確的執行過程")
    rows = "".join(f'<li><span class="vd-check-kind">{esc(CHECK_KIND_LABEL.get(c["kind"], c["kind"]))}</span>'
                   f'<span>{"✔" if c["ok"] else "✖"} {esc(c["detail"])}</span></li>' for c in v["checks"])
    return (f'<details class="vd-checks vd-status"><summary>{badge}<span class="vd-meta-text">{text}'
            f'<span class="vd-meta-more">（驗證細節 {len(v["checks"])} 項）</span></span></summary><ul>{rows}</ul></details>')


def code_html(e: dict) -> str:
    multi = len(e["code"]) > 1
    tabs = ""
    if multi:
        tabs = ('<div class="vd-tabs" role="tablist" aria-label="程式碼檔案">'
                + "".join(f'<button type="button" role="tab" id="vd-tab-{esc(c["id"])}" aria-controls="vd-code-{esc(c["id"])}" '
                          f'aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}" data-code="{esc(c["id"])}">'
                          f'{esc(c["label"])}</button>' for i, c in enumerate(e["code"]))
                + "</div>")
    panes = []
    for i, c in enumerate(e["code"]):
        lines = H.highlight_lines(c["lang"], "\n".join(c["lines"]))
        body = "".join(f'<span class="line" data-line="{n}">{ln}</span>' for n, ln in enumerate(lines, 1))
        role = f' role="tabpanel" aria-labelledby="vd-tab-{esc(c["id"])}"' if multi else ""
        hidden = " hidden" if multi and i else ""
        status = "已驗證" if c["compiled"] else "未建置驗證"
        panes.append(f'<figure class="code has-lines vd-code" id="vd-code-{esc(c["id"])}" data-code="{esc(c["id"])}"{role}{hidden}>'
                     f'<figcaption class="vd-code-head"><span class="code-lang">{esc(H.language_label(c["lang"]))}</span>'
                     f'<span class="code-file">{esc(c["label"])}</span>'
                     f'<span class="code-status code-status-{"verified" if c["compiled"] else "synced-unverified"}">'
                     f'<span aria-hidden="true">{"✔" if c["compiled"] else "⚠"}</span>{status}</span></figcaption>'
                     f'<pre tabindex="0" aria-label="{esc(c["label"])} 原始碼"><code class="language-{esc(H.language_key(c["lang"]))}">{body}</code></pre>'
                     f'<p class="vd-code-src">範例檔 <code>{esc(c["src"])}</code></p></figure>')
    return tabs + "".join(panes)


def transcript_html(e: dict) -> str:
    parts = ['<details class="vd-transcript" id="vd-transcript" open data-transcript>',
             '<summary>文字版：全部步驟</summary>']
    for sc in e["scenarios"]:
        if len(e["scenarios"]) > 1:
            parts.append(f'<h3>{esc(sc["title"])}</h3>')
        parts.append('<ol>' + "".join(f'<li>{esc(s["explain"])}</li>' for s in sc["steps"]) + '</ol>')
    parts.append("</details>")
    return "".join(parts)


def page_data(e: dict) -> str:
    """嵌入頁面的資料：程式碼行已在 HTML 中，不重複；JSON 中的 </ 轉義，避免提前結束 script。"""
    data = {
        "id": e["id"], "panels": e["panels"], "view": e["view"],
        "stages": dict(EX.STAGE_LABEL), "sources": dict(EX.BIND_SOURCE_LABEL),
        "code": [{"id": c["id"], "label": c["label"], "lines": len(c["lines"])} for c in e["code"]],
        "scenarios": e["scenarios"],
    }
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def _panel(p: str, title: str | None = None, sub: str = "", cls: str = "") -> str:
    """一個資料面板：data-panel 標示它顯示哪一種狀態；內容由 debugger.js 依步驟填入。"""
    t = title or EX.PANEL_LABEL[p]
    return (f'<section class="vd-panel {cls}" data-panel="{esc(p)}" aria-labelledby="vd-p-{esc(p)}">'
            f'<h3 class="vd-panel-title" id="vd-p-{esc(p)}">{esc(t)}'
            + (f'<span class="vd-panel-sub">{esc(sub)}</span>' if sub else "")
            + '</h3><div class="vd-panel-body" data-panel-body></div></section>')


STAGE_SHAPE = {"browser": "window", "routing": "diamond", "controller": "triangle", "service": "hex", "data": "square", "view": "circle"}
STAGE_HINT = {"browser": "送出請求、顯示回應", "routing": "網址 → Controller、Action", "controller": "接收請求、決定回應",
              "service": "本範例的設計", "data": "Model 與資料存取", "view": "Razor 產生 HTML"}


def used_stages(e: dict) -> list[str]:
    used = set()
    for sc in e["scenarios"]:
        for s in sc["steps"]:
            used.update(x for x in (s.get("stage"), s.get("from")) if x)
    return [st for st in EX.STAGES if st in used]


def view_html(e: dict) -> str:
    """依實驗類型輸出主要視覺化的骨架（Phase 5.5R）：不是所有實驗共用同一組面板。"""
    panels, view = e["panels"], e["view"]

    def has(p: str) -> bool:
        return p in panels

    label = EX.VIEW_LABEL[view]
    if view == "memory":
        stack = _panel("stack", "呼叫堆疊", cls="vd-mem-stack") if has("stack") else ""
        console = _panel("console", cls="vd-console-panel") if has("console") else ""
        return (f'<section class="vd-view vd-view-memory" aria-label="{esc(label)}">' + stack
                + '<div class="vd-mem" data-arrows>'
                + _panel("locals", "變數", cls="vd-mem-vars")
                + (_panel("heap", "物件", sub="概念示意", cls="vd-mem-heap") if has("heap") else "")
                + '<svg class="vd-arrows" aria-hidden="true" focusable="false"></svg></div>'
                + '<p class="vd-legend"><span class="vd-legend-ref" aria-hidden="true"></span>箭頭：變數保存的是參考，指向物件'
                  '<span class="vd-legend-chg" aria-hidden="true">✎</span>這一步改變的值（附原本的值）</p>'
                + console + '</section>')
    if view == "flow":
        stages = used_stages(e)
        lanes = "".join(
            f'<li class="vd-lane vd-lane-{st}" data-stage="{st}" style="--i:{i + 1}">'
            f'<span class="vd-lane-shape vd-shape-{STAGE_SHAPE[st]}" aria-hidden="true"></span>'
            f'<span class="vd-lane-name">{esc(EX.STAGE_LABEL[st])}</span>'
            f'<span class="vd-lane-hint">{esc(STAGE_HINT[st])}</span>'
            f'<span class="vd-lane-tag" data-lane-tag></span></li>' for i, st in enumerate(stages))
        service_note = ('<p class="vd-flow-note"><span class="vd-shape-hex vd-inline-shape" aria-hidden="true"></span>'
                        'Service 是這個範例自己的設計：把查詢與更新從 Controller 移出。MVC 本身不要求 Service 或 Repository。</p>'
                        if "service" in stages else "")
        return (f'<section class="vd-view vd-view-flow" aria-label="{esc(label)}" style="--lanes:{len(stages)}">'
                '<p class="vd-phase" data-phase></p>'
                f'<div class="vd-flow"><ol class="vd-lanes" aria-label="請求經過的元件">{lanes}</ol>'
                '<div class="vd-packet" data-packet><span class="vd-packet-line" aria-hidden="true"></span>'
                '<span class="vd-packet-text" data-packet-text></span></div></div>'
                + service_note
                + '<div class="vd-detail-grid">' + (_panel("http", "HTTP 訊息") if has("http") else "")
                + (_panel("locals", "目前方法的變數") if has("locals") else "") + '</div>'
                + (_panel("db", "Entity State 與 SQL") if has("db") else "")
                + ('<details class="vd-more-panels"><summary>呼叫堆疊</summary>' + _panel("stack", "呼叫堆疊") + '</details>'
                   if has("stack") else "")
                + '</section>')
    if view == "binding":
        return (f'<section class="vd-view vd-view-binding" aria-label="{esc(label)}">'
                '<div class="vd-bind" data-arrows>'
                '<section class="vd-bind-src" aria-labelledby="vd-bind-src-t"><h3 class="vd-panel-title" id="vd-bind-src-t">請求帶來的值</h3>'
                '<p class="vd-hint">同名時依序查：表單 → 路由 → 查詢字串</p><div data-bind-sources></div></section>'
                '<section class="vd-bind-dst" aria-labelledby="vd-bind-dst-t"><h3 class="vd-panel-title" id="vd-bind-dst-t">Action 的參數</h3>'
                '<p class="vd-hint">依名稱對應，不分大小寫</p><div data-bind-params></div></section>'
                '<svg class="vd-arrows" aria-hidden="true" focusable="false"></svg></div>'
                + (_panel("modelstate") if has("modelstate") else "")
                + '<div class="vd-detail-grid">' + (_panel("http", "HTTP 訊息") if has("http") else "")
                + (_panel("locals", "目前方法的變數") if has("locals") else "") + '</div></section>')
    return (f'<section class="vd-view vd-view-ef" aria-label="{esc(label)}">'
            + _panel("db", "Entity State：記憶體與資料庫", cls="vd-ef-panel")
            + (_panel("locals", "目前方法的變數") if has("locals") else "") + '</section>')


def build_debugger_body(e: dict, title_of, prefix: str = "../") -> str:
    """title_of(aid) → 文章標題。"""
    rel = "、".join(f'<a href="{prefix}lessons/{esc(a)}.html">{esc(title_of(a))}</a>' for a in e["links"])
    scen = ""
    if len(e["scenarios"]) > 1:
        scen = ('<div class="vd-scenario-bar" data-requires-js><div class="vd-scenarios" role="group" aria-label="選擇情境">'
                + "".join(f'<button type="button" class="vd-scenario" data-scenario="{esc(s["id"])}" '
                          f'aria-pressed="{"true" if i == 0 else "false"}">{esc(s["title"])}</button>'
                          for i, s in enumerate(e["scenarios"]))
                + '</div><p class="vd-scenario-sum" data-scenario-sum></p></div>')
    notes = "".join(f"<li>{esc(n)}</li>" for n in e["notes"])
    heap_note = ('<li>「物件」只表示變數保存的是值還是參考、哪些變數指向同一個物件；它不是 CLR 實際的記憶體配置。'
                 '字串也是參考型別，因為不可變，這裡直接以值顯示。</li>' if "heap" in e["panels"] else "")
    flow_note = ('<li>元件列只標示「這一步的程式碼屬於哪個元件」與此刻傳遞的資料；框架內部還有篩選器、建立 Controller 等步驟，'
                 '沒有被記錄的部分不另外畫出。</li>' if e["view"] == "flow" else "")
    db_note = ('<li>「資料庫中」的值由 Entity State 推得：載入時與 SaveChanges 完成後，記憶體與資料庫一致；'
               '沒有列出的欄位不代表沒有值。</li>' if "db" in e["panels"] else "")
    return "\n".join([
        '<main id="main" tabindex="-1" class="vd-page">',
        '<header class="page-head vd-head"><div class="container">',
        f'<nav class="breadcrumb" aria-label="導覽路徑"><ol><li><a href="{prefix}lab.html">互動實驗</a></li>'
        f'<li><span aria-current="page">{esc(e["title"])}</span></li></ol></nav>',
        f'<h1>{esc(e["title"])}</h1>',
        f'<p class="lede vd-lede">{esc(e["summary"])}</p>',
        '<div class="vd-meta">'
        '<p class="sim-note vd-sim"><strong>教學模擬</strong><span>瀏覽器只依序顯示預先定義的步驟，不會編譯或執行 C#，也不是真正的除錯器。</span></p>'
        + verification_html(e) + '</div>',
        '</div></header>',
        f'<div class="container vd" id="vd" data-experiment="{esc(e["id"])}" data-view="{esc(e["view"])}">',
        scen,
        # 控制列：桌面固定在頁首下方、手機固定在畫面底部；步驟清單可直接跳到任何一步
        '<div class="vd-toolbar" role="toolbar" aria-label="執行控制" aria-controls="vd" data-requires-js>'
        '<div class="vd-buttons">'
        f'<button type="button" class="vd-btn" data-act="reset" aria-label="重設到第 1 步" title="重設（Home）">{icon("reset")}<span>重設</span></button>'
        f'<button type="button" class="vd-btn" data-act="back" aria-label="上一步" title="上一步（←）">{icon("back")}<span>上一步</span></button>'
        f'<button type="button" class="vd-btn vd-play" data-act="play" aria-pressed="false" aria-label="自動播放" title="自動播放／暫停">'
        f'<span class="vd-play-on">{icon("play")}<span>播放</span></span><span class="vd-play-off">{icon("pause")}<span>暫停</span></span></button>'
        f'<button type="button" class="vd-btn vd-next" data-act="next" aria-label="下一步" title="下一步（→）">{icon("next")}<span>下一步</span></button>'
        '</div>'
        '<ol class="vd-steps" data-steps aria-label="步驟清單：直接跳到某一步"></ol>'
        '<label class="vd-progress"><span class="visually-hidden">跳到第幾步</span>'
        '<input type="range" min="1" max="1" value="1" data-act="seek"></label>'
        '<output class="vd-count" data-count aria-hidden="true"></output>'
        '</div>',
        '<div class="vd-grid">',
        '<section class="vd-source" aria-label="程式碼">'
        '<p class="vd-code-legend" data-requires-js><span class="vd-key-cur" aria-hidden="true">▶</span>這一步執行的行'
        '<span class="vd-key-prev" aria-hidden="true"></span>上一步的位置</p>' + code_html(e) + '</section>',
        '<div class="vd-side">',
        '<section class="vd-explain vd-story" aria-labelledby="vd-step-label" data-requires-js>'
        '<p class="vd-step-label" id="vd-step-label"></p><p class="vd-step-text" data-step-text></p>'
        '<div class="vd-diff" data-diff></div>'
        '<details class="vd-more" data-more hidden><summary>補充說明與依據</summary>'
        '<p class="vd-step-note" data-step-note hidden></p><p class="vd-step-evidence" data-step-evidence hidden></p></details>'
        '</section>',
        '<div class="vd-panels" data-requires-js>' + view_html(e) + '</div>',
        '</div>',
        '</div>',
        transcript_html(e),
        ('<aside class="vd-notes" aria-labelledby="vd-notes-title"><h2 id="vd-notes-title">簡化與限制</h2><ul>'
         + heap_note + flow_note + db_note + notes + '</ul></aside>'),
        f'<p class="vd-related">相關教材：{rel}</p>',
        '<p class="visually-hidden" role="status" aria-live="polite" data-live></p>',
        f'<script type="application/json" id="vd-data">{page_data(e)}</script>',
        '</div>',
        '</main>',
    ])


def lab_cards_html(exps: list[dict], title_of) -> str:
    items = []
    for i, e in enumerate(exps, 1):
        ok = e["verification"]["status"] == "verified"
        rel = "、".join(esc(title_of(a)) for a in e["links"])
        n_steps = sum(len(s["steps"]) for s in e["scenarios"])
        items.append(
            f'<li class="vd-card" id="exp-{esc(e["id"])}"><span class="vd-card-num" aria-hidden="true">{i:02d}</span><div>'
            f'<h3><a href="{LAB_DIR}/{esc(e["id"])}.html">{esc(e["title"])}</a></h3>'
            f'<p>{esc(e["summary"])}</p>'
            f'<p class="vd-card-meta"><span class="{"vd-verified" if ok else "vd-unverified"}"><span aria-hidden="true">{"✔" if ok else "⚠"}</span>'
            f'{"已驗證" if ok else "尚未驗證"}</span><span>{len(e["scenarios"])} 個情境、{n_steps} 步</span>'
            f'<span>相關教材：{rel}</span></p></div></li>')
    return '<ol class="vd-cards">' + "".join(items) + "</ol>"


def labs_json(exps: list[dict]) -> dict:
    return {
        "generated_by": "scripts/build.py", "schema_version": 2,
        "experiments": [{"id": e["id"], "title": e["title"], "chapter": e["chapter"], "url": f"{LAB_DIR}/{e['id']}.html",
                         "articles": e["links"], "panels": e["panels"], "verification": e["verification"]["status"],
                         "scenarios": [{"id": s["id"], "title": s["title"], "steps": len(s["steps"])} for s in e["scenarios"]]}
                        for e in exps],
    }
