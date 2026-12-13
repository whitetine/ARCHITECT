"""ARCHITECT 靜態網站建置工具。

用法：
    python scripts/build.py                    # 正式模式：只輸出 published 文章到 docs/
    python scripts/build.py --mode preview     # 草稿預覽：含 draft/reviewed，輸出到 build/preview/（不進 Git）

兩種模式都會重新產生 wiki/index.md 的目錄區段與 wiki/_backlinks.json。
輸出只依輸入決定（無時間戳記、排序固定），重複執行結果相同。
所有站內 URL 皆為相對路徑，相容 GitHub Pages 的 /<repo>/ 子路徑。

Phase 4 產生的頁面：index（首頁）、learn（學習路線）、explore（知識庫）、lab（Interactive Lab 規劃）、
search（搜尋）、sources（來源與授權）、lessons/<ID>（三欄文章頁）；資料檔：assets/search-index.js、
assets/graph.json、assets/labs.json。所有內容都由 wiki/、curriculum.yaml、registry.json、labs.yaml 與
reports/evidence 產生（決策 P4-D1～P4-D9）。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path, PurePosixPath
from string import Template

sys.path.insert(0, str(Path(__file__).resolve().parent))
import highlight as H  # noqa: E402
import searchindex as SI  # noqa: E402
import wikilib as W  # noqa: E402
from markdown_it.token import Token  # noqa: E402

LESSON_DIR = "lessons"
MIN_NUMBERED_LINES = 5           # 程式碼 5 行以上才顯示行號
BRAND = {"name": "ARCHITECT", "tagline": "From Objects to Architecture.", "zh": "從物件思維，到軟體架構。"}

NAV_ITEMS = (
    ("index.html", "首頁", "home"),
    ("learn.html", "學習路線", "learn"),
    ("explore.html", "知識庫", "explore"),
    ("lab.html", "互動實驗", "lab"),
    ("sources.html", "來源", "sources"),
)

TRACK_BLURB = {
    "oop": "類別、物件、封裝、繼承、多型與物件協作：MVC 之前必須先懂的語言基礎。",
    "web": "HTTP、Request / Response、GET / POST，以及程式為什麼需要分層與關注點分離。",
    "mvc": "Routing、Controller、Model Binding、View、PartialView 與 AJAX：ASP.NET MVC 5 的核心。",
    "data-access": "DbContext、DbSet、LINQ、變更追蹤與 SaveChanges：用 EF6 存取 SQL Server。",
    "comparisons": "MVC 與三層式架構、MVC 5 與 ASP.NET Core MVC 的差異與界線。",
    "practice": "以 Guestbook 留言板串起 CRUD、驗證與安全性，並以情境題綜合評量。",
}

SECTION_CLASS = {
    "學習目標": "sec-objectives",
    "常見誤解": "sec-pitfalls",
    "練習與解析": "sec-practice",
    "重點整理": "sec-summary",
    "延伸與來源": "sec-sources",
}
ANSWER_RE = re.compile(r"^\*\*(解析|參考解答)")

CODE_STATUS_ICON = {"verified": "✔", "verified-compile-fail": "✔", "verified-browser": "✔", "synced-unverified": "⚠",
                    "drift": "✖", "missing": "✖", "sketch": "✎", "sketch-official": "§", "sketch-antipattern": "✖",
                    "contrast": "⇄", "unlabeled": "⚠", "synced-script": "⇆"}
CODE_STATUS_SHORT = {
    "verified": "已驗證",
    "verified-compile-fail": "已驗證（預期編譯失敗）",
    "verified-browser": "已驗證（瀏覽器實測）",
    "synced-script": "已同步，未在瀏覽器執行",
    "synced-unverified": "未驗證",
    "drift": "與範例不同步",
    "missing": "同步錯誤",
    "sketch": "示意片段，不可單獨執行",
    "sketch-official": "依官方文件的示意",
    "sketch-antipattern": "反例，不可照抄",
    "contrast": "對照用，非 MVC 5",
    "unlabeled": "未驗證",
}
# Task 5 的四大類（網站圖例使用）
CODE_STATUS_GROUP = {
    "verified": "verified", "verified-compile-fail": "verified", "verified-browser": "verified",
    "sketch-official": "official", "sketch": "fragment", "sketch-antipattern": "fragment", "contrast": "fragment",
    "synced-unverified": "unverified", "synced-script": "unverified", "unlabeled": "unverified",
    "drift": "unverified", "missing": "unverified",
}

STATUS_LABEL = {
    "absorbed": "已吸收",
    "verified": "已驗證",
    "pending": "待處理",
    "blocked": "無法取得",
}
ARTICLE_STATUS_LABEL = {"draft": "草稿", "reviewed": "已審查、待發布", "published": "已發布"}


class BuildError(Exception):
    pass


def esc(s: object) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def plain_heading(text: str) -> str:
    """把標題中的 Markdown 行內標記去掉，供目錄與搜尋顯示。"""
    return re.sub(r"[`*_]", "", text).strip()


# ---------------------------------------------------------------------------
# 站內資料模型
# ---------------------------------------------------------------------------
def article_track(art: W.Article, curriculum: dict) -> str:
    if art.meta.get("kind") == "lesson":
        for l in curriculum.get("lessons", []):
            if l["id"] == art.id:
                return l["track"]
    seg = art.rel.split("/", 1)[0]
    for t in curriculum.get("tracks", []):
        if t.get("dir", t["id"]) == seg:
            return t["id"]
    return seg


def track_title(tid: str, curriculum: dict) -> str:
    for t in curriculum.get("tracks", []):
        if t["id"] == tid:
            return t["title"]
    return tid


def ordered_articles(included: dict[str, W.Article], curriculum: dict) -> list[str]:
    """上一篇／下一篇順序：課程單元依 curriculum，之後是概念頁（依分類順序、ID）。"""
    order = [l["id"] for l in curriculum.get("lessons", []) if l["id"] in included]
    track_pos = {t["id"]: i for i, t in enumerate(curriculum.get("tracks", []))}
    concepts = sorted((a for a in included.values() if a.meta.get("kind") == "concept"),
                      key=lambda a: (track_pos.get(article_track(a, curriculum), 99), a.id))
    return order + [a.id for a in concepts]


def lesson_levels(curriculum: dict) -> dict[str, int]:
    lessons = {l["id"]: l for l in curriculum.get("lessons", [])}
    memo: dict[str, int] = {}

    def level(lid: str, stack: tuple = ()) -> int:
        if lid in memo:
            return memo[lid]
        if lid in stack:
            raise BuildError(f"curriculum 先修關係有循環：{lid}")
        pre = [p for p in (lessons[lid].get("prerequisites") or []) if p in lessons]
        memo[lid] = 0 if not pre else 1 + max(level(p, stack + (lid,)) for p in pre)
        return memo[lid]

    for lid in lessons:
        level(lid)
    return memo


# ---------------------------------------------------------------------------
# Markdown → HTML（連結改寫、引文連結化、程式碼區塊、章節外框）
# ---------------------------------------------------------------------------
def _rewrite_inline(children: list[Token], art: W.Article, ctx: dict) -> list[Token]:
    out: list[Token] = []
    pending_close: list[bool] = []  # 對應 link_open：True 表示改成 span
    for tok in children:
        if tok.type == "link_open":
            href = str(tok.attrGet("href") or "")
            new_href, disabled = _map_href(href, art, ctx)
            if disabled:
                tok.tag = "span"
                tok.attrs = {"class": "link-unpublished", "title": "此頁尚未發布"}
            else:
                tok.attrSet("href", new_href)
            pending_close.append(disabled)
            out.append(tok)
        elif tok.type == "link_close":
            if pending_close and pending_close.pop():
                tok.tag = "span"
            out.append(tok)
        elif tok.type == "image":
            src = str(tok.attrGet("src") or "")
            new_src, _ = _map_href(src, art, ctx)
            tok.attrSet("src", new_src)
            out.append(tok)
        elif tok.type == "text" and W.CITATION_RE.search(tok.content):
            pos = 0
            for m in W.CITATION_RE.finditer(tok.content):
                if m.start() > pos:
                    t = Token("text", "", 0)
                    t.content = tok.content[pos:m.start()]
                    out.append(t)
                a_open = Token("link_open", "a", 1)
                a_open.attrs = {"href": f"{ctx['prefix']}sources.html#{m.group(1)}", "class": "cite"}
                label = Token("text", "", 0)
                label.content = m.group(0)
                out += [a_open, label, Token("link_close", "a", -1)]
                pos = m.end()
            if pos < len(tok.content):
                t = Token("text", "", 0)
                t.content = tok.content[pos:]
                out.append(t)
        else:
            out.append(tok)
    return out


def _map_href(href: str, art: W.Article, ctx: dict) -> tuple[str, bool]:
    kind, target, frag = W.resolve_wiki_link(art, href, ctx["wiki_dir"])
    if kind in ("external", "anchor"):
        return href, False
    if kind == "root-relative":
        raise BuildError(f"{art.rel}: 禁止根目錄絕對路徑 {href}")
    if kind == "wiki-md":
        tgt = ctx["by_path"].get(target)
        if tgt is None:
            raise BuildError(f"{art.rel}: 連結目標不存在 {href}")
        if tgt.id not in ctx["included_ids"]:
            return "", True
        url = f"{ctx['prefix']}{LESSON_DIR}/{tgt.id}.html"
        return (url + "#" + frag) if frag else url, False
    # wiki-other：圖片等資產，複製到 assets/wiki/
    if target is None or not target.exists():
        raise BuildError(f"{art.rel}: 資產不存在 {href}")
    rel_asset = target.relative_to(ctx["wiki_dir"].resolve()).as_posix()
    ctx["assets"].add(rel_asset)
    return f"{ctx['prefix']}assets/wiki/{rel_asset}", False


def _html(content: str) -> Token:
    t = Token("html_block", "", 0)
    t.content = content
    return t


def code_status_html(c: dict) -> str:
    kind = c["kind"]
    return (f'<span class="code-status code-status-{esc(kind)}"><span aria-hidden="true">{CODE_STATUS_ICON.get(kind, "")}</span>'
            f'{esc(CODE_STATUS_SHORT.get(kind, c["label"]))}</span>')


COPY_ICON = ('<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2" '
             'stroke="currentColor" stroke-width="1.7" fill="none"/><path d="M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9'
             'A1.5 1.5 0 0 0 5.5 16H8" stroke="currentColor" stroke-width="1.7" fill="none"/></svg>')


def code_figure(info: str, content: str, ctx: dict) -> str:
    """程式碼區塊：語言標籤、驗證狀態、複製按鈕、行號、水平捲動（Task 5）。"""
    lang, _flags = W.code_language(info)
    c = W.classify_code_block(info, content, ctx["root"], ctx["evidence"])
    key = H.language_key(lang)
    label = H.language_label(lang)
    lines = H.highlight_lines(lang, content)
    diagram = key == "text"
    numbered = len(lines) >= MIN_NUMBERED_LINES and not diagram
    classes = ["code"] + (["has-lines"] if numbered else []) + (["is-diagram"] if diagram else [])
    status = code_status_html(c) if c["kind"] != "none" else ""
    source = ""
    file_html = ""
    if c["kind"] != "none":
        detail = f' · 範例檔 <code>{esc(c["detail"])}</code>' if c["detail"] else ""
        # Phase 4.2：已驗證的區塊只留一行出處；未驗證、示意、反例、對照則完整寫出限制（不得隱藏）
        if CODE_STATUS_GROUP.get(c["kind"]) == "verified":
            source = f'<figcaption class="code-source">自製範例{detail}</figcaption>'
        else:
            source = f'<figcaption class="code-source">{esc(c["label"])}{detail.replace(" · ", "；", 1)}</figcaption>'
        if c["detail"]:
            # 標頭只顯示檔名；完整路徑與區域名稱在區塊下方的說明
            fname = PurePosixPath(str(c["detail"]).split("#", 1)[0]).name
            file_html = f'<span class="code-file">{esc(fname)}</span>'
    body = "".join(f'<span class="line">{ln}</span>' for ln in lines)
    return (f'<figure class="{" ".join(classes)}" data-lang="{esc(key)}" data-code-status="{esc(c["kind"])}">'
            f'<div class="code-head"><span class="code-lang">{esc(label)}</span>{file_html}{status}'
            f'<button type="button" class="copy-btn" aria-label="複製這段 {esc(label)} 程式碼" data-requires-js>{COPY_ICON}'
            f'<span class="copy-label">複製</span></button></div>'
            f'<pre tabindex="0"><code class="language-{esc(key)}">{body}</code></pre>{source}</figure>\n')


def render_article(md, art: W.Article, ctx: dict, toc: list | None = None) -> str:
    tokens = md.parse(art.body)
    used: set[str] = set()
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open" and i + 1 < len(tokens):
            hid = W.heading_id(tokens[i + 1].content, used)
            tok.attrSet("id", hid)
            if toc is not None and tok.tag == "h2":
                toc.append((plain_heading(tokens[i + 1].content), hid))
            if tok.tag in ("h2", "h3") and tokens[i + 1].children is not None:
                anchor = Token("html_inline", "", 0)
                anchor.content = f'<a class="anchor" href="#{esc(hid)}" aria-hidden="true" tabindex="-1">#</a>'
                tokens[i + 1].children.append(anchor)
        if tok.type == "inline" and tok.children:
            tok.children = _rewrite_inline(tok.children, art, ctx)

    out: list[Token] = []
    in_section = False
    answer_levels: list[int] = []
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open" and tok.tag == "h2":
            if in_section:
                out.append(_html("</section>\n"))
            text = plain_heading(tokens[i + 1].content)
            cls = SECTION_CLASS.get(text, "")
            out.append(_html(f'<section{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>\n'))
            in_section = True
        if tok.type == "blockquote_open" and i + 2 < len(tokens) and tokens[i + 1].type == "paragraph_open" \
                and ANSWER_RE.match(tokens[i + 2].content or ""):
            label = ANSWER_RE.match(tokens[i + 2].content).group(1)
            out.append(_html(f'<details class="answer"><summary>查看{esc(label)}</summary>\n'))
            answer_levels.append(tok.level)
        if tok.type == "table_open":
            out.append(_html('<div class="table-wrap">\n'))
        if tok.type in ("fence", "code_block"):
            out.append(_html(code_figure(tok.info.strip() if tok.type == "fence" else "", tok.content, ctx)))
            continue
        out.append(tok)
        if tok.type == "table_close":
            out.append(_html("</div>\n"))
        if tok.type == "blockquote_close" and answer_levels and answer_levels[-1] == tok.level:
            answer_levels.pop()
            out.append(_html("</details>\n"))
    if in_section:
        out.append(_html("</section>\n"))
    return md.renderer.render(out, md.options, {})


# ---------------------------------------------------------------------------
# 共用頁面元件
# ---------------------------------------------------------------------------
def page(tpl: Template, *, mode: str, title: str, prefix: str, body: str, current: str = "",
         kind: str = "page", description: str = "", drawer: str = "", preview_note: str = "") -> str:
    banner = ""
    robots = ""
    if mode == "preview":
        # 全站唯一的審核狀態提示（Phase 4.1 P4.1-D5）：取代每張卡片上重複的「已審查、待發布」標籤
        banner = ('<div class="banner-preview" role="note"><strong>草稿預覽</strong><span>'
                  + (preview_note or "本站包含未經使用者審核的內容")
                  + '，請勿分享或部署。</span></div>')
        robots = '<meta name="robots" content="noindex, nofollow">'
    nav = []
    for href, label, key in NAV_ITEMS:
        cur = ' aria-current="page"' if key == current else ""
        nav.append(f'    <a href="{prefix}{href}"{cur}>{esc(label)}</a>')
    return tpl.substitute(
        mode=mode,
        mode_label="靜態教學網站" if mode == "production" else "草稿預覽，不得部署",
        title=esc(title),
        site_title=esc(W.SITE_TITLE),
        description=esc(description or f"{BRAND['tagline']} {BRAND['zh']}：C# 物件導向到 ASP.NET MVC 5 架構的繁體中文教學。"),
        prefix=prefix,
        robots=robots,
        banner=banner,
        primary_nav="\n".join(nav),
        page_kind=kind,
        drawer=drawer,
        body=body,
    )


def sidenav_html(ctx: dict, prefix: str, current_id: str | None, drawer_only: bool) -> str:
    curriculum = ctx["curriculum"]
    included = ctx["included"]
    cur_track = article_track(included[current_id], curriculum) if current_id else None
    parts = [f'<nav class="sidenav{" drawer-only" if drawer_only else ""}" id="sidenav" aria-label="章節導覽">',
             '<div class="sidenav-head"><p class="sidenav-title">章節</p>'
             '<button type="button" class="icon-btn drawer-close" data-action="drawer-close" aria-label="關閉章節導覽">'
             '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" stroke="currentColor" '
             'stroke-width="1.8" stroke-linecap="round"/></svg></button></div>',
             '<ul class="nav-links mobile-nav-links">']
    for href, label, _key in NAV_ITEMS:
        parts.append(f'<li><a href="{prefix}{href}">{esc(label)}</a></li>')
    parts.append(f'<li><a href="{prefix}search.html">搜尋</a></li></ul>')
    for t in curriculum.get("tracks", []):
        tid = t["id"]
        lessons = [l for l in curriculum.get("lessons", []) if l["track"] == tid]
        concepts = sorted((a for a in included.values()
                           if a.meta.get("kind") == "concept" and article_track(a, curriculum) == tid), key=lambda a: a.id)
        is_open = (cur_track == tid) if current_id else True
        parts.append(f'<details class="nav-track t-{esc(tid)}"{" open" if is_open else ""}>'
                     f'<summary><span class="dot" aria-hidden="true"></span>{esc(t["title"])}</summary><ul class="nav-list">')
        for l in lessons:
            parts.append("<li>" + _nav_item(l["id"], l["title"], ctx, prefix, current_id) + "</li>")
        if concepts:
            parts.append('<li class="nav-sub">概念頁</li>')
            for a in concepts:
                parts.append("<li>" + _nav_item(a.id, a.meta.get("title"), ctx, prefix, current_id) + "</li>")
        parts.append("</ul></details>")
    parts.append("</nav>")
    return "\n".join(parts)


def _nav_item(aid: str, title: str, ctx: dict, prefix: str, current_id: str | None) -> str:
    # Phase 4.2：課程單元保留單元編號（O01…）；概念頁的內部 ID（K-…）不顯示，只留在網址
    concept = aid.startswith("K-")
    cls = ' class="is-concept"' if concept else ""
    idtag = "" if concept else f'<span class="nav-id">{esc(aid)}</span>'
    if aid in ctx["included_ids"]:
        cur = ' aria-current="page"' if aid == current_id else ""
        return (f'<a{cls} href="{prefix}{LESSON_DIR}/{esc(aid)}.html"{cur}>{idtag}'
                f'<span>{esc(title)}</span></a>')
    return (f'<span class="nav-off">{idtag}<span>{esc(title)}'
            f'<span class="visually-hidden">（尚未發布）</span></span></span>')


def page_head(title: str, lede: str, extra: str = "") -> str:
    # Phase 4.2：移除英文眉標（Learning Journey、Knowledge Base…），頁首只有標題與一句導言
    return (f'<header class="page-head"><div class="container">'
            f'<h1>{esc(title)}</h1><p class="lede">{lede}</p>{extra}</div></header>')


def lesson_label(lid: str, ctx: dict) -> str:
    art = ctx["by_id"].get(lid)
    if art is not None:
        return str(art.meta.get("title", ""))
    for l in ctx["curriculum"].get("lessons", []):
        if l["id"] == lid:
            return l["title"]
    return ""


def id_link(aid: str, ctx: dict, prefix: str, cls: str = "") -> str:
    """連到文章 ID；未上線的文章只顯示文字（不產生連結）。"""
    c = f' class="{cls}"' if cls else ""
    title = lesson_label(aid, ctx)
    if aid in ctx["included_ids"]:
        return f'<a{c} href="{prefix}{LESSON_DIR}/{esc(aid)}.html" title="{esc(title)}">{esc(aid)}</a>'
    return f'<span class="link-unpublished" title="此頁尚未發布">{esc(aid)}</span>'


def title_link(aid: str, ctx: dict, prefix: str) -> str:
    """Phase 4.2：以人類可讀的標題連到文章（學習路線、Lab 等處）；未上線只顯示文字。"""
    title = lesson_label(aid, ctx) or aid
    if aid in ctx["included_ids"]:
        return f'<a href="{prefix}{LESSON_DIR}/{esc(aid)}.html">{esc(title)}</a>'
    return f'<span class="link-unpublished" title="此頁尚未發布">{esc(title)}</span>'


# ---------------------------------------------------------------------------
# 統計（首頁數字全部由資料計算，不手動輸入）
# ---------------------------------------------------------------------------
def compute_stats(ctx: dict, articles: list[W.Article], registry: dict) -> dict:
    curriculum = ctx["curriculum"]
    kinds: list[str] = []
    for a in articles:
        for info, content, _line in a.code_blocks:
            lang, _ = W.code_language(info)
            if lang in W.CODE_LANGS:
                kinds.append(W.classify_code_block(info, content, ctx["root"], ctx["evidence"])["kind"])
    groups = {g: 0 for g in ("verified", "official", "fragment", "unverified")}
    for k in kinds:
        groups[CODE_STATUS_GROUP.get(k, "unverified")] += 1
    ev_summary = {}
    for name, ev in sorted(ctx["evidence"].items()):
        steps = ev.get("steps", [])
        ev_summary[name] = {
            "result": ev.get("result"),
            "steps": len(steps),
            "passed": sum(1 for s in steps if s.get("ok")),
            "ht": sum(1 for s in steps if str(s.get("step", "")).startswith("HT-")),
            "bt": sum(1 for s in steps if str(s.get("step", "")).startswith("BT-")),
        }
    by_status = {s: 0 for s in W.ARTICLE_STATUSES}
    for a in articles:
        if a.status in by_status:
            by_status[a.status] += 1
    countable = W.countable_teaching_sources(registry, ("absorbed",))
    return {
        "lessons_planned": len(curriculum.get("lessons", [])),
        "lessons_written": sum(1 for a in articles if a.meta.get("kind") == "lesson"),
        "concepts": sum(1 for a in articles if a.meta.get("kind") == "concept"),
        "articles": len(articles),
        "by_status": by_status,
        "site_articles": len(ctx["included"]),
        "sources_total": len(registry.get("sources", [])),
        "sources_absorbed": len(countable),
        "sources_blocked": sum(1 for s in registry.get("sources", []) if s.get("status") == "blocked"),
        "code_total": len(kinds),
        "code_groups": groups,
        "evidence": ev_summary,
    }


# ---------------------------------------------------------------------------
# Learning Journey：首頁與學習路線頁共用的學習階段（＝冊，Volume）
# Phase 5.0（P50-D1）：冊的名稱、簡介、track 組成、封面圖形與顏色改由 wiki/chapters.yaml 提供（原本寫在
# 本檔的 JOURNEY 常數，內容逐字搬移）。單元、順序與先修關係仍以各章節的 curriculum 為唯一來源。
# 未列入任何冊的 track 會自動成為該章最後的冊。沒有 chapters.yaml 時，每個 track 自成一冊。
# ---------------------------------------------------------------------------
def _stages_from(volumes: list[dict], tracks: list[dict], lessons: list[dict], chapter: dict | None) -> list[dict]:
    track_ids = [t["id"] for t in tracks]
    stages, covered = [], set()
    for v in volumes:
        tids = [t for t in v.get("tracks") or [] if t in track_ids]
        if not tids:
            continue
        covered.update(tids)
        stages.append({"en": v.get("en") or v.get("zh"), "zh": v.get("zh"), "tracks": tids, "blurb": v.get("blurb") or "",
                       "art": v.get("art") or tids[0], "color": v.get("color") or tids[0]})
    for t in tracks:
        if t["id"] not in covered:
            stages.append({"en": t["title"], "zh": t["title"], "tracks": [t["id"]], "blurb": TRACK_BLURB.get(t["id"], ""),
                           "art": t["id"], "color": t["id"]})
    prefix = (chapter or {}).get("anchor_prefix") or ""
    out = []
    for st in stages:
        units = [l for l in lessons if l["track"] in st["tracks"]]
        if not units:
            continue
        num = f"{len(out) + 1:02d}"
        out.append({**st, "num": num, "anchor": f"{prefix}{num}", "units": units,
                    "chapter": (chapter or {}).get("id")})
    return out


def chapter_stages(curriculum: dict, chapter: dict) -> list[dict]:
    cid = chapter.get("id")
    return _stages_from(chapter.get("volumes") or [],
                        [t for t in curriculum.get("tracks", []) if t.get("chapter") == cid],
                        [l for l in curriculum.get("lessons", []) if l.get("chapter") == cid], chapter)


def journey_stages(curriculum: dict, chapter_id: str | None = None) -> list[dict]:
    """所有（或指定）章節的冊，依章節順序。"""
    chapters = curriculum.get("chapters") or []
    if not chapters:
        return _stages_from([], curriculum.get("tracks", []), curriculum.get("lessons", []), None)
    return [st for ch in chapters if chapter_id in (None, ch.get("id")) for st in chapter_stages(curriculum, ch)]


def chapter_groups(curriculum: dict) -> list[tuple[dict | None, list[dict]]]:
    """[(章節, 該章的冊)]；只保留有冊的章節。沒有 chapters.yaml 時為 [(None, 全部的冊)]。"""
    chapters = curriculum.get("chapters") or []
    if not chapters:
        return [(None, journey_stages(curriculum))]
    groups = [(ch, chapter_stages(curriculum, ch)) for ch in chapters]
    return [(ch, sts) for ch, sts in groups if sts]


def chapter_heading(ch: dict | None) -> str:
    """章節標題：章名尚未提供時只顯示 label（例如 Chapter 08），不自行命名。"""
    if not ch:
        return ""
    label, title = ch.get("label") or ch.get("id"), ch.get("title")
    return f"{label}：{title}" if title else str(label)


def id_ranges(units: list[dict]) -> str:
    """O01–O05、C01 · P01–P02：依 ID 前綴分組的範圍文字。"""
    groups: dict[str, list[str]] = {}
    for u in units:
        groups.setdefault(u["id"][0], []).append(u["id"])
    return " · ".join(ids[0] if len(ids) == 1 else f"{ids[0]}–{ids[-1]}" for ids in groups.values())


# ---------------------------------------------------------------------------
# 首頁
# ---------------------------------------------------------------------------
# 圖解：寬版（桌面、平板）與直式版（手機 < 640px）各一張，CSS 只顯示其中一張；
# Phase 4.2：SVG 文字以實際渲染 ≥ 12px 為原則（ST-23 檢查 ≥ 10px），所以字級以 viewBox 單位 13.5 起跳。
MVC_DIAGRAM = """<figure class="hero-figure figure-panel">
<svg class="fig-wide" viewBox="0 0 560 412" role="img" aria-labelledby="mvc-svg-title mvc-svg-desc">
<title id="mvc-svg-title">ASP.NET MVC 5 處理一個請求的主要元件</title>
<desc id="mvc-svg-desc">瀏覽器送出 HTTP 請求 GET /Guestbooks/Edit/2；Routing 依網址選出 Controller 的 Action；Controller 透過 Model（服務與資料存取）讀寫資料，再把 Model 物件交給 View；View 以 Razor 產生 HTML，作為 HTTP 回應送回瀏覽器。</desc>
<defs><marker id="mvc-arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="svg-arrowhead" d="M0 0 10 5 0 10z"/></marker></defs>
<rect class="svg-panel" x="10" y="10" width="540" height="70" rx="10"/>
<text class="svg-text" x="28" y="52" font-size="16" font-weight="600">Browser</text>
<text class="svg-subtle" x="96" y="52" font-size="14">瀏覽器</text>
<rect class="svg-box" x="190" y="27" width="342" height="38" rx="19"/>
<text class="svg-mono" x="210" y="51" font-size="14"><tspan class="svg-ink-accent" font-weight="600">GET</tspan> /Guestbooks/Edit/2</text>
<rect class="svg-line" x="10" y="112" width="540" height="290" rx="12" stroke-dasharray="3 5"/>
<text class="svg-subtle" x="532" y="388" font-size="13.5" text-anchor="end">伺服器（ASP.NET MVC 5）</text>
<rect class="svg-box" x="70" y="148" width="136" height="60" rx="8"/>
<text class="svg-text" x="138" y="173" text-anchor="middle" font-size="15" font-weight="600">Routing</text>
<text class="svg-muted" x="138" y="195" text-anchor="middle" font-size="13.5">網址 → Action</text>
<rect class="svg-controller" x="236" y="148" width="150" height="60" rx="8" stroke-width="1.5"/>
<text class="svg-ink-controller" x="311" y="173" text-anchor="middle" font-size="15" font-weight="700">Controller</text>
<text class="svg-muted" x="311" y="195" text-anchor="middle" font-size="13.5">接收輸入、協調流程</text>
<rect class="svg-model" x="420" y="148" width="116" height="60" rx="8" stroke-width="1.5"/>
<text class="svg-ink-model" x="478" y="173" text-anchor="middle" font-size="15" font-weight="700">Model</text>
<text class="svg-muted" x="478" y="195" text-anchor="middle" font-size="13.5">資料與 EF6</text>
<rect class="svg-view" x="236" y="290" width="150" height="60" rx="8" stroke-width="1.5"/>
<text class="svg-ink-view" x="311" y="315" text-anchor="middle" font-size="15" font-weight="700">View</text>
<text class="svg-muted" x="311" y="337" text-anchor="middle" font-size="13.5">Razor 產生 HTML</text>
<g class="svg-flow" marker-end="url(#mvc-arrow)">
<path d="M138 80v66"/>
<path d="M206 178h28"/>
<path d="M386 170h32"/>
<path d="M420 188h-32"/>
<path d="M311 208v80"/>
<path d="M236 320H44V82"/>
</g>
<g font-size="13" text-anchor="middle">
<circle class="svg-step" cx="138" cy="114" r="11"/><text class="svg-step-text" x="138" y="118.5">1</text>
<circle class="svg-step" cx="221" cy="150" r="11"/><text class="svg-step-text" x="221" y="154.5">2</text>
<circle class="svg-step" cx="403" cy="226" r="11"/><text class="svg-step-text" x="403" y="230.5">3</text>
<circle class="svg-step" cx="311" cy="248" r="11"/><text class="svg-step-text" x="311" y="252.5">4</text>
<circle class="svg-step" cx="44" cy="240" r="11"/><text class="svg-step-text" x="44" y="244.5">5</text>
</g>
<text class="svg-muted" x="156" y="105" font-size="13.5">HTTP 請求</text>
<text class="svg-muted" x="327" y="262" font-size="13.5">傳入 Model 物件</text>
<text class="svg-muted" x="60" y="308" font-size="13.5">HTTP 回應（HTML）</text>
</svg>
<svg class="fig-tall" viewBox="0 0 320 500" role="img" aria-labelledby="mvc-svg-title-m mvc-svg-desc-m">
<title id="mvc-svg-title-m">ASP.NET MVC 5 處理一個請求的主要元件（直式）</title>
<desc id="mvc-svg-desc-m">由上往下：瀏覽器送出 GET /Guestbooks/Edit/2；Routing 選出 Controller 的 Action；Controller 透過 Model 讀寫資料，再把 Model 物件交給 View；View 產生的 HTML 沿左側送回瀏覽器。</desc>
<defs><marker id="mvc-arrow-m" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="svg-arrowhead" d="M0 0 10 5 0 10z"/></marker></defs>
<rect class="svg-panel" x="40" y="6" width="276" height="66" rx="10"/>
<text class="svg-text" x="56" y="33" font-size="15" font-weight="600">Browser</text>
<text class="svg-subtle" x="124" y="33" font-size="13">瀏覽器</text>
<text class="svg-mono" x="56" y="58" font-size="13"><tspan class="svg-ink-accent" font-weight="600">GET</tspan> /Guestbooks/Edit/2</text>
<rect class="svg-line" x="30" y="110" width="286" height="334" rx="12" stroke-dasharray="3 5"/>
<text class="svg-subtle" x="304" y="434" font-size="12.5" text-anchor="end">伺服器（MVC 5）</text>
<rect class="svg-box" x="40" y="124" width="132" height="56" rx="8"/>
<text class="svg-text" x="106" y="148" text-anchor="middle" font-size="15" font-weight="600">Routing</text>
<text class="svg-muted" x="106" y="168" text-anchor="middle" font-size="13">網址 → Action</text>
<rect class="svg-controller" x="40" y="232" width="146" height="56" rx="8" stroke-width="1.5"/>
<text class="svg-ink-controller" x="113" y="256" text-anchor="middle" font-size="15" font-weight="700">Controller</text>
<text class="svg-muted" x="113" y="276" text-anchor="middle" font-size="13">接收輸入、協調流程</text>
<rect class="svg-model" x="216" y="232" width="96" height="56" rx="8" stroke-width="1.5"/>
<text class="svg-ink-model" x="264" y="256" text-anchor="middle" font-size="15" font-weight="700">Model</text>
<text class="svg-muted" x="264" y="276" text-anchor="middle" font-size="13">資料與 EF6</text>
<rect class="svg-view" x="40" y="352" width="146" height="56" rx="8" stroke-width="1.5"/>
<text class="svg-ink-view" x="113" y="376" text-anchor="middle" font-size="15" font-weight="700">View</text>
<text class="svg-muted" x="113" y="396" text-anchor="middle" font-size="13">Razor 產生 HTML</text>
<g class="svg-flow" marker-end="url(#mvc-arrow-m)">
<path d="M106 72v50"/>
<path d="M106 180v50"/>
<path d="M186 252h28"/>
<path d="M216 270h-28"/>
<path d="M113 288v62"/>
<path d="M113 408v52H16V40h22"/>
</g>
<g font-size="12.5" text-anchor="middle">
<circle class="svg-step" cx="106" cy="96" r="11"/><text class="svg-step-text" x="106" y="100.5">1</text>
<circle class="svg-step" cx="106" cy="205" r="11"/><text class="svg-step-text" x="106" y="209.5">2</text>
<circle class="svg-step" cx="201" cy="300" r="11"/><text class="svg-step-text" x="201" y="304.5">3</text>
<circle class="svg-step" cx="113" cy="319" r="11"/><text class="svg-step-text" x="113" y="323.5">4</text>
<circle class="svg-step" cx="64" cy="460" r="11"/><text class="svg-step-text" x="64" y="464.5">5</text>
</g>
<text class="svg-muted" x="124" y="101" font-size="13">HTTP 請求</text>
<text class="svg-muted" x="124" y="210" font-size="13">選出 Action</text>
<text class="svg-muted" x="131" y="324" font-size="13">傳入 Model 物件</text>
<text class="svg-muted" x="30" y="490" font-size="13">HTTP 回應（HTML）送回瀏覽器</text>
</svg>
<figcaption>自撰示意圖：一個請求在 ASP.NET MVC 5 中經過的元件，依編號 1–5 的順序閱讀。</figcaption>
</figure>"""

BINDING_DIAGRAM = """<figure class="figure-panel binding-figure">
<svg class="fig-wide" viewBox="0 0 640 318" role="img" aria-labelledby="mb-svg-title mb-svg-desc">
<title id="mb-svg-title">Model Binding：表單欄位與路由值如何變成 Action 參數</title>
<desc id="mb-svg-desc">POST /Guestbooks/Edit/2 送出表單欄位 Name 與 Content。Model Binding 依名稱把路由值 id 對應到參數 id，把 Name、Content 對應到 GuestbookFormViewModel 參數 input 的同名屬性。表單中的 __RequestVerificationToken 不會繫結到參數，而是由 ValidateAntiForgeryToken 屬性檢查。</desc>
<defs><marker id="mb-arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path class="svg-arrowhead-accent" d="M0 0 10 5 0 10z"/></marker>
<marker id="mb-arrow-dim" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path class="svg-arrowhead" d="M0 0 10 5 0 10z"/></marker></defs>
<text class="svg-subtle" x="0" y="20" font-size="13.5">請求 POST /Guestbooks/Edit/2</text>
<text class="svg-subtle" x="640" y="20" font-size="13.5" text-anchor="end">Action 參數（C#）</text>
<text class="svg-text" x="320" y="20" font-size="14" font-weight="600" text-anchor="middle">Model Binding</text>
<text class="svg-subtle" x="320" y="40" font-size="13.5" text-anchor="middle">依名稱對應</text>
<rect class="svg-box" x="0" y="56" width="256" height="44" rx="8"/>
<text class="svg-subtle" x="14" y="83" font-size="13.5">路由值</text>
<text class="svg-mono" x="70" y="83" font-size="14"><tspan class="svg-text" font-weight="600">id</tspan> = 2</text>
<rect class="svg-box" x="0" y="116" width="256" height="44" rx="8"/>
<text class="svg-subtle" x="14" y="143" font-size="13.5">表單</text>
<text class="svg-mono" x="70" y="143" font-size="14"><tspan class="svg-text" font-weight="600">Name</tspan> = 小明</text>
<rect class="svg-box" x="0" y="176" width="256" height="44" rx="8"/>
<text class="svg-subtle" x="14" y="203" font-size="13.5">表單</text>
<text class="svg-mono" x="70" y="203" font-size="14"><tspan class="svg-text" font-weight="600">Content</tspan> = 你好</text>
<rect class="svg-line" x="0" y="248" width="256" height="48" rx="8" stroke-dasharray="3 4"/>
<text class="svg-subtle" x="14" y="277" font-size="13.5">表單</text>
<text class="svg-mono" x="54" y="277" font-size="13">__RequestVerificationToken</text>
<rect class="svg-model" x="384" y="56" width="256" height="44" rx="8"/>
<text class="svg-mono" x="398" y="83" font-size="14"><tspan class="svg-ink-controller">int</tspan> <tspan class="svg-text" font-weight="600">id</tspan> = 2</text>
<rect class="svg-model" x="384" y="116" width="256" height="104" rx="8"/>
<text class="svg-mono" x="398" y="139" font-size="13"><tspan class="svg-ink-model">GuestbookFormViewModel</tspan> input</text>
<line class="svg-line" x1="398" y1="150" x2="626" y2="150"/>
<text class="svg-mono" x="398" y="176" font-size="14">.<tspan class="svg-text" font-weight="600">Name</tspan> = "小明"</text>
<text class="svg-mono" x="398" y="203" font-size="14">.<tspan class="svg-text" font-weight="600">Content</tspan> = "你好"</text>
<rect class="svg-line" x="384" y="248" width="256" height="66" rx="8" stroke-dasharray="3 4"/>
<text class="svg-mono" x="398" y="274" font-size="13.5">[ValidateAntiForgeryToken]</text>
<text class="svg-subtle" x="398" y="298" font-size="13.5">檢查權杖，不繫結到參數</text>
<g class="svg-flow-accent" marker-end="url(#mb-arrow)">
<path d="M258 78H380"/>
<path d="M258 138C320 138 320 172 380 172"/>
<path d="M258 198C320 198 320 199 380 199"/>
</g>
<path class="svg-flow" d="M258 272H380" stroke-dasharray="4 4" marker-end="url(#mb-arrow-dim)"/>
</svg>
<svg class="fig-tall" viewBox="0 0 320 540" role="img" aria-labelledby="mb-svg-title-m mb-svg-desc-m">
<title id="mb-svg-title-m">Model Binding：表單欄位與路由值如何變成 Action 參數（直式）</title>
<desc id="mb-svg-desc-m">上方是 POST /Guestbooks/Edit/2 的路由值 id 與表單欄位 Name、Content；Model Binding 依名稱對應後，下方是 Action 參數 int id 與 GuestbookFormViewModel input 的 Name、Content 屬性。__RequestVerificationToken 不會繫結，而是由 ValidateAntiForgeryToken 檢查。</desc>
<defs><marker id="mb-arrow-m" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path class="svg-arrowhead-accent" d="M0 0 10 5 0 10z"/></marker></defs>
<text class="svg-subtle" x="0" y="16" font-size="13">請求 POST /Guestbooks/Edit/2</text>
<rect class="svg-box" x="0" y="28" width="320" height="40" rx="8"/>
<text class="svg-subtle" x="14" y="53" font-size="13">路由值</text>
<text class="svg-mono" x="74" y="53" font-size="13.5"><tspan class="svg-text" font-weight="600">id</tspan> = 2</text>
<rect class="svg-box" x="0" y="76" width="320" height="40" rx="8"/>
<text class="svg-subtle" x="14" y="101" font-size="13">表單</text>
<text class="svg-mono" x="74" y="101" font-size="13.5"><tspan class="svg-text" font-weight="600">Name</tspan> = 小明</text>
<rect class="svg-box" x="0" y="124" width="320" height="40" rx="8"/>
<text class="svg-subtle" x="14" y="149" font-size="13">表單</text>
<text class="svg-mono" x="74" y="149" font-size="13.5"><tspan class="svg-text" font-weight="600">Content</tspan> = 你好</text>
<rect class="svg-line" x="0" y="172" width="320" height="40" rx="8" stroke-dasharray="3 4"/>
<text class="svg-subtle" x="14" y="197" font-size="13">表單</text>
<text class="svg-mono" x="54" y="197" font-size="13">__RequestVerificationToken</text>
<path class="svg-flow-accent" d="M150 222V270" marker-end="url(#mb-arrow-m)"/>
<text class="svg-text" x="168" y="244" font-size="14" font-weight="600">Model Binding</text>
<text class="svg-subtle" x="168" y="264" font-size="13">依名稱對應</text>
<text class="svg-subtle" x="0" y="298" font-size="13">Action 參數（C#）</text>
<rect class="svg-model" x="0" y="310" width="320" height="40" rx="8"/>
<text class="svg-mono" x="14" y="335" font-size="13.5"><tspan class="svg-ink-controller">int</tspan> <tspan class="svg-text" font-weight="600">id</tspan> = 2</text>
<rect class="svg-model" x="0" y="358" width="320" height="100" rx="8"/>
<text class="svg-mono" x="14" y="382" font-size="13"><tspan class="svg-ink-model">GuestbookFormViewModel</tspan> input</text>
<line class="svg-line" x1="14" y1="394" x2="306" y2="394"/>
<text class="svg-mono" x="14" y="420" font-size="13.5">.<tspan class="svg-text" font-weight="600">Name</tspan> = "小明"</text>
<text class="svg-mono" x="14" y="446" font-size="13.5">.<tspan class="svg-text" font-weight="600">Content</tspan> = "你好"</text>
<rect class="svg-line" x="0" y="470" width="320" height="64" rx="8" stroke-dasharray="3 4"/>
<text class="svg-mono" x="14" y="496" font-size="13">[ValidateAntiForgeryToken]</text>
<text class="svg-subtle" x="14" y="520" font-size="13">檢查權杖，不繫結到參數（虛線框）</text>
</svg>
<figcaption>靜態示意圖，對應範例專案 <code>GuestbooksController</code> 的 <code>Edit(int id, GuestbookFormViewModel input)</code>。Model Binding 不會查詢資料庫，只是依名稱建立參數。</figcaption>
</figure>"""


# ---------------------------------------------------------------------------
# 首頁書架（Bookshelf，Design V3.0）：五個學習階段＝同一系列的五冊書
# 資料仍來自 journey_stages(curriculum.yaml)；章節目錄由 curriculum 的單元與本次建置收錄的文章產生，
# 正式站只連到已發布文章，未發布單元只顯示 curriculum 的單元名稱與「尚未發布」（與學習路線頁相同）。
# 封面圖形是自撰 SVG（新包浩斯幾何：圓、方、三角），不含文字；.ba-fill 用封面強調色，.ba-sig 是系列共用的訊號色。
# ---------------------------------------------------------------------------
BOOK_ART = {
    # 物件導向：一個類別（欄位／方法三格）產生兩個物件（實心圓）
    "oop": '<rect x="6" y="8" width="44" height="64"/><path d="M6 29h44M6 50h44"/>'
           '<path class="ba-thin" d="M50 25 76 22M50 55 76 58"/>'
           '<circle class="ba-sig" cx="92" cy="22" r="14"/><circle class="ba-fill" cx="92" cy="58" r="14"/>',
    # Web：用戶端（圓）送出 Request，伺服器（實心方塊）回傳 Response
    "web": '<circle cx="22" cy="40" r="16"/><rect class="ba-fill" x="84" y="8" width="30" height="64"/>'
           '<path d="M42 30h30"/><path class="ba-sig" d="m70 23 11 7-11 7z"/>'
           '<path d="M82 50H52"/><path class="ba-head" d="m54 43-11 7 11 7z"/>',
    # MVC：Controller（三角形）協調 Model（方形）與 View（圓形），形狀不同，不只靠顏色
    "mvc": '<path class="ba-thin" d="M60 24 23 61M60 24l37 37M23 61h74"/>'
           '<path class="ba-sig" d="M60 3 75 29H45z"/><rect class="ba-fill" x="9" y="47" width="28" height="28"/>'
           '<circle cx="97" cy="61" r="14"/>',
    # 資料存取：資料庫（圓柱）與資料表；標色的一列代表追蹤中、等待 SaveChanges 的資料
    "data-access": '<ellipse cx="28" cy="14" rx="22" ry="7"/><path d="M6 14v50c0 4 10 7 22 7s22-3 22-7V14"/>'
                   '<path class="ba-thin" d="M6 31c0 4 10 7 22 7s22-3 22-7M6 48c0 4 10 7 22 7s22-3 22-7"/>'
                   '<rect class="ba-sig" x="64" y="40" width="50" height="15"/>'
                   '<rect x="64" y="10" width="50" height="60"/><path d="M64 25h50M64 40h50M64 55h50M82 10v60"/>',
    # 比較與實作：三層式（水平分層）與 MVC（垂直分工）並排，下方的半圓是整合起來的成品
    "comparisons": '<rect x="6" y="6" width="44" height="14"/><rect x="6" y="24" width="44" height="14"/>'
                   '<rect class="ba-fill" x="6" y="42" width="44" height="14"/>'
                   '<rect x="70" y="6" width="44" height="50"/><path d="M84.7 6v50M99.3 6v50"/>'
                   '<path class="ba-thin" d="M6 76h108"/><path class="ba-sig" d="M44 76a16 16 0 0 1 32 0z"/>',
}
BOOK_ART_DEFAULT = '<rect x="10" y="10" width="100" height="60"/><path d="M10 30h100M10 50h100"/>'


def book_toc(st: dict, ctx: dict) -> str:
    """右頁的章節目錄：已收錄（正式站＝已發布）的單元是真正的連結，其餘只列 curriculum 的單元名稱。"""
    rows = []
    for i, l in enumerate(st["units"], 1):
        lid = l["id"]
        if lid in ctx["included_ids"]:
            title = ctx["included"][lid].meta.get("title") or l["title"]
            rows.append(f'<li><a class="toc-link" href="{LESSON_DIR}/{esc(lid)}.html" data-unit="{esc(lid)}">'
                        f'<span class="toc-n" aria-hidden="true">{i}</span><span class="toc-t">{esc(title)}</span>'
                        '<span class="toc-go" aria-hidden="true">→</span></a></li>')
        else:
            label = "尚未發布" if lid in ctx["by_id"] else "規劃中"
            rows.append(f'<li class="is-off"><span class="toc-link"><span class="toc-n" aria-hidden="true">{i}</span>'
                        f'<span class="toc-t">{esc(l["title"])}</span><span class="toc-state">{label}</span></span></li>')
    return '<ol class="toc-list">' + "".join(rows) + "</ol>"


def book_html(st: dict, ctx: dict) -> str:
    """一冊書，三個各自獨立的操作（不巢狀）：
    1. button.book-toggle：翻開／闔上；內含的立體書（封面、書脊、書頁厚度、封底）全部是裝飾（aria-hidden）。
    2. div.book-spread：攤開後的左頁（冊數、書名、簡介、幾何圖）與右頁（章節目錄連結、闔上按鈕）；闔上時 inert。
    3. a.book-stage：書本下方的「前往學習階段」，連到 learn.html 的對應階段。"""
    num = st["num"]
    n = int(num)
    art = BOOK_ART.get(st["art"], BOOK_ART_DEFAULT)
    units = len(st["units"])
    zh, en = esc(st["zh"]), esc(st["en"])
    spread_id = f"book-{st['anchor']}"
    svg = f'<svg class="{{cls}}" viewBox="0 0 120 80" preserveAspectRatio="xMinYMid meet" focusable="false" aria-hidden="true">{art}</svg>'
    return (
        f'<li class="book-item t-{esc(st["color"])} vol-{num}" data-stage="{num}">'
        '<div class="book">'
        f'<button class="book-toggle" type="button" aria-expanded="false" aria-controls="{spread_id}">'
        f'<span class="visually-hidden">第 {n} 冊《{zh}》：翻開章節目錄</span>'
        '<span class="book-obj" aria-hidden="true">'
        '<span class="book-back"></span>'
        '<span class="book-spine"><span class="spine-band"></span></span>'
        '<span class="book-edge"></span>'
        '<span class="book-pages"></span>'
        '<span class="book-hinge">'
        '<span class="book-cover"><span class="bc-text">'
        '<span class="bc-brand">ARCHITECT</span>'
        f'<span class="bc-vol">Vol.<span class="bc-num">{num}</span></span>'
        + svg.format(cls="bc-art") +
        f'<span class="bc-title" lang="en">{en}</span>'
        '</span></span>'
        '<span class="book-inside"></span>'
        '</span></span></button>'
        f'<div class="book-spread" id="{spread_id}" role="group" aria-label="第 {n} 冊《{zh}》章節目錄" inert>'
        '<div class="page page-left">'
        f'<p class="pl-vol">Vol. <span class="pl-num">{num}</span></p>'
        f'<h3 class="pl-title">{zh}</h3>'
        f'<p class="pl-en" lang="en">{en}</p>'
        f'<p class="pl-blurb">{esc(st["blurb"])}</p>'
        + svg.format(cls="pl-art") +
        '</div>'
        '<div class="page page-right">'
        '<h4 class="pr-title">目錄</h4>'
        + book_toc(st, ctx) +
        # 「闔上」放在目錄之後：視覺位置（頁尾）與 Tab 順序一致，Tab 先進入章節
        '<p class="pr-foot"><button class="book-close" type="button"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M6 6l12 12M18 6 6 18" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'
        f'闔上<span class="visually-hidden">第 {n} 冊</span></button></p>'
        '</div></div>'
        '</div>'
        '<div class="book-caption">'
        f'<span class="book-zh">{zh}</span><span class="book-units">{units} 個單元</span>'
        f'<a class="book-stage" href="learn.html#stage-{st["anchor"]}">前往學習階段<span class="visually-hidden">：{zh}</span>'
        ' <span class="arrow" aria-hidden="true">→</span></a>'
        '</div></li>')


def build_index_body(ctx: dict, stats: dict, labs: dict, mode: str) -> str:
    """首頁（Phase 4.2 減法版）：Hero、五個學習階段、互動學習、知識庫四個區塊；
    內部資訊（開發批次、Phase 編號、ID 範圍、資料檔名）不出現在首頁。"""
    curriculum = ctx["curriculum"]
    order = ctx["order"]
    first = order[0] if order else None
    start_href = f"{LESSON_DIR}/{first}.html" if first else "learn.html"
    published_note = ""
    if mode == "production" and not ctx["included"]:
        published_note = ('<p class="notice" role="note">正式站目前還沒有已發布的文章：文章經使用者審核發布後，'
                          '學習路線、知識庫與搜尋會自動出現內容。</p>')
    groups = chapter_groups(curriculum)
    # 首頁文案描述預設章節（目前唯一的 Chapter 08）；其他章節只多一個書架，不改變首頁設計
    default_id = curriculum.get("default_chapter")
    default_units = [l for l in curriculum.get("lessons", []) if default_id in (None, l.get("chapter"))]
    n_units = len(default_units) if default_units else len(curriculum.get("lessons", []))
    parts = [
        '<main id="main" tabindex="-1" class="home">',
        # ---------------- Hero
        '<section class="hero" aria-labelledby="hero-title"><div class="container">',
        '<h1 id="hero-title" class="display" lang="en">From Objects<br>to Architecture.</h1>',
        '<div class="hero-grid">',
        '<div class="hero-copy">',
        f'<p class="hero-sub">{esc(BRAND["zh"])}</p>',
        '<p class="hero-lede">寫給已經會一點 HTML、SQL 與程式語法，但還沒掌握物件導向與 Web 架構的人。'
        '先理解「為什麼」，再學「怎麼寫」：從類別與物件一路走到 ASP.NET MVC 5 的請求流程，'
        '最後完成一個 Guestbook 留言板。</p>',
        '<div class="hero-actions">',
        f'<a class="btn btn-primary btn-lg" href="{start_href}">開始學習 <span class="arrow" aria-hidden="true">→</span></a>',
        '<a class="btn btn-lg" href="explore.html">探索知識庫</a>',
        '</div>',
        '<p class="hero-meta"><span>ASP.NET MVC 5</span><span>.NET Framework 4.8</span><span>Entity Framework 6</span></p>',
        '</div>',
        MVC_DIAGRAM,
        '</div></div></section>',
    ]
    # ---------------- 學習路線（五個階段）
    parts.append('<section class="home-section" id="journey" aria-labelledby="journey-title"><div class="container">')
    parts.append(published_note)
    parts.append(
        '<header class="home-head"><h2 id="journey-title">五冊書，<br>從物件走到架構</h2>'
        f'<div><p>{n_units} 個單元分成五冊：先打好物件導向與 HTTP 的基礎，再進入 MVC 與資料存取，'
        '最後用一個留言板整合所學。翻開一冊，就能看到它的章節目錄。</p>'
        '<p class="home-head-actions"><a class="text-link" href="learn.html">查看完整學習路線 <span class="arrow" aria-hidden="true">→</span></a></p>'
        '</div></header>')
    # Bookshelf：五個學習階段以五冊書呈現（取代 Phase 4.2 的階段列表，不重複列出）
    if len(groups) <= 1:
        stages = groups[0][1] if groups else []
        parts.append('<ol class="bookshelf" aria-label="五個學習階段">' + "".join(book_html(st, ctx) for st in stages) + "</ol>")
    else:
        # 多章節：每章一個書架，書架前加章節標題（單一章節時輸出與 V1.0 完全相同）
        for ch, stages in groups:
            head = esc(chapter_heading(ch))
            hid = f'shelf-{esc(str(ch["id"]).lower())}'
            parts.append(f'<h3 class="shelf-chapter" id="{hid}">{head}</h3>'
                         f'<ol class="bookshelf" aria-labelledby="{hid}">' + "".join(book_html(st, ctx) for st in stages) + "</ol>")
    parts.append("</div></section>")
    # ---------------- 互動學習（規劃中；不列出每個實驗、不寫開發批次）
    lab_list = labs.get("labs", [])
    n_labs = f"{len(lab_list)} 個互動實驗" if lab_list else "互動實驗"
    parts.append(
        '<section class="home-section" id="interactive" aria-labelledby="interactive-title"><div class="container">'
        '<div class="interactive-grid"><div class="interactive-copy">'
        '<h2 id="interactive-title">看見程式碼<br>在做什麼</h2>'
        '<p>物件導向與 MVC 最難的地方，是很多事情「看不見」：表單欄位怎麼變成 Action 參數、一個請求經過哪些元件。'
        '互動實驗會把這些過程畫成可以逐步操作的圖。</p>'
        f'<p class="status-line"><strong>規劃中</strong><span>{n_labs}還不能操作。實驗會以 JavaScript 模擬，瀏覽器中不會執行 C#。</span></p>'
        '<a class="text-link" href="lab.html">查看實驗規劃 <span class="arrow" aria-hidden="true">→</span></a>'
        '</div>' + BINDING_DIAGRAM + '</div></div></section>')
    # ---------------- 知識庫（LLM Wiki）
    st = stats
    g = st["code_groups"]
    ev = st["evidence"]
    ev_steps = sum(e["passed"] for e in ev.values())
    ev_total = sum(e["steps"] for e in ev.values())
    parts.append(
        '<section class="home-section" id="llm-wiki" aria-labelledby="wiki-title"><div class="container">'
        '<header class="home-head"><h2 id="wiki-title">一座可以追溯的<br>知識庫</h2>'
        '<div><p>內容先整理成 Wiki，再由程式產生這個網站：課程單元講主線，概念頁拆出反覆出現的子題，'
        '每個主張都附來源，每段程式碼都標示是否實際驗證過。</p>'
        '<p class="home-head-actions"><a class="text-link" href="explore.html">瀏覽知識庫 <span class="arrow" aria-hidden="true">→</span></a>'
        '<a class="text-link" href="sources.html">來源與驗證方式 <span class="arrow" aria-hidden="true">→</span></a></p></div></header>'
        '<dl class="figures" id="stats">'
        f'<div><dt>Wiki 文章</dt><dd>{st["articles"]}</dd><dd class="fig-note">課程單元 {st["lessons_written"]}、概念頁 {st["concepts"]}</dd></div>'
        f'<div><dt>已吸收的教學來源</dt><dd>{st["sources_absorbed"]}</dd><dd class="fig-note">無法取得的來源另列於來源頁</dd></div>'
        f'<div><dt>C# / Razor 程式碼已驗證</dt><dd>{g["verified"]}<span class="of">/ {st["code_total"]}</span></dd>'
        '<dd class="fig-note">其餘標示為示意或片段</dd></div>'
        f'<div><dt>範例專案實測步驟</dt><dd>{ev_steps}<span class="of">/ {ev_total}</span></dd><dd class="fig-note">HTTP 與瀏覽器實測</dd></div>'
        '</dl>'
        '<p class="stats-note">數字在建置時由資料計算；程式碼數量涵蓋全部 Wiki 文章。</p>'
        '</div></section>')
    parts.append("</main>")
    return "\n".join(p for p in parts if p)


# ---------------------------------------------------------------------------
# 學習路線頁
# ---------------------------------------------------------------------------
def _short(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1] + "…"


def _fit(text: str, px: float, size: float = 13) -> str:
    """依估計字寬（中文 1em、英數約 0.56em）截斷 SVG 文字，避免超出節點。"""
    def w(ch: str) -> float:
        return size * (0.56 if ord(ch) < 0x2E80 else 1.0)
    if sum(w(c) for c in text) <= px:
        return text
    out, used = "", w("…")
    for c in text:
        if used + w(c) > px:
            break
        out += c
        used += w(c)
    return out.rstrip() + "…"


def _unit_item(l: dict, ctx: dict, levels: dict) -> str:
    lid = l["id"]
    pre_ids = l.get("prerequisites") or []
    pre = "、".join(title_link(p, ctx, "") for p in pre_ids)
    if lid in ctx["included_ids"]:
        art = ctx["included"][lid]
        head = (f'<a class="unit-link" href="{LESSON_DIR}/{esc(lid)}.html"><span class="unit-id">{esc(lid)}</span>'
                f'<span class="unit-title">{esc(art.meta.get("title"))}</span></a>')
        off = ""
    else:
        label = "尚未發布" if lid in ctx["by_id"] else "規劃中"
        head = (f'<span class="unit-link is-off"><span class="unit-id">{esc(lid)}</span>'
                f'<span class="unit-title">{esc(l["title"])}</span><span class="unit-state">{label}</span></span>')
        off = " is-off"
    # Phase 4.2：先修以文章名稱呈現（「建議先學：封裝與抽象」），不顯示系統計算的先修層級
    pre_html = f'<p class="unit-pre">建議先學：{pre}</p>' if pre else ""
    return (f'<li class="unit{off}" id="unit-{esc(lid)}"><span class="unit-node" data-progress-slot="{esc(lid)}" aria-hidden="true"></span>'
            f'<div class="unit-body">{head}<p class="unit-scope">{esc(l.get("scope", ""))}</p>{pre_html}</div></li>')


def _graph_svg(ctx: dict) -> str:
    """先修關係圖：欄＝分類（track），列＝先修層級；箭頭由先修單元指向後續單元。"""
    curriculum = ctx["curriculum"]
    lessons = curriculum.get("lessons", [])
    tracks = [t for t in curriculum.get("tracks", []) if any(l["track"] == t["id"] for l in lessons)]
    levels = lesson_levels(curriculum)
    n_levels = (max(levels.values()) + 1) if levels else 1
    # Phase 4.2：不顯示 L01… 層級標籤與節點內的 ID；節點只寫單元名稱，SVG 以原尺寸（1:1）顯示，窄螢幕水平捲動
    node_w, node_h, col_w, row_h, label_w, head_h = 148, 44, 172, 68, 8, 52
    # 同一分類、同一層若有多個單元，該分類就占多個子欄
    sub_cols: dict[str, int] = {}
    slot: dict[str, int] = {}
    for t in tracks:
        counts: dict[int, int] = {}
        for l in lessons:
            if l["track"] == t["id"]:
                lv = levels[l["id"]]
                slot[l["id"]] = counts.get(lv, 0)
                counts[lv] = counts.get(lv, 0) + 1
        sub_cols[t["id"]] = max(counts.values()) if counts else 1
    col_x: dict[str, int] = {}
    x = label_w
    for t in tracks:
        col_x[t["id"]] = x
        x += sub_cols[t["id"]] * col_w
    width = x
    height = head_h + n_levels * row_h + 8
    pos = {}
    for l in lessons:
        px = col_x[l["track"]] + slot[l["id"]] * col_w + (col_w - node_w) / 2
        py = head_h + levels[l["id"]] * row_h + (row_h - node_h) / 2
        pos[l["id"]] = (px, py)
    svg = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="group" aria-labelledby="route-graph-title route-graph-desc">',
           '<title id="route-graph-title">課程單元的先修關係圖</title>',
           '<desc id="route-graph-desc">每一欄是一個分類，越下方的單元需要越多先修；箭頭由先修單元指向後續單元。下方表格提供相同資訊。</desc>',
           '<defs><marker id="route-arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">'
           '<path class="svg-arrowhead" d="M0 0 10 5 0 10z"/></marker></defs>']
    for lv in range(n_levels):
        y = head_h + lv * row_h
        svg.append(f'<line class="graph-row" x1="0" y1="{y}" x2="{width}" y2="{y}"/>')
    for t in tracks:
        cx = col_x[t["id"]]
        w = sub_cols[t["id"]] * col_w
        svg.append(f'<g class="t-{esc(t["id"])}"><text class="graph-col-label" x="{cx + (col_w - node_w) / 2:.0f}" y="22">{esc(_fit(t["title"], col_w * sub_cols[t["id"]] - 30, 14))}</text>'
                   f'<line class="graph-col-rule" x1="{cx + (col_w - node_w) / 2:.0f}" y1="34" x2="{cx + w - (col_w - node_w) / 2:.0f}" y2="34"/></g>')
    # 連線：先在來源欄向下，到目標上方的間隙再水平轉向，最後向下進入目標；同一目標的多條連線錯開入口
    incoming: dict[str, list[str]] = {}
    for l in lessons:
        for p in l.get("prerequisites") or []:
            if p in pos:
                incoming.setdefault(l["id"], []).append(p)
    for tgt, srcs in incoming.items():
        srcs = sorted(srcs, key=lambda s: pos[s][0])
        n = len(srcs)
        for i, s in enumerate(srcs):
            sx = pos[s][0] + node_w / 2
            sy = pos[s][1] + node_h
            tx = pos[tgt][0] + node_w / 2 + (i - (n - 1) / 2) * 22
            ty = pos[tgt][1] - 2
            if abs(sx - tx) < 1:
                d = f"M{sx:.0f} {sy:.0f}V{ty:.0f}"
            else:
                gy = pos[tgt][1] - (row_h - node_h) / 2 + (i - (n - 1) / 2) * 4
                r = 8
                dirx = 1 if tx > sx else -1
                d = (f"M{sx:.0f} {sy:.0f}V{gy - r:.0f}Q{sx:.0f} {gy:.0f} {sx + dirx * r:.0f} {gy:.0f}"
                     f"H{tx - dirx * r:.0f}Q{tx:.0f} {gy:.0f} {tx:.0f} {gy + r:.0f}V{ty:.0f}")
            svg.append(f'<path class="graph-edge" d="{d}" marker-end="url(#route-arrow)"/>')
    for l in lessons:
        x0, y0 = pos[l["id"]]
        on = l["id"] in ctx["included_ids"]
        title = lesson_label(l["id"], ctx) if on else l["title"]
        pre = "、".join(l.get("prerequisites") or []) or "無"
        pre = "、".join(lesson_label(x, ctx) or x for x in (l.get("prerequisites") or [])) or "無"
        tip = f'{title}（建議先學：{pre}）' + ("" if on else "，尚未發布")
        node = (f'<rect class="gn-box" x="{x0:.0f}" y="{y0:.0f}" width="{node_w}" height="{node_h}" rx="6"/>'
                + ("" if not on else f'<rect class="gn-bar" x="{x0:.0f}" y="{y0 + 10:.0f}" width="2.5" height="{node_h - 20}" rx="1"/>')
                + f'<text class="gn-title" x="{x0 + 14:.0f}" y="{y0 + node_h / 2 + 5:.0f}">{esc(_fit(title, node_w - 24, 14))}</text>')
        cls = f'graph-node t-{esc(l["track"])}' + ("" if on else " is-off")
        if on:
            svg.append(f'<g class="{cls}"><a href="{LESSON_DIR}/{esc(l["id"])}.html" aria-label="{esc(tip)}"><title>{esc(tip)}</title>{node}</a></g>')
        else:
            svg.append(f'<g class="{cls}"><title>{esc(tip)}</title>{node}</g>')
    svg.append("</svg>")
    return "".join(svg)


def _stage_item(st: dict, ctx: dict, levels: dict) -> str:
    return (f'<li class="stage t-{esc(st["color"])}" id="stage-{st["anchor"]}">'
            f'<div class="stage-head"><span class="stage-num" aria-hidden="true">{st["num"]}</span>'
            f'<h3><span class="visually-hidden">第 {int(st["num"])} 階段：</span>{esc(st["zh"])}</h3>'
            f'<p>{esc(st["blurb"])}</p></div>'
            '<ol class="units">' + "".join(_unit_item(l, ctx, levels) for l in st["units"]) + "</ol></li>")


def build_learn_body(ctx: dict, mode: str) -> str:
    curriculum = ctx["curriculum"]
    lessons = curriculum.get("lessons", [])
    tracks = [t for t in curriculum.get("tracks", []) if any(l["track"] == t["id"] for l in lessons)]
    levels = lesson_levels(curriculum)
    groups = chapter_groups(curriculum)
    d01_pre = "、".join(lesson_label(x, ctx) for x in next((l.get("prerequisites") or [] for l in lessons if l["id"] == "D01"), []))
    example = (f"例如「{lesson_label('D01', ctx)}」只需要先學「{d01_pre}」。" if d01_pre else "")
    parts = [
        '<main id="main" tabindex="-1" class="learn">',
        '<header class="page-head"><div class="container">',
        '<h1>學習路線</h1>',
        f'<p class="lede">由上往下是建議的閱讀順序；先修關係圖則標出單元之間真正的依賴。兩者不一定相同，{esc(example)}</p>',
        '<ul class="page-toc"><li><a href="#reading-order">閱讀順序</a></li>'
        '<li><a href="#prereq-graph">先修關係圖</a></li><li><a href="#prereq-table">單元一覽表</a></li></ul>',
        '</div></header>',
        '<section class="learn-section" id="reading-order" aria-labelledby="order-title"><div class="container">',
        '<h2 id="order-title" class="visually-hidden">閱讀順序</h2>',
    ]
    multi = len(groups) > 1
    for ch, stages in groups:
        if multi:
            parts.append(f'<h3 class="stages-chapter" id="chapter-{esc(str(ch["id"]).lower())}">{esc(chapter_heading(ch))}</h3>')
        parts.append('<ol class="stages">')
        parts += [_stage_item(st, ctx, levels) for st in stages]
        parts.append("</ol>")
    if not groups:
        parts.append('<ol class="stages">')
        parts.append("</ol>")
    parts[-1] = "</ol></div></section>"
    legend = "".join(f'<span class="t-{esc(t["id"])}"><span class="sw" aria-hidden="true"></span>{esc(t["title"])}</span>' for t in tracks)
    parts.append(
        '<section class="learn-section" id="prereq-graph" aria-labelledby="graph-title"><div class="container">'
        '<h2 id="graph-title">先修關係圖</h2>'
        '<p class="learn-intro">每一欄是一個分類，越下方的單元需要越多先修。箭頭從先修單元指向後續單元；點選單元可以開啟文章。</p>'
        f'<p class="legend">{legend}<span><span class="sw sw-off" aria-hidden="true"></span>虛線：尚未發布</span></p>'
        '<div class="graph-scroll" tabindex="0" role="region" aria-label="先修關係圖（窄螢幕可水平捲動）">' + _graph_svg(ctx) + "</div>"
        '</div></section>')
    rows = []
    for l in lessons:
        pre = "、".join(title_link(p, ctx, "") for p in (l.get("prerequisites") or [])) or "—"
        if l["id"] in ctx["included_ids"]:
            art = ctx["included"][l["id"]]
            name = f'<a href="{LESSON_DIR}/{esc(l["id"])}.html">{esc(art.meta.get("title"))}</a>'
        else:
            label = "尚未發布" if l["id"] in ctx["by_id"] else "規劃中"
            name = f'{esc(l["title"])}<span class="unit-state">{label}</span>'
        rows.append(f'<tr><th scope="row">{esc(l["id"])}</th><td>{name}</td><td>{esc(track_title(l["track"], curriculum))}</td>'
                    f'<td>{esc(l.get("scope", ""))}</td><td>{pre}</td></tr>')
    parts.append(
        '<section class="learn-section" id="prereq-table" aria-labelledby="table-title"><div class="container">'
        '<h2 id="table-title">單元一覽表</h2>'
        '<p class="learn-intro">與關係圖相同的資訊，以表格呈現。</p>'
        '<div class="table-wrap"><table class="prereq-table"><thead><tr><th scope="col">單元</th><th scope="col">名稱</th><th scope="col">分類</th>'
        '<th scope="col">範圍</th><th scope="col">建議先學</th></tr></thead><tbody>'
        + "".join(rows) + "</tbody></table></div></div></section>")
    parts.append("</main>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# 知識庫頁
# ---------------------------------------------------------------------------
def build_explore_body(ctx: dict, graph: dict, mode: str) -> str:
    curriculum = ctx["curriculum"]
    included = ctx["included"]
    parts = ['<main id="main" tabindex="-1" class="explore">',
             page_head("知識庫", "依分類瀏覽課程單元與概念頁。概念頁把多篇文章都會用到的子題獨立出來，例如 Model Binding。"),
             '<div class="container">']
    if not included:
        parts.append('<div class="section"><div class="empty-state"><strong>目前沒有可瀏覽的文章</strong>'
                     + ("正式站只顯示經使用者審核發布的文章；目前尚無已發布文章。" if mode == "production" else "Wiki 中還沒有文章。")
                     + '</div></div>')
    else:
        parts.append('<div class="explore-tools" data-requires-js><label class="visually-hidden" for="kb-filter">篩選文章</label>'
                     '<input id="kb-filter" type="search" placeholder="輸入關鍵字篩選，例如 Controller" autocomplete="off">'
                     '<div class="filter-group" role="group" aria-label="文章類型">'
                     '<button type="button" class="filter-btn" data-kind="all" aria-pressed="true">全部</button>'
                     '<button type="button" class="filter-btn" data-kind="lesson" aria-pressed="false">課程單元</button>'
                     '<button type="button" class="filter-btn" data-kind="concept" aria-pressed="false">概念頁</button></div>'
                     f'<p class="stats-note" id="kb-count" role="status" aria-live="polite">共 {len(included)} 篇</p></div>'
                     '<p class="empty-state kb-empty" id="kb-empty" hidden><strong>沒有符合的文章</strong>請換個關鍵字，或切回「全部」。</p>')
    # 分類區段永遠輸出，讓 #cat-<分類> 錨點在正式站也有效
    for t in curriculum.get("tracks", []):
        tid = t["id"]
        arts = [included[l["id"]] for l in curriculum.get("lessons", []) if l["track"] == tid and l["id"] in included]
        arts += sorted((a for a in included.values() if a.meta.get("kind") == "concept" and article_track(a, curriculum) == tid),
                       key=lambda a: a.id)
        parts.append(f'<section class="kb-section t-{esc(tid)}" id="cat-{esc(tid)}" aria-labelledby="cat-h-{esc(tid)}">'
                     f'<div class="kb-section-head"><h2 id="cat-h-{esc(tid)}"><span class="dot" aria-hidden="true"></span> {esc(t["title"])}</h2>'
                     f'<p>{esc(TRACK_BLURB.get(tid, ""))}</p></div>')
        if not arts:
            parts.append('<p class="stats-note">這個分類目前沒有可讀的文章。</p></section>')
            continue
        parts.append('<div class="kb-grid">')
        for a in arts:
            parts.append(kb_card(a, ctx))
        parts.append("</div></section>")
    # 知識關聯圖資料入口（完整視覺化為 Phase 5）
    parts.append(
        '<section class="graph-entry" id="graph" aria-labelledby="graph-entry-title"><div>'
        '<h2 id="graph-entry-title">知識關聯圖</h2></div><div>'
        '<p class="status-line"><strong>規劃中</strong><span>互動式的關聯圖還不能使用。每篇文章底部的「知識關聯」已列出先修、相關與引用它的頁面。</span></p>'
        f'<p><a class="text-link" href="assets/graph.json">下載關聯圖資料（JSON，{len(graph["nodes"])} 個節點）</a></p></div></section>')
    parts.append("</div></main>")
    return "\n".join(parts)


def kb_card(a: W.Article, ctx: dict) -> str:
    """Phase 4.2：每篇只列類型、標題與摘要；先修、相關、引用與來源都在文章頁底部，不在列表重複。
    概念頁的內部 ID（K-…）不顯示，但仍可用來篩選（data-search）。"""
    m = a.meta
    kind = m.get("kind")
    search = " ".join([a.id, str(m.get("title", "")), str(m.get("summary", "")), " ".join(map(str, m.get("tags") or []))])
    label = f"課程單元 {esc(a.id)}" if kind == "lesson" else "概念頁"
    return (f'<article class="kb-card" data-kind="{esc(kind)}" data-search="{esc(search)}">'
            f'<p class="kb-id">{label}</p>'
            f'<h3><a href="{LESSON_DIR}/{esc(a.id)}.html">{esc(m.get("title"))}</a></h3>'
            f'<p class="kb-sum">{esc(m.get("summary"))}</p></article>')


# ---------------------------------------------------------------------------
# Interactive Lab 規劃頁
# ---------------------------------------------------------------------------
def build_lab_body(ctx: dict, labs: dict) -> str:
    spec = labs.get("spec", {})
    parts = ['<main id="main" tabindex="-1">',
             page_head("互動實驗", "這裡列出規劃中的互動實驗：把看不見的過程畫成可以逐步操作的圖。實驗目前都還不能操作。",
                       '<p class="sim-note"><strong>教學模擬</strong>實驗以 JavaScript 模擬，不是真實的 C# 執行環境。</p>'),
             '<div class="container">',
             '<section class="section" aria-labelledby="boundary-title"><h2 id="boundary-title">模擬與真實執行的界線</h2>'
             '<div class="boundary">'
             '<div class="t-controller"><h3>瀏覽器中的實驗（JavaScript 模擬）</h3><ul>'
             '<li>只播放預先寫好的教學步驟，或依簡化規則計算結果。</li>'
             '<li>不會編譯或執行 C#，不連線 ASP.NET、IIS 或 SQL Server。</li>'
             '<li>每個實驗畫面都會固定顯示「教學模擬」標示。</li></ul></div>'
             '<div class="t-view"><h3>真實 C# 驗證（範例專案）</h3><ul>'
             '<li>範例程式以 .NET Framework 4.8、MSBuild 實際建置。</li>'
             '<li>HTTP 行為以 IIS Express 實測，前端行為以瀏覽器實測。</li>'
             '<li>模擬中的步驟與數值都取自這些實測紀錄，不自行編造。</li></ul></div>'
             '</div></section>',
             '<section class="section" aria-labelledby="labs-title"><h2 id="labs-title">實驗清單</h2><ol class="lab-list">']
    for i, lab in enumerate(labs.get("labs", []), 1):
        lessons = "、".join(title_link(x, ctx, "") for x in lab.get("lessons") or []) or "全站"
        inter = "".join(f"<li>{esc(x)}</li>" for x in lab.get("interactions") or [])
        parts.append(f'<li class="lab-card" id="lab-{esc(lab["id"])}"><span class="lab-num" aria-hidden="true">{i:02d}</span><div>'
                     f'<div class="lab-head"><h3><span class="visually-hidden">實驗 {i}：</span>{esc(lab["zh"])}</h3>'
                     f'<span class="lab-batch">規劃中</span></div>'
                     f'<p>{esc(lab.get("goal"))}</p>'
                     f'<ul>{inter}</ul>'
                     f'<p class="lab-rel">相關文章：{lessons}</p></div></li>')
    parts.append("</ol></section>")
    regions = spec.get("regions") or []
    if regions:
        # Phase 4.2：介面規格與資料格式屬開發資訊，預設收合
        parts.append('<section class="section" aria-labelledby="spec-title"><h2 id="spec-title">開發規格</h2>'
                     '<details class="spec-details"><summary>顯示實驗的共用版面、元件與情境資料格式</summary>'
                     '<p>所有實驗共用同一個版面。下圖是區域配置（寬螢幕）；手機上依序垂直排列。</p><div class="spec-grid">')
        for r in regions:
            parts.append(f'<div class="spec-region" style="grid-area:{esc(r["id"])}"><strong>{esc(r["name"])}</strong>'
                         f'<code>{esc(r["id"])}</code><span>{esc(r["desc"])}</span></div>')
        parts.append("</div>")
        comps = spec.get("components") or []
        if comps:
            parts.append('<h3>共用元件</h3><div class="table-wrap"><table><thead><tr><th scope="col">元件</th><th scope="col">說明</th></tr></thead><tbody>')
            for c in comps:
                parts.append(f'<tr><th scope="row"><code>{esc(c["name"])}</code></th><td>{esc(c["desc"])}</td></tr>')
            parts.append("</tbody></table></div>")
        sc = spec.get("scenario_example")
        if sc:
            parts.append(f'<h3>情境資料範例：{esc(sc.get("lab"))} / {esc(sc.get("scenario"))}</h3>'
                         f'<p>步驟取自實際紀錄 <code>{esc(sc.get("source"))}</code>。{esc(sc.get("note"))}</p>'
                         '<div class="table-wrap"><table><thead><tr><th scope="col">#</th><th scope="col">角色</th><th scope="col">類型</th>'
                         '<th scope="col">步驟</th><th scope="col">內容</th></tr></thead><tbody>')
            for s in sc.get("steps") or []:
                parts.append(f'<tr><th scope="row">{esc(s.get("n"))}</th><td>{esc(s.get("actor"))}</td><td><code>{esc(s.get("kind"))}</code></td>'
                             f'<td>{esc(s.get("title"))}</td><td><code>{esc(s.get("detail"))}</code></td></tr>')
            parts.append("</tbody></table></div>")
        parts.append('<p><a href="assets/labs.json">下載 labs.json（實驗定義資料）</a></p></details></section>')
    parts.append("</div></main>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# 搜尋頁
# ---------------------------------------------------------------------------
def build_search_body(mode: str, n_docs: int) -> str:
    return "\n".join([
        '<main id="main" tabindex="-1" class="search-page">',
        page_head("搜尋", "搜尋文章標題、術語與正文。" + ("" if n_docs else "正式站目前還沒有已發布的文章，所以沒有可搜尋的內容。")),
        '<div class="container">',
        '<form class="search-page-form" id="search-page-form" role="search" action="search.html" method="get">',
        '<label class="visually-hidden" for="search-page-input">搜尋關鍵字</label>',
        '<input id="search-page-input" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="例如：Model Binding、封裝、M04">',
        '<button class="btn btn-primary" type="submit">搜尋</button></form>',
        '<p class="search-status" id="search-page-status" role="status" aria-live="polite" style="border:0;padding-left:0"></p>',
        '<ul class="search-results" id="search-page-results" aria-label="搜尋結果"></ul>',
        '<noscript><p class="notice">搜尋需要 JavaScript。也可以從 <a href="learn.html">學習路線</a> 或 '
        '<a href="explore.html">知識庫</a> 瀏覽所有文章。</p></noscript>',
        '</div></main>',
    ])


# ---------------------------------------------------------------------------
# 文章頁（三欄）
# ---------------------------------------------------------------------------
def _rel_list(ids, ctx: dict) -> str:
    items = []
    for rid in ids:
        rid = str(rid)
        title = lesson_label(rid, ctx)
        if rid in ctx["included_ids"]:
            items.append(f'<li><a class="rel-link" href="{esc(rid)}.html">{esc(title)}</a></li>')
        else:
            items.append(f'<li><span class="rel-link link-unpublished" title="此頁尚未發布">{esc(title)}（尚未發布）</span></li>')
    return "".join(items)


def build_lesson_body(md, art: W.Article, ctx: dict, registry: dict, mode: str) -> str:
    m = art.meta
    curriculum = ctx["curriculum"]
    tid = article_track(art, curriculum)
    toc: list[tuple[str, str]] = []
    content = render_article(md, art, ctx, toc)
    reg = {s["source_id"]: s for s in registry.get("sources", [])}

    # 程式碼驗證說明
    notice = ""
    counts_chip = ""
    if W.has_compilable_code(art):
        kinds = [W.classify_code_block(i, c, ctx["root"], ctx["evidence"])["kind"]
                 for i, c, _l in art.code_blocks if W.code_language(i)[0] in W.CODE_LANGS]
        n_ok = sum(k in ("verified", "verified-compile-fail") for k in kinds)
        n_sketch = sum(k in ("sketch", "sketch-official", "sketch-antipattern") for k in kinds)
        n_contrast = kinds.count("contrast")
        n_other = len(kinds) - n_ok - n_sketch - n_contrast
        rest = [f"示意 {n_sketch}" if n_sketch else "", f"對照 {n_contrast}" if n_contrast else "", f"未驗證 {n_other}" if n_other else ""]
        rest_txt = "、".join(x for x in rest if x)
        cls_ok = "is-ok" if n_ok == len(kinds) else ""
        counts_chip = (f'<div><dt>程式碼</dt><dd class="{cls_ok}">已驗證 {n_ok} / {len(kinds)}'
                       + (f'<span class="meta-sub">（{rest_txt}）</span>' if rest_txt else "") + '</dd></div>')
        # Phase 4.2：版本與區塊數已在中繼資料列，提示只說明「驗證代表什麼」，不再重複版本與數字
        if m.get("code_verified") is True:
            notice = ('<p class="notice notice-code-ok" role="note">本頁的 C# / Razor 範例已與範例專案同步，'
                      '並在 Visual Studio 2022（MSBuild 17）實際建置、測試；Visual Studio 2019 未測。</p>')
        else:
            notice = ('<p class="notice notice-code" role="note">本頁的 C# / Razor 程式碼<strong>並未全部編譯驗證</strong>：'
                      '每段程式碼上方標示它是已驗證、示意，還是尚未驗證。</p>')

    # 審核狀態：預覽站已有全站提示，文章頁仍在中繼資料列標示本頁狀態，避免把草稿誤認為正式發布
    status_meta = (f'<div><dt>審核</dt><dd class="{"is-ok" if art.status == "published" else "is-pending"}">'
                   f'{esc(ARTICLE_STATUS_LABEL.get(art.status, art.status))}</dd></div>' if mode == "preview" else "")
    kind_label = "課程單元" if m.get("kind") == "lesson" else "概念頁"
    toc_items = "".join(f'<li><a href="#{esc(hid)}">{esc(text)}</a></li>' for text, hid in toc)

    # 知識關聯
    groups = []
    if m.get("prerequisites"):
        groups.append(f'<div class="rel-group"><h3>先修</h3><ul>{_rel_list(m["prerequisites"], ctx)}</ul></div>')
    if m.get("related"):
        groups.append(f'<div class="rel-group"><h3>相關</h3><ul>{_rel_list(m["related"], ctx)}</ul></div>')
    back = [b for b in ctx["backlinks"].get(art.id, []) if b in ctx["included_ids"]]
    if back:
        groups.append(f'<div class="rel-group"><h3>被這些頁面引用</h3><ul>{_rel_list(back, ctx)}</ul></div>')
    rel_html = ('<section class="relations" aria-labelledby="rel-title"><h2 id="rel-title">知識關聯</h2>'
                f'<div class="rel-groups">{"".join(groups)}</div></section>') if groups else ""

    # 本頁來源（front matter）
    src_items = []
    for sid in m.get("sources") or []:
        if sid == W.SELF_SOURCE:
            src_items.append('<li><span class="sid">SELF</span><span>自撰內容（自製範例或比喻）</span></li>')
        elif sid in reg:
            s = reg[sid]
            st = s.get("status")
            # Phase 4.2：已吸收／已驗證是常態，不逐條標示；只有待處理或無法取得才標出
            flag = ("" if st in ("absorbed", "verified")
                    else f' <span class="status status-{esc(st)}">{esc(STATUS_LABEL.get(st, st))}</span>')
            src_items.append(f'<li><a class="sid" href="../sources.html#{esc(sid)}">{esc(sid)}</a>'
                             f'<span>{esc(s.get("title") or "（標題未核對）")}{flag}</span></li>')
    src_html = ('<section class="article-sources" aria-labelledby="page-src-title"><h2 id="page-src-title">本頁來源</h2>'
                f'<ul class="source-list">{"".join(src_items)}</ul></section>') if src_items else ""

    # 上一篇／下一篇
    order = ctx["order"]
    pager = ""
    if art.id in order:
        i = order.index(art.id)
        links = []
        if i > 0:
            p = order[i - 1]
            links.append(f'<a class="pg-prev" rel="prev" href="{esc(p)}.html"><span class="pg-label">← 上一篇</span>'
                         f'<span class="pg-title">{esc(ctx["included"][p].meta.get("title"))}</span></a>')
        if i + 1 < len(order):
            n = order[i + 1]
            links.append(f'<a class="pg-next" rel="next" href="{esc(n)}.html"><span class="pg-label">下一篇 →</span>'
                         f'<span class="pg-title">{esc(ctx["included"][n].meta.get("title"))}</span></a>')
        pager = '<nav class="pager" aria-label="上一篇與下一篇">' + "".join(links) + "</nav>"

    meta = [f'<div><dt>適用版本</dt><dd>{esc(m.get("version_scope"))}</dd></div>', counts_chip, status_meta]
    article = "\n".join([
        f'<main id="main" class="article" tabindex="-1">',
        f'<nav class="breadcrumb" aria-label="導覽路徑"><ol><li><a href="../index.html">首頁</a></li>'
        f'<li><a href="../explore.html#cat-{esc(tid)}">{esc(track_title(tid, curriculum))}</a></li>'
        f'<li><span aria-current="page">{esc(m.get("title"))}</span></li></ol></nav>',
        '<header class="article-head">',
        # Phase 4.2：分類已在麵包屑，眉標只留單元編號（概念頁顯示「概念頁」，不顯示內部 ID）
        (f'<p class="article-kicker"><span class="kicker-id">{esc(art.id)}</span></p>' if m.get("kind") == "lesson"
         else f'<p class="article-kicker"><span>{kind_label}</span></p>'),
        f'<h1><span class="visually-hidden">{esc(art.id)} </span>{esc(m.get("title"))}</h1>',
        f'<p class="summary">{esc(m.get("summary"))}</p>',
        f'<dl class="article-meta">{"".join(meta)}</dl>',
        '</header>',
        notice,
        (f'<details class="toc-inline"><summary>本頁目錄（{len(toc)} 節）</summary><ol>{toc_items}</ol></details>' if toc else ""),
        f'<div class="doc-content">{content}</div>',
        rel_html,
        src_html,
        f'<p class="article-updated">最後更新：{esc(m.get("updated"))}</p>',
        pager,
        "</main>",
    ])
    rail = ""
    if toc:
        rail = ('<aside class="toc-rail" aria-label="本頁目錄"><p class="toc-title">本頁目錄</p>'
                f'<nav class="toc" aria-label="本頁章節"><ol>{toc_items}</ol></nav>'
                '<button type="button" class="btn btn-ghost to-top" data-action="to-top" data-requires-js>↑ 回到頁首</button></aside>')
    else:
        rail = '<aside class="toc-rail" aria-label="本頁目錄"></aside>'
    return (f'<div class="layout-article t-{esc(tid)}">\n' + sidenav_html(ctx, "../", art.id, drawer_only=False)
            + "\n" + article + "\n" + rail + "\n</div>")


# ---------------------------------------------------------------------------
# 來源頁
# ---------------------------------------------------------------------------
def _unknown(value, label: str) -> str:
    """registry 以 unknown 表示未知；網站顯示中文。"""
    return label if value in (None, "", "unknown") else str(value)


def build_sources_body(registry: dict, ctx: dict, stats: dict) -> str:
    used_by: dict[str, list[str]] = {}
    for a in ctx["included"].values():
        for sid in a.meta.get("sources") or []:
            used_by.setdefault(str(sid), []).append(a.id)
    g = stats["code_groups"]
    parts = [
        '<main id="main" tabindex="-1">',
        page_head("來源與授權",
                  "本站只發布自撰的摘要與教學內容，不轉載未授權的全文、圖片或逐字稿。"
                  "標為「無法取得」的來源目前無法核對內容，文章不會引用它。"),
        '<div class="container"><div class="section">',
    ]
    for role, heading in (("teaching", "教學來源"), ("official", "官方文件"), ("methodology", "方法論來源（不計入教學來源數）")):
        rows = [s for s in registry.get("sources", []) if s.get("role") == role]
        if not rows:
            continue
        parts.append(f"<h2>{heading}</h2>")
        parts.append('<div class="table-wrap"><table class="sources-table"><thead><tr><th scope="col">編號</th><th scope="col">標題與作者</th>'
                     '<th scope="col">狀態</th><th scope="col">適用版本</th><th scope="col">授權</th><th scope="col">本站引用</th>'
                     '</tr></thead><tbody>')
        for s in rows:
            sid = s.get("source_id")
            title = esc(s.get("title")) if s.get("title") else "（標題未核對）"
            if s.get("url"):
                title = f'<a href="{esc(s["url"])}" rel="noopener noreferrer">{title}</a>'
            author = esc(s.get("author")) if s.get("author") else "作者未核對"
            st = s.get("status")
            users = sorted(used_by.get(sid, []))
            # Phase 4.2：以文章名稱列出引用頁面（不顯示 K-… 等內部 ID）
            used = ("、".join(f'<a href="{LESSON_DIR}/{esc(u)}.html">{esc(lesson_label(u, ctx) or u)}</a>' for u in users)) if users else "—"
            # Phase 4.2：取得方式、存取日期等細節收合；無法取得的原因直接顯示（不得隱藏）
            notes = esc(s.get("notes") or "")
            pub = esc(s.get("published_at") or "未知")
            if st == "blocked":
                extra = f'<p class="src-note">{notes}</p>' if notes else ""
            else:
                extra = (f'<details class="src-more"><summary>取得說明</summary><p>發布：{pub}｜存取：{esc(s.get("accessed_at") or "未知")}</p>'
                         + (f"<p>{notes}</p>" if notes else "") + "</details>")
            parts.append(
                f'<tr id="{esc(sid)}"><th scope="row">{esc(sid)}</th>'
                f'<td>{title}<span class="src-author">{author}</span>{extra}</td>'
                f'<td><span class="status status-{esc(st)}">{esc(STATUS_LABEL.get(st, st))}</span></td>'
                f"<td>{esc(_unknown(s.get('applicable_version'), '未知'))}</td><td>{esc(_unknown(s.get('license'), '未標示'))}</td>"
                f'<td class="src-used">{used}</td></tr>'
            )
        parts.append("</tbody></table></div>")
    parts.append(
        '<section id="verification" aria-labelledby="verify-title"><h2 id="verify-title">程式碼驗證方式</h2>'
        '<p>每個 C# / Razor 程式碼區塊上方都標示狀態，分為四類（數字涵蓋全部 Wiki 文章）：</p>'
        '<div class="table-wrap"><table><thead><tr><th scope="col">類別</th><th scope="col">標示</th><th scope="col">意思</th><th scope="col">區塊數</th></tr></thead><tbody>'
        f'<tr><th scope="row">已驗證</th><td>{code_status_html({"kind": "verified", "label": ""})}</td>'
        f'<td>與 examples/ 範例檔逐行一致，且該專案已用 MSBuild 建置並通過測試（JavaScript 另需瀏覽器測試）。</td><td>{g["verified"]}</td></tr>'
        f'<tr><th scope="row">官方依據示意</th><td>{code_status_html({"kind": "sketch-official", "label": ""})}</td>'
        f'<td>改寫自官方文件的片段，未單獨編譯；行為以頁面列出的測試為準。</td><td>{g["official"]}</td></tr>'
        f'<tr><th scope="row">不可單獨執行的片段</th><td>{code_status_html({"kind": "sketch", "label": ""})}</td>'
        f'<td>示意片段、反例或 ASP.NET Core 對照，不是完整可編譯單元。</td><td>{g["fragment"]}</td></tr>'
        f'<tr><th scope="row">尚未驗證</th><td>{code_status_html({"kind": "synced-unverified", "label": ""})}</td>'
        f'<td>尚無對應的建置證據，或與範例檔不同步。</td><td>{g["unverified"]}</td></tr>'
        '</tbody></table></div>'
        '<p>驗證環境：Visual Studio 2022（MSBuild 17）、.NET Framework 4.8、ASP.NET MVC 5.2.9、EF 6.5.1、C# 7.3、IIS Express、LocalDB；'
        'Visual Studio 2019 未測。瀏覽器中的互動與模擬不會執行 C#。</p></section>')
    parts.append("</div></div></main>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# 資料檔：搜尋索引、知識圖、實驗定義
# ---------------------------------------------------------------------------
def build_search_docs(md, ctx: dict) -> list[dict]:
    docs = []
    for aid in ctx["order"]:
        a = ctx["included"][aid]
        text, code = SI.plain_text(md, a.body)
        tid = article_track(a, ctx["curriculum"])
        docs.append({"id": a.id, "title": str(a.meta.get("title", "")), "category": track_title(tid, ctx["curriculum"]),
                     "kind": str(a.meta.get("kind")), "url": f"{LESSON_DIR}/{a.id}.html",
                     "summary": str(a.meta.get("summary", "")), "tags": [str(t) for t in a.meta.get("tags") or []],
                     "headings": [plain_heading(h) for h in a.headings], "text": text, "code": code})
    return docs


def build_graph(ctx: dict, registry: dict) -> dict:
    curriculum = ctx["curriculum"]
    nodes = []
    edges = set()
    for l in curriculum.get("lessons", []):
        on = l["id"] in ctx["included_ids"]
        nodes.append({"id": l["id"], "type": "lesson", "title": lesson_label(l["id"], ctx) if on else l["title"],
                      "track": l["track"], "url": f"{LESSON_DIR}/{l['id']}.html" if on else None, "published_here": on})
        for p in l.get("prerequisites") or []:
            edges.add((p, l["id"], "prerequisite"))
    for aid in sorted(ctx["included_ids"]):
        a = ctx["included"][aid]
        if a.meta.get("kind") == "concept":
            nodes.append({"id": aid, "type": "concept", "title": str(a.meta.get("title")),
                          "track": article_track(a, curriculum), "url": f"{LESSON_DIR}/{aid}.html", "published_here": True})
    node_ids = {n["id"] for n in nodes}
    for aid in sorted(ctx["included_ids"]):
        a = ctx["included"][aid]
        for p in a.meta.get("prerequisites") or []:
            if str(p) in node_ids:
                edges.add((str(p), aid, "prerequisite"))
        for r in a.meta.get("related") or []:
            if str(r) in node_ids:
                edges.add((aid, str(r), "related"))
        for s in a.meta.get("sources") or []:
            if s != W.SELF_SOURCE:
                edges.add((aid, str(s), "cites"))
    for target, sources in ctx["backlinks"].items():
        for src in sources:
            if src in ctx["included_ids"] and target in node_ids:
                edges.add((src, target, "links-to"))
    cited = {e[1] for e in edges if e[2] == "cites"}
    for s in registry.get("sources", []):
        if s["source_id"] in cited:
            nodes.append({"id": s["source_id"], "type": "source", "title": s.get("title"), "status": s.get("status"),
                          "url": f"sources.html#{s['source_id']}"})
    return {"schema_version": 1, "generated_by": "scripts/build.py", "nodes": nodes,
            "edges": [{"from": a, "to": b, "type": t} for a, b, t in sorted(edges)]}


def load_labs(paths: W.Paths) -> dict:
    p = paths.wiki / "practice" / "labs.yaml"
    if not p.exists():
        return {"labs": [], "spec": {}}
    import yaml
    data = yaml.safe_load(W.read_text(p)) or {}
    data.setdefault("labs", [])
    data.setdefault("spec", {})
    return data


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def clean_output(out: Path, root: Path) -> None:
    allowed = {(root / "docs").resolve(), (root / "build" / "preview").resolve()}
    if out.resolve() not in allowed:
        raise BuildError(f"輸出目錄只允許 docs/ 或 build/preview/，收到：{out}")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)


def update_wiki_metadata(paths: W.Paths, curriculum: dict, articles: list[W.Article], registry: dict) -> None:
    region = W.render_index_catalog(curriculum, articles, registry)
    text = W.read_text(paths.index_md)
    new_text = W.replace_generated_region(text, region)
    if new_text != text:
        write(paths.index_md, new_text)
    backlinks = W.dump_json(W.compute_backlinks(articles, paths.wiki))
    if not paths.backlinks.exists() or W.read_text(paths.backlinks) != backlinks:
        write(paths.backlinks, backlinks)


def build(root: Path, mode: str = "production", out: Path | None = None) -> dict:
    paths = W.Paths(root)
    out = out or (paths.docs if mode == "production" else paths.preview)
    md = W.make_markdown()
    registry = W.load_registry(paths)
    curriculum = W.load_curriculum(paths)
    articles = W.collect_articles(paths, md)
    broken = [a for a in articles if a.parse_error]
    if broken:
        raise BuildError("front matter 錯誤：" + "; ".join(f"{a.rel}: {a.parse_error}" for a in broken))

    update_wiki_metadata(paths, curriculum, articles, registry)

    statuses = W.included_statuses(mode)
    # 多章節（P50-D3）：正式站只呈現 status: published 的章節；未發布章節的單元名稱、冊與文章都不輸出
    visible = W.visible_chapter_ids(curriculum, mode)
    hidden_lessons = set() if visible is None else {
        l["id"] for l in curriculum.get("lessons", []) if l.get("chapter") not in visible}
    curriculum = W.filter_curriculum(curriculum, visible)
    included = {a.id: a for a in articles if a.status in statuses and a.id not in hidden_lessons}
    ctx = {
        "wiki_dir": paths.wiki,
        "by_path": W.article_by_path(articles),
        "by_id": {a.id: a for a in articles if not a.parse_error},
        "backlinks": W.compute_backlinks(articles, paths.wiki)["backlinks"],
        "included": included,
        "included_ids": set(included),
        "curriculum": curriculum,
        "assets": set(),
        "prefix": "../",
        "root": root,
        "evidence": W.load_evidence(root),
        "registry": {s["source_id"]: s for s in registry.get("sources", [])},
    }
    ctx["order"] = ordered_articles(included, curriculum)
    tpl = Template(W.read_text(paths.templates / "page.html"))
    labs = load_labs(paths)
    stats = compute_stats(ctx, articles, registry)
    graph = build_graph(ctx, registry)

    clean_output(out, root)
    write(out / ".nojekyll", "")
    for asset in sorted((paths.templates / "assets").rglob("*")):
        if asset.is_file():
            dest = out / "assets" / asset.relative_to(paths.templates / "assets")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(asset, dest)

    drawer = sidenav_html(ctx, "", None, drawer_only=True)
    note = ""
    if mode == "preview":
        # Phase 4.2：全站提示只說一件事（有多少篇尚未經審核發布）；各狀態的篇數留在報告與 validate
        unpub = sum(1 for x in included.values() if x.status != "published")
        note = (f"{unpub} 篇文章尚未經使用者審核發布" if unpub else "本站文章皆已發布") if included else ""

    top_pages = (
        ("index.html", "首頁", "home", build_index_body(ctx, stats, labs, mode)),
        ("learn.html", "學習路線", "learn", build_learn_body(ctx, mode)),
        ("explore.html", "知識庫", "explore", build_explore_body(ctx, graph, mode)),
        ("lab.html", "Interactive Lab", "lab", build_lab_body(ctx, labs)),
        ("search.html", "搜尋", "search", build_search_body(mode, len(included))),
        ("sources.html", "來源與授權", "sources", build_sources_body(registry, ctx, stats)),
    )
    for fname, title, key, body in top_pages:
        write(out / fname, page(tpl, mode=mode, title=title, prefix="", body=body, current=key, kind=key, drawer=drawer,
                                preview_note=note))
    for aid in ctx["order"]:
        art = included[aid]
        body = build_lesson_body(md, art, ctx, registry, mode)
        write(out / LESSON_DIR / f"{aid}.html",
              page(tpl, mode=mode, title=f"{aid} {art.meta.get('title')}", prefix="../", body=body, current="explore",
                   kind="article", description=str(art.meta.get("summary", "")), preview_note=note))
    for rel_asset in sorted(ctx["assets"]):
        dest = out / "assets" / "wiki" / PurePosixPath(rel_asset)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(paths.wiki / PurePosixPath(rel_asset), dest)

    index = SI.build_index(build_search_docs(md, ctx), mode)
    write(out / "assets" / "search-index.js", SI.to_js(index))
    write(out / "assets" / "graph.json", json.dumps(graph, ensure_ascii=False, indent=1) + "\n")
    write(out / "assets" / "labs.json", json.dumps({"generated_by": "scripts/build.py", **labs}, ensure_ascii=False, indent=1) + "\n")

    return {
        "mode": mode,
        "out": str(out),
        "pages": len(top_pages) + len(included),
        "articles_included": sorted(included),
        "articles_total": len(articles),
        "search_docs": len(index["docs"]),
        "search_tokens": len(index["post"]),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ARCHITECT 靜態網站建置")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--mode", choices=("production", "preview"), default="production")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = build(args.root.resolve(), args.mode)
    except BuildError as exc:
        print(f"BUILD FAILED: {exc}")
        return 1
    print(f"BUILD OK [{result['mode']}] → {result['out']}")
    print(f"  pages={result['pages']}  articles_included={len(result['articles_included'])}/{result['articles_total']}"
          f"  search_docs={result['search_docs']}  tokens={result['search_tokens']}")
    if result["articles_included"]:
        print("  included: " + ", ".join(result["articles_included"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
