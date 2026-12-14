"""ARCHITECT 驗證工具。

用法：
    python scripts/validate.py                 # 驗證來源、課程、Wiki、衍生檔與 docs/
    python scripts/validate.py --site build/preview   # 另外驗證預覽站
    python scripts/validate.py --report reports/validate-latest.md

結束碼：0 = 無 error（可能有 warning）；1 = 有 error。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib as W  # noqa: E402

# ---------------------------------------------------------------------------
# 來源 registry
# ---------------------------------------------------------------------------
def validate_registry(registry: dict, curriculum: dict, paths: W.Paths, absorb_log: dict) -> list[W.Issue]:
    issues: list[W.Issue] = []
    where = "sources/registry.json"
    if not isinstance(registry, dict) or not isinstance(registry.get("sources"), list):
        return [W.err(where, "REG_FORMAT", "頂層需為物件且含 sources 陣列")]
    lesson_ids = {l.get("id") for l in curriculum.get("lessons", [])}
    ids = [s.get("source_id") for s in registry["sources"]]
    for sid, n in Counter(ids).items():
        if n > 1:
            issues.append(W.err(where, "REG_DUP_ID", f"source_id 重複：{sid}"))
    urls = [s.get("url") for s in registry["sources"] if s.get("url")]
    for url, n in Counter(urls).items():
        if n > 1:
            issues.append(W.err(where, "REG_DUP_URL", f"url 重複：{url}"))
    known = set(ids)
    absorbed_pairs = {(e.get("source_id"), e.get("content_hash")) for e in absorb_log.get("entries", [])}

    for src in registry["sources"]:
        sid = src.get("source_id") or "?"
        w = f"{where}#{sid}"
        missing = [f for f in W.REQUIRED_SOURCE_FIELDS if f not in src]
        if missing:
            issues.append(W.err(w, "REG_MISSING_FIELD", f"缺少欄位：{', '.join(missing)}"))
            continue
        if not W.SOURCE_ID_RE.match(sid):
            issues.append(W.err(w, "REG_BAD_ID", "source_id 格式需為 MTxx、MSxx、Sxx 或 Sxx-yy"))
        if sid.startswith("MT") and src["role"] != "methodology":
            issues.append(W.err(w, "REG_ROLE", "MT 開頭的 ID 必須是 methodology"))
        if src["role"] not in W.SOURCE_ROLES:
            issues.append(W.err(w, "REG_ROLE", f"role 需為 {W.SOURCE_ROLES}"))
        if src["source_type"] not in W.SOURCE_TYPES:
            issues.append(W.err(w, "REG_TYPE", f"source_type 需為 {W.SOURCE_TYPES}"))
        status = src["status"]
        if status not in W.SOURCE_STATUSES:
            issues.append(W.err(w, "REG_STATUS", f"status 需為 {W.SOURCE_STATUSES}"))
            continue
        for key in ("published_at", "accessed_at"):
            v = src[key]
            if v is not None and not (isinstance(v, str) and W.DATE_RE.match(v)):
                issues.append(W.err(w, "REG_DATE", f"{key} 需為 YYYY-MM-DD 或 null"))
        url = src["url"]
        if url is not None and not str(url).startswith("https://"):
            issues.append(W.err(w, "REG_URL", "url 需為 https:// 或 null"))
        if not isinstance(src["alt_urls"], list):
            issues.append(W.err(w, "REG_ALT_URLS", "alt_urls 需為陣列"))
        if not isinstance(src["license"], str) or not src["license"].strip():
            issues.append(W.err(w, "REG_LICENSE", "license 需為非空字串；未知請填 unknown"))
        if not isinstance(src["applicable_version"], str) or not src["applicable_version"].strip():
            issues.append(W.err(w, "REG_VERSION", "applicable_version 需為非空字串；未知請填 unknown"))
        if src["parent_id"] is not None and src["parent_id"] not in known:
            issues.append(W.err(w, "REG_PARENT", f"parent_id 不存在：{src['parent_id']}"))
        topics = src["related_topics"]
        if not isinstance(topics, list):
            issues.append(W.err(w, "REG_TOPICS", "related_topics 需為陣列"))
        else:
            for t in topics:
                if t not in lesson_ids:
                    issues.append(W.err(w, "REG_TOPICS", f"related_topics 含未知單元：{t}"))
        h = src["content_hash"]
        if h is not None and not (isinstance(h, str) and W.HASH_RE.match(h)):
            issues.append(W.err(w, "REG_HASH", "content_hash 需為 sha256:<64 hex> 或 null"))
        raw = src["raw_path"]
        if raw is not None and not str(raw).startswith("raw/"):
            issues.append(W.err(w, "REG_RAW_PATH", "raw_path 必須位於 raw/（不公開目錄）"))
        notes_path = src["notes_path"]
        if notes_path is not None:
            if not str(notes_path).startswith("sources/notes/"):
                issues.append(W.err(w, "REG_NOTES_PATH", "notes_path 必須位於 sources/notes/"))
            elif not (paths.root / notes_path).exists():
                issues.append(W.err(w, "REG_NOTES_PATH", f"來源筆記不存在：{notes_path}"))

        # 狀態一致性：未完整取得的來源不得標為 verified / absorbed
        if status in ("verified", "absorbed"):
            if not h:
                issues.append(W.err(w, "REG_UNVERIFIED", f"{status} 來源必須有 content_hash"))
            if not raw:
                issues.append(W.err(w, "REG_UNVERIFIED", f"{status} 來源必須有 raw_path（本機原始檔）"))
            if not src["accessed_at"]:
                issues.append(W.err(w, "REG_UNVERIFIED", f"{status} 來源必須有 accessed_at"))
            if not src["title"]:
                issues.append(W.err(w, "REG_UNVERIFIED", f"{status} 來源必須有 title"))
            # raw/ 不進 Git；檔案存在時才核對雜湊
            if raw and h and (paths.root / raw).exists():
                actual = W.sha256_file(paths.root / raw)
                if actual != h:
                    issues.append(W.err(w, "REG_HASH_MISMATCH", f"raw 檔雜湊與登錄不符（實際 {actual}）"))
            elif raw and h:
                issues.append(W.warn(w, "REG_RAW_ABSENT", "本機沒有 raw 檔，略過雜湊核對（clean clone 屬正常）"))
        if status == "blocked" and not str(src["notes"] or "").strip():
            issues.append(W.err(w, "REG_BLOCKED_REASON", "blocked 來源必須在 notes 說明原因"))
        if status == "absorbed" and (sid, h) not in absorbed_pairs:
            issues.append(W.err(w, "REG_ABSORB_LOG", "absorbed 來源在 _absorb_log.json 中沒有相同雜湊的紀錄"))
        if status in ("pending", "blocked") and (sid, h) in absorbed_pairs and h:
            issues.append(W.err(w, "REG_ABSORB_LOG", "_absorb_log 已有紀錄，但 status 不是 absorbed"))
    return issues


# ---------------------------------------------------------------------------
# 課程
# ---------------------------------------------------------------------------
def validate_curriculum(curriculum: dict, registry: dict) -> list[W.Issue]:
    issues: list[W.Issue] = []
    where = "wiki/curriculum.yaml"
    track_ids = {t.get("id") for t in curriculum.get("tracks", [])}
    lessons = curriculum.get("lessons", [])
    ids = [l.get("id") for l in lessons]
    for lid, n in Counter(ids).items():
        if n > 1:
            issues.append(W.err(where, "CUR_DUP_ID", f"lesson ID 重複：{lid}"))
    source_ids = {s.get("source_id") for s in registry.get("sources", [])}
    known = set(ids)
    for l in lessons:
        lid = l.get("id", "?")
        w = f"{where}#{lid}"
        if not W.LESSON_ID_RE.match(str(lid)):
            issues.append(W.err(w, "CUR_BAD_ID", "lesson ID 格式需為（CHnn-）[OWMDCP] + 兩位數字"))
        if l.get("track") not in track_ids:
            issues.append(W.err(w, "CUR_TRACK", f"未知 track：{l.get('track')}"))
        for p in l.get("prerequisites") or []:
            if p not in known:
                issues.append(W.err(w, "CUR_PREREQ", f"先修單元不存在：{p}"))
        for s in l.get("planned_sources") or []:
            if s not in source_ids:
                issues.append(W.err(w, "CUR_SOURCE", f"planned_sources 含未登錄來源：{s}"))
    # 循環檢查（DFS）
    graph = {l.get("id"): list(l.get("prerequisites") or []) for l in lessons}
    state: dict[str, int] = {}

    def visit(node: str, stack: list[str]) -> None:
        state[node] = 1
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                issues.append(W.err(where, "CUR_CYCLE", "先修關係有循環：" + " → ".join(stack + [node, nxt])))
            elif state.get(nxt) is None and nxt in graph:
                visit(nxt, stack + [node])
        state[node] = 2

    for node in graph:
        if state.get(node) is None:
            visit(node, [])
    return issues


# ---------------------------------------------------------------------------
# 多章節 registry（Phase 5.0，wiki/chapters.yaml）
# ---------------------------------------------------------------------------
def validate_chapters(paths: W.Paths, curriculum: dict, articles: list[W.Article]) -> list[W.Issue]:
    issues: list[W.Issue] = []
    where = "wiki/chapters.yaml"
    if not paths.chapters.exists():
        return issues
    reg = W.load_chapters(paths)
    raw = reg.get("chapters") or []
    if not raw:
        return [W.err(where, "CHAP_SCHEMA", "chapters 需為非空陣列")]
    ids = [c.get("id") for c in raw if isinstance(c, dict)]
    for cid, n in Counter(ids).items():
        if n > 1:
            issues.append(W.err(where, "CHAP_DUP_ID", f"章節 ID 重複：{cid}"))
    for num, n in Counter(c.get("number") for c in raw if isinstance(c, dict)).items():
        if n > 1:
            issues.append(W.err(where, "CHAP_DUP_ID", f"章節編號重複：{num}"))
    if reg.get("default_chapter") not in ids:
        issues.append(W.err(where, "CHAP_DEFAULT", f"default_chapter 不存在：{reg.get('default_chapter')}"))
    if sum(1 for c in raw if isinstance(c, dict) and (c.get("lesson_id_prefix") or "") == "") > 1:
        issues.append(W.err(where, "CHAP_PREFIX", "只有既有章節（CH08）可以使用空的 lesson_id_prefix"))
    if sum(1 for c in raw if isinstance(c, dict) and (c.get("anchor_prefix") or "") == "") > 1:
        issues.append(W.err(where, "CHAP_PREFIX", "只有既有章節（CH08）可以使用空的 anchor_prefix"))
    wiki_root = paths.wiki.resolve()
    all_tracks: Counter[str] = Counter()
    for ch in curriculum.get("chapters", []):
        cid = str(ch.get("id"))
        w = f"{where}#{cid}"
        if not W.CHAPTER_ID_RE.match(cid):
            issues.append(W.err(w, "CHAP_SCHEMA", "章節 ID 需為 CH + 兩位數字"))
        elif ch.get("number") != int(cid[2:]):
            issues.append(W.err(w, "CHAP_SCHEMA", f"number 需與 ID 一致（{int(cid[2:])}）"))
        if not ch.get("label"):
            issues.append(W.err(w, "CHAP_SCHEMA", "label 為必填（例如 Chapter 08）"))
        if ch.get("status") not in W.CHAPTER_STATUSES:
            issues.append(W.err(w, "CHAP_STATUS", f"status 需為 {W.CHAPTER_STATUSES}"))
        cpath = W.chapter_curriculum_path(paths, ch)
        try:
            inside = cpath.resolve().is_relative_to(wiki_root) and str(ch.get("curriculum") or "").endswith(".yaml")
        except (OSError, ValueError):
            inside = False
        if not inside:
            issues.append(W.err(w, "CHAP_CURRICULUM", f"curriculum 需為 wiki/ 內的 .yaml 檔：{ch.get('curriculum')}"))
        elif not ch.get("curriculum_found"):
            issues.append(W.err(w, "CHAP_CURRICULUM", f"找不到 curriculum：wiki/{ch.get('curriculum')}"))
        prefix = ch.get("lesson_id_prefix") or ""
        if prefix not in ("", f"{cid}-"):
            issues.append(W.err(w, "CHAP_PREFIX", f"lesson_id_prefix 需為空字串（僅既有章節）或「{cid}-」"))
        anchor = ch.get("anchor_prefix") or ""
        if anchor not in ("", f"{cid.lower()}-"):
            issues.append(W.err(w, "CHAP_PREFIX", f"anchor_prefix 需為空字串（僅既有章節）或「{cid.lower()}-」"))
        for lid in ch.get("lesson_ids", []):
            lid = str(lid)
            if prefix and not lid.startswith(prefix):
                issues.append(W.err(w, "CHAP_LESSON_ID", f"{lid} 需以「{prefix}」開頭"))
            if not prefix and lid.startswith("CH"):
                issues.append(W.err(w, "CHAP_LESSON_ID", f"{lid}：既有章節的 lesson ID 不加章節前綴"))
        tids = set(ch.get("track_ids", []))
        all_tracks.update(tids)
        seen: set[str] = set()
        for v in ch.get("volumes") or []:
            if not isinstance(v, dict) or not v.get("zh"):
                issues.append(W.err(w, "CHAP_VOLUME", "每一冊都需要 zh（中文名稱）"))
                continue
            for t in v.get("tracks") or []:
                if t not in tids:
                    issues.append(W.err(w, "CHAP_VOLUME", f"冊《{v['zh']}》的 track 不屬於本章：{t}"))
                if t in seen:
                    issues.append(W.err(w, "CHAP_VOLUME", f"track 同時出現在兩冊：{t}"))
                seen.add(t)
            if v.get("color") and v["color"] not in W.CHAPTER_COLORS:
                issues.append(W.err(w, "CHAP_VOLUME", f"冊《{v['zh']}》的 color 需為 {W.CHAPTER_COLORS}"))
    for tid, n in all_tracks.items():
        if n > 1:
            issues.append(W.err(where, "CHAP_DUP_TRACK", f"track ID 在多個章節重複：{tid}"))
    # 已發布文章所屬的章節也必須是 published（否則正式站會隱藏它）
    draft_chapters = {c["id"] for c in curriculum.get("chapters", []) if c.get("status") != "published"}
    lesson_chapter = {l.get("id"): l.get("chapter") for l in curriculum.get("lessons", [])}
    for a in articles:
        if not a.parse_error and a.status == "published" and lesson_chapter.get(a.id) in draft_chapters:
            issues.append(W.err(f"wiki/{a.rel}", "CHAP_ARTICLE_STATUS",
                                f"{a.id} 已發布，但所屬章節 {lesson_chapter[a.id]} 仍是 draft"))
    return issues


# ---------------------------------------------------------------------------
# Wiki 文章
# ---------------------------------------------------------------------------
def validate_articles(articles: list[W.Article], registry: dict, curriculum: dict, paths: W.Paths) -> list[W.Issue]:
    issues: list[W.Issue] = []
    lessons = {l["id"]: l for l in curriculum.get("lessons", [])}
    track_dirs = {t["id"]: t["dir"] for t in curriculum.get("tracks", [])}
    category_dirs = set(track_dirs.values())
    sources = {s["source_id"]: s for s in registry.get("sources", []) if "source_id" in s}
    by_path = W.article_by_path(articles)
    ok_articles = [a for a in articles if not a.parse_error]
    art_ids = [a.id for a in ok_articles]
    art_by_id = {a.id: a for a in ok_articles}
    for aid, n in Counter(art_ids).items():
        if n > 1:
            issues.append(W.err("wiki/", "ART_DUP_ID", f"文章 ID 重複：{aid}"))
    known_ids = set(art_ids) | set(lessons)
    inbound: Counter[str] = Counter()

    evidence = W.load_evidence(paths.root)
    for art in articles:
        w = f"wiki/{art.rel}"
        if art.parse_error:
            issues.append(W.err(w, "ART_FRONT_MATTER", art.parse_error))
            continue
        m = art.meta
        missing = [k for k in W.REQUIRED_FRONT_MATTER if k not in m]
        if missing:
            issues.append(W.err(w, "ART_MISSING_FIELD", f"front matter 缺少：{', '.join(missing)}"))
            continue
        for key in ("tags", "prerequisites", "related", "sources"):
            if not isinstance(m[key], list):
                issues.append(W.err(w, "ART_FIELD_TYPE", f"{key} 需為陣列"))
        for key in ("title", "summary", "version_scope"):
            if not isinstance(m[key], str) or not m[key].strip():
                issues.append(W.err(w, "ART_FIELD_TYPE", f"{key} 需為非空字串"))
        if not (isinstance(m["updated"], str) and W.DATE_RE.match(m["updated"])):
            issues.append(W.err(w, "ART_DATE", "updated 需為 YYYY-MM-DD"))
        status, kind, aid = m["status"], m["kind"], str(m["id"])
        if status not in W.ARTICLE_STATUSES:
            issues.append(W.err(w, "ART_STATUS", f"status 需為 {W.ARTICLE_STATUSES}"))
            continue
        if kind not in W.ARTICLE_KINDS:
            issues.append(W.err(w, "ART_KIND", f"kind 需為 {W.ARTICLE_KINDS}"))
            continue

        # ID 與檔名、目錄規則
        # 文章所在目錄（相對 wiki/）；既有章節為一層（oop），新章節的 track 可用多層（chapters/CH09/oop）
        top_dir = art.rel.rsplit("/", 1)[0] if "/" in art.rel else ""
        if top_dir not in category_dirs:
            issues.append(W.err(w, "ART_DIR", f"文章需放在分類目錄 {sorted(category_dirs)} 之一"))
        if not art.path.stem.startswith(aid):
            issues.append(W.err(w, "ART_FILENAME", f"檔名需以 ID 開頭（{aid}-slug.md 或 {aid}.md）"))
        if kind == "lesson":
            if not W.LESSON_ID_RE.match(aid):
                issues.append(W.err(w, "ART_BAD_ID", "lesson ID 格式需為（CHnn-）[OWMDCP] + 兩位數字"))
            elif aid not in lessons:
                issues.append(W.err(w, "ART_UNKNOWN_LESSON", f"{aid} 不在 curriculum.yaml"))
            elif track_dirs.get(lessons[aid]["track"]) != top_dir:
                issues.append(W.err(w, "ART_DIR", f"{aid} 應放在 wiki/{track_dirs.get(lessons[aid]['track'])}/"))
        else:
            if not W.CONCEPT_ID_RE.match(aid):
                issues.append(W.err(w, "ART_BAD_ID", "concept ID 格式需為 K-kebab-case"))

        # 關聯
        for key in ("prerequisites", "related"):
            for ref in m[key] or []:
                if ref not in known_ids:
                    issues.append(W.err(w, "ART_REF", f"{key} 參照不存在的 ID：{ref}"))
                elif ref == aid:
                    issues.append(W.err(w, "ART_REF", f"{key} 不可參照自己"))
                elif status == "published" and ref in art_by_id and art_by_id[ref].status != "published":
                    issues.append(W.err(w, "ART_REF_UNPUBLISHED", f"已發布文章的 {key} 參照未發布文章：{ref}"))

        # 來源
        fm_sources = [str(s) for s in m["sources"] or []]
        if not fm_sources:
            issues.append(W.err(w, "ART_NO_SOURCE", f"sources 不可為空；純自撰內容請填 {W.SELF_SOURCE}"))
        for sid in fm_sources:
            if sid == W.SELF_SOURCE:
                continue
            src = sources.get(sid)
            if not src:
                issues.append(W.err(w, "ART_SOURCE_UNKNOWN", f"sources 含未登錄來源：{sid}"))
                continue
            if src.get("role") == "methodology":
                issues.append(W.err(w, "ART_SOURCE_ROLE", f"{sid} 是方法來源，不可作為教學內容依據"))
            st = src.get("status")
            if st == "blocked":
                # blocked 來源的內容未取得，任何狀態的文章都不得以它為依據（D3；Phase 2 規則 I17）
                issues.append(W.err(w, "ART_SOURCE_BLOCKED", f"引用 blocked 來源：{sid}（內容未取得，不得作為依據）"))
            elif st == "pending":
                if status == "draft":
                    issues.append(W.warn(w, "ART_SOURCE_STATUS", f"草稿引用 pending 來源：{sid}，審查前需完成 ingest"))
                else:
                    issues.append(W.err(w, "ART_SOURCE_STATUS", f"{status} 文章引用 pending 來源：{sid}"))
        for key in ("tags", "prerequisites", "related", "sources"):
            values = [str(v) for v in m[key] or []] if isinstance(m[key], list) else []
            dups = sorted(v for v, n in Counter(values).items() if n > 1)
            if dups:
                issues.append(W.err(w, "ART_DUP_VALUE", f"{key} 有重複值：{', '.join(dups)}"))
        if "code_verified" in m and not isinstance(m["code_verified"], bool):
            issues.append(W.err(w, "ART_FIELD_TYPE", "code_verified 需為 true 或 false"))
        for info, content, line in art.code_blocks:
            for code, label, hit in W.scan_code_block(info, content):
                issues.append(W.err(f"{w}:{line}", code, f"{label}：`{hit}`（若是刻意的對照範例，請在區塊語言後加旗標，見 wikilib.CODE_EXEMPT_FLAGS）"))
            # Wiki ↔ 範例程式碼同步（Phase 3，決策 P3-I1～P3-I4）
            c = W.classify_code_block(info, content, paths.root, evidence)
            if c["error"]:
                issues.append(W.err(f"{w}:{line}", c["error"][0], c["error"][1]))
            elif c["kind"] == "unlabeled" and W.code_language(info)[0] in W.CODE_LANGS:
                msg = "C# / Razor 區塊需標示 src=<範例檔>#<區域>（已同步）或 sketch（示意）"
                issues.append(W.warn(f"{w}:{line}", "ART_CODE_UNLABELED", msg) if status == "draft"
                              else W.err(f"{w}:{line}", "ART_CODE_UNLABELED", msg))
            elif c["kind"] == "synced-unverified" and status != "draft":
                issues.append(W.err(f"{w}:{line}", "ART_CODE_UNVERIFIED",
                                    f"{c['detail']} 尚無對應的建置證據（請執行 scripts/verify_examples.py）"))
        if m.get("code_verified") is True:
            ok_code, problems = W.code_blocks_verified(art, paths.root, evidence)
            if not ok_code:
                issues.append(W.err(w, "ART_CODE_VERIFIED_CLAIM", "code_verified: true 但有區塊未驗證：" + "；".join(problems)))
            elif not W.has_compilable_code(art):
                issues.append(W.err(w, "ART_CODE_VERIFIED_CLAIM", "code_verified: true 但本頁沒有 C# / Razor 程式碼"))
        for cid, _locator in art.citations:
            if cid not in sources:
                issues.append(W.err(w, "ART_CITE_UNKNOWN", f"引文來源未登錄：[{cid}]"))
            elif cid not in fm_sources:
                issues.append(W.err(w, "ART_CITE_NOT_LISTED", f"引文 [{cid}] 未列在 front matter sources"))

        # 連結
        for href in art.links:
            kind_, target, _frag = W.resolve_wiki_link(art, href, paths.wiki)
            if kind_ == "root-relative":
                issues.append(W.err(w, "ART_LINK_ROOT", f"禁止根目錄絕對路徑（GitHub Pages 子路徑會失效）：{href}"))
            elif kind_ == "wiki-md":
                if target not in by_path:
                    issues.append(W.err(w, "ART_LINK_BROKEN", f"連結目標不存在或不是文章：{href}"))
                else:
                    tgt = by_path[target]
                    inbound[tgt.id] += 1
                    if status == "published" and tgt.status != "published":
                        # 正式站會把此連結轉為不可點的「尚未發布」文字，不會產生死連結
                        issues.append(W.warn(w, "ART_LINK_UNPUBLISHED", f"已發布文章連到未發布文章（正式站將顯示為未發布）：{href}"))
            elif kind_ == "wiki-other":
                if target is None or not target.exists():
                    issues.append(W.err(w, "ART_LINK_BROKEN", f"連結目標不存在：{href}"))
                else:
                    try:
                        target.relative_to(paths.wiki.resolve())
                    except ValueError:
                        issues.append(W.err(w, "ART_LINK_OUTSIDE", f"連結指向 wiki/ 以外（不會出現在網站上）：{href}"))
        for key in ("prerequisites", "related"):
            for ref in m[key] or []:
                inbound[str(ref)] += 1

        # 章節
        if status in ("reviewed", "published"):
            required = W.LESSON_SECTIONS if kind == "lesson" else W.CONCEPT_SECTIONS
            lacking = [s for s in required if not any(h.startswith(s) for h in art.headings)]
            if lacking:
                issues.append(W.err(w, "ART_SECTIONS", f"{status} 文章缺少章節（H2）：{'、'.join(lacking)}"))

    # 概念頁不可孤立（lesson 由首頁路線連入）。Phase 2 起所有狀態都檢查（I17）。
    for art in ok_articles:
        if art.meta.get("kind") == "concept" and inbound[art.id] == 0:
            issues.append(W.err(f"wiki/{art.rel}", "ART_ORPHAN", f"{art.status} 概念頁沒有任何入站連結"))

    # 文章層級的先修循環（含概念頁；curriculum 的循環另由 validate_curriculum 檢查）
    graph: dict[str, list[str]] = {}
    for art in ok_articles:
        prereqs = [str(p) for p in art.meta.get("prerequisites") or []] if isinstance(art.meta.get("prerequisites"), list) else []
        graph[art.id] = prereqs
    for lid, lesson in lessons.items():
        graph.setdefault(lid, list(lesson.get("prerequisites") or []))
        if lid in art_by_id:
            graph[lid] = sorted(set(graph[lid]) | set(lesson.get("prerequisites") or []))
    state: dict[str, int] = {}
    reported: set[tuple[str, ...]] = set()

    def visit(node: str, stack: list[str]) -> None:
        state[node] = 1
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                cycle = stack[stack.index(nxt):] + [node, nxt] if nxt in stack else [node, nxt]
                key = tuple(sorted(set(cycle)))
                if key not in reported:
                    reported.add(key)
                    issues.append(W.err("wiki/", "ART_PREREQ_CYCLE", "文章先修關係有循環：" + " → ".join(cycle)))
            elif state.get(nxt) is None and nxt in graph:
                visit(nxt, stack + [node])
        state[node] = 2

    for node in sorted(graph):
        if state.get(node) is None:
            visit(node, [])
    return issues


# ---------------------------------------------------------------------------
# 授權：未標示授權的來源不得出現大段原文（G9）
# ---------------------------------------------------------------------------
VERBATIM_WINDOW = 50  # 連續相同字元數（空白正規化後）


def _norm(text: str) -> str:
    # 網址屬於出處標示，不算轉載；先移除再比對
    text = re.sub(r"https?://\S+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def validate_license_copies(paths: W.Paths, registry: dict, articles: list[W.Article]) -> list[W.Issue]:
    """比對 license 為 unknown 的來源原文（raw/text/<ID>.md，本機才有）與公開內容（wiki 文章、sources/notes）。

    任一段連續 VERBATIM_WINDOW 字元完全相同即判定為轉載。raw/ 不存在時（clean clone）略過並給 warning。
    """
    issues: list[W.Issue] = []
    public: dict[str, str] = {f"wiki/{a.rel}": _norm(a.body) for a in articles if not a.parse_error}
    notes_dir = paths.root / "sources" / "notes"
    if notes_dir.exists():
        for f in sorted(notes_dir.glob("*.md")):
            public[f"sources/notes/{f.name}"] = _norm(W.read_text(f))
    shingles: dict[str, str] = {}
    for where, text in public.items():
        for i in range(0, max(0, len(text) - VERBATIM_WINDOW + 1)):
            shingles.setdefault(text[i:i + VERBATIM_WINDOW], where)
    checked = 0
    for src in registry.get("sources", []):
        if src.get("license") != "unknown" or src.get("status") not in ("verified", "absorbed"):
            continue
        raw_text = paths.root / "raw" / "text" / f"{src['source_id']}.md"
        if not raw_text.exists():
            continue
        checked += 1
        hits: dict[str, str] = {}
        for line in W.read_text(raw_text).splitlines():
            line = _norm(line)
            for i in range(0, len(line) - VERBATIM_WINDOW + 1):
                where = shingles.get(line[i:i + VERBATIM_WINDOW])
                if where and where not in hits:
                    hits[where] = line[i:i + VERBATIM_WINDOW]
        for where, sample in sorted(hits.items()):
            issues.append(W.err(where, "LIC_VERBATIM",
                                f"與未授權來源 {src['source_id']} 有連續 {VERBATIM_WINDOW} 字以上相同：「{sample[:30]}…」"))
    if checked == 0:
        issues.append(W.warn("raw/text", "LIC_UNCHECKED", "本機沒有未授權來源的原文文字檔，略過轉載比對（clean clone 屬正常）"))
    return issues


# ---------------------------------------------------------------------------
# 正式站與草稿站隔離
# ---------------------------------------------------------------------------
def validate_site_isolation(paths: W.Paths, articles: list[W.Article]) -> list[W.Issue]:
    issues: list[W.Issue] = []
    lessons_dir = paths.docs / "lessons"
    if not lessons_dir.exists():
        return issues
    published = {a.id for a in articles if not a.parse_error and a.status == "published"}
    for f in sorted(lessons_dir.glob("*.html")):
        if f.stem not in published:
            issues.append(W.err(f"docs/lessons/{f.name}", "SITE_UNPUBLISHED_LEAK", "正式站含有未發布（draft / reviewed）文章頁"))
    # Phase 4：搜尋索引與知識圖資料只能包含已發布文章（Task 6、Task 10）
    unpublished = {a.id for a in articles if not a.parse_error and a.status != "published"}
    index_js = paths.docs / "assets" / "search-index.js"
    if index_js.exists():
        text = W.read_text(index_js)
        m = re.search(r"window\.ARCHITECT_SEARCH=(\{.*\});\s*$", text, re.S)
        try:
            data = json.loads(m.group(1)) if m else None
        except json.JSONDecodeError:
            data = None
        if data is None:
            issues.append(W.err("docs/assets/search-index.js", "SITE_INDEX_FORMAT", "搜尋索引格式無法解析"))
        else:
            if data.get("mode") != "production":
                issues.append(W.err("docs/assets/search-index.js", "SITE_INDEX_MODE", f"正式站索引的 mode 為 {data.get('mode')}"))
            for d in data.get("docs", []):
                if d.get("id") not in published:
                    issues.append(W.err("docs/assets/search-index.js", "SITE_UNPUBLISHED_LEAK", f"搜尋索引含未發布文章 {d.get('id')}"))
    graph = paths.docs / "assets" / "graph.json"
    if graph.exists():
        try:
            data = json.loads(W.read_text(graph))
        except json.JSONDecodeError:
            data = {"nodes": []}
            issues.append(W.err("docs/assets/graph.json", "SITE_INDEX_FORMAT", "graph.json 無法解析"))
        # Phase 5.7（schema v2）：課程單元與概念頁節點只能是已發布文章；關聯的兩端都必須是圖中的節點
        node_ids = {n.get("id") for n in data.get("nodes", [])}
        for n in data.get("nodes", []):
            if n.get("type") in ("lesson", "concept") and n.get("id") not in published:
                issues.append(W.err("docs/assets/graph.json", "SITE_UNPUBLISHED_LEAK", f"知識圖資料含未發布文章 {n.get('id')}"))
        for e in data.get("edges", []):
            if e.get("from") not in node_ids or e.get("to") not in node_ids:
                issues.append(W.err("docs/assets/graph.json", "SITE_GRAPH_DANGLING",
                                    f"知識圖關聯指向不存在的節點 {e.get('from')} → {e.get('to')}"))
    return issues


# ---------------------------------------------------------------------------
# 吸收紀錄、衍生檔
# ---------------------------------------------------------------------------
def validate_absorb_log(absorb_log: dict, registry: dict, articles: list[W.Article]) -> list[W.Issue]:
    issues: list[W.Issue] = []
    where = "wiki/_absorb_log.json"
    entries = absorb_log.get("entries")
    if not isinstance(entries, list):
        return [W.err(where, "ABS_FORMAT", "需含 entries 陣列")]
    sources = {s["source_id"]: s for s in registry.get("sources", []) if "source_id" in s}
    art_ids = {a.id for a in articles if not a.parse_error}
    seen: set[tuple[str, str]] = set()
    for i, e in enumerate(entries):
        w = f"{where}#{i}"
        sid, h = e.get("source_id"), e.get("content_hash")
        if sid not in sources:
            issues.append(W.err(w, "ABS_SOURCE", f"來源未登錄：{sid}"))
            continue
        if not (isinstance(h, str) and W.HASH_RE.match(h)):
            issues.append(W.err(w, "ABS_HASH", "content_hash 格式錯誤"))
        if (sid, h) in seen:
            issues.append(W.err(w, "ABS_DUP", f"重複的吸收紀錄：{sid} {h}"))
        seen.add((sid, h))
        if sources[sid].get("content_hash") != h:
            issues.append(W.warn(w, "ABS_STALE", f"{sid} 的內容雜湊已變更，需重新 absorb"))
        if not (isinstance(e.get("absorbed_at"), str) and W.DATE_RE.match(e["absorbed_at"])):
            issues.append(W.err(w, "ABS_DATE", "absorbed_at 需為 YYYY-MM-DD"))
        for aid in e.get("articles") or []:
            if aid not in art_ids:
                issues.append(W.err(w, "ABS_ARTICLE", f"吸收目標文章不存在：{aid}"))
    return issues


def validate_generated(paths: W.Paths, curriculum: dict, articles: list[W.Article], registry: dict) -> list[W.Issue]:
    issues: list[W.Issue] = []
    if not paths.index_md.exists():
        return [W.err("wiki/index.md", "GEN_MISSING", "缺少 wiki/index.md")]
    current = W.extract_generated_region(W.read_text(paths.index_md))
    if current is None:
        issues.append(W.err("wiki/index.md", "GEN_MARKERS", "缺少自動產生區段標記"))
    elif current != W.render_index_catalog(curriculum, articles, registry):
        issues.append(W.err("wiki/index.md", "GEN_STALE", "索引區段未同步，請執行 python scripts/build.py"))
    expected = W.compute_backlinks(articles, paths.wiki)
    if not paths.backlinks.exists() or W.load_json(paths.backlinks) != expected:
        issues.append(W.err("wiki/_backlinks.json", "GEN_STALE", "反向連結未同步，請執行 python scripts/build.py"))
    if not (paths.wiki / "log.md").exists():
        issues.append(W.err("wiki/log.md", "GEN_MISSING", "缺少 wiki/log.md"))
    return issues


# ---------------------------------------------------------------------------
# 發布門檻
# ---------------------------------------------------------------------------
def validate_publication_gate(articles: list[W.Article], registry: dict, curriculum: dict) -> list[W.Issue]:
    published = [a for a in articles if not a.parse_error and a.status == "published"]
    if not published:
        return []
    issues: list[W.Issue] = []
    absorbed = W.countable_teaching_sources(registry, ("absorbed",))
    if len(absorbed) < W.MIN_ABSORBED_TEACHING_SOURCES:
        issues.append(W.err("publication", "PUB_GATE_COUNT",
                            f"已吸收教學來源 {len(absorbed)} 篇，未達 {W.MIN_ABSORBED_TEACHING_SOURCES} 篇，不可正式發布"))
    tracks: set[str] = set()
    for s in absorbed:
        tracks |= W.track_of_topics(s.get("related_topics") or [], curriculum)
    if "oop" not in tracks or "mvc" not in tracks:
        issues.append(W.err("publication", "PUB_GATE_DIVERSITY", "OOP 與 MVC 主線各需至少 1 篇已吸收來源（G7）"))
    return issues


# ---------------------------------------------------------------------------
# 網站產物
# ---------------------------------------------------------------------------
class _LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[str] = []
        self.ids: set[str] = set()
        self.build_mode: str | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a and a["id"]:
            self.ids.add(a["id"])
        for key in ("href", "src"):
            if a.get(key) is not None:
                self.refs.append(a[key])
        if tag == "html" and "data-build-mode" in a:
            self.build_mode = a["data-build-mode"]


def _parse_html(path: Path) -> _LinkCollector:
    p = _LinkCollector()
    p.feed(path.read_text(encoding="utf-8"))
    return p


def validate_site(site_dir: Path, expect_mode: str | None) -> list[W.Issue]:
    issues: list[W.Issue] = []
    label = site_dir.name
    if not site_dir.exists():
        return [W.warn(label, "SITE_MISSING", f"{site_dir} 不存在，請先執行 build")]
    if not (site_dir / ".nojekyll").exists():
        issues.append(W.err(label, "SITE_NOJEKYLL", "缺少 .nojekyll"))
    if not (site_dir / "index.html").exists():
        issues.append(W.err(label, "SITE_INDEX", "缺少 index.html"))
    html_files = sorted(site_dir.rglob("*.html"))
    parsed = {f.resolve(): _parse_html(f) for f in html_files}
    for f in html_files:
        rel = f.relative_to(site_dir).as_posix()
        w = f"{label}/{rel}"
        info = parsed[f.resolve()]
        if expect_mode and info.build_mode != expect_mode:
            issues.append(W.err(w, "SITE_MODE", f"建置模式應為 {expect_mode}，實際為 {info.build_mode}"))
        text = f.read_text(encoding="utf-8")
        if re.search(r"(?<![\w./-])raw/[\w.-]", text):
            issues.append(W.err(w, "SITE_RAW_LEAK", "頁面出現 raw/ 路徑，可能洩漏未公開原始資料"))
        for ref in info.refs:
            parts = urlsplit(ref)
            if parts.scheme in ("http", "https", "mailto", "data"):
                continue
            if ref.startswith("//") or ref.startswith("/"):
                issues.append(W.err(w, "SITE_ROOT_URL", f"根目錄絕對路徑會破壞 GitHub Pages 子路徑：{ref}"))
                continue
            if parts.scheme:
                issues.append(W.err(w, "SITE_SCHEME", f"不允許的 URL scheme：{ref}"))
                continue
            frag = unquote(parts.fragment)
            if not parts.path:  # 純 #fragment
                if frag and frag not in info.ids:
                    issues.append(W.err(w, "SITE_ANCHOR", f"頁內錨點不存在：{ref}"))
                continue
            target = (f.parent / unquote(parts.path)).resolve()
            try:
                target.relative_to(site_dir.resolve())
            except ValueError:
                issues.append(W.err(w, "SITE_OUTSIDE", f"連結跳出網站根目錄：{ref}"))
                continue
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                issues.append(W.err(w, "SITE_BROKEN", f"連結目標不存在：{ref}"))
            elif frag and target in parsed and frag not in parsed[target].ids:
                issues.append(W.err(w, "SITE_ANCHOR", f"錨點不存在：{ref}"))
    for f in site_dir.rglob("*"):
        if f.is_file() and f.suffix.lower() in (".md", ".yaml", ".yml"):
            issues.append(W.err(f"{label}/{f.relative_to(site_dir).as_posix()}", "SITE_SOURCE_FILE",
                                "網站產物不應包含 Wiki 原始檔"))
    return issues


# ---------------------------------------------------------------------------
# 倉庫衛生
# ---------------------------------------------------------------------------
REQUIRED_GITIGNORE = ("raw/", ".venv/", "build/")


def validate_repo(paths: W.Paths) -> list[W.Issue]:
    issues: list[W.Issue] = []
    gi = paths.root / ".gitignore"
    if not gi.exists():
        return [W.err(".gitignore", "REPO_GITIGNORE", "缺少 .gitignore")]
    lines = {l.strip() for l in W.read_text(gi).splitlines()}
    for need in REQUIRED_GITIGNORE:
        if need not in lines:
            issues.append(W.err(".gitignore", "REPO_GITIGNORE", f"必須忽略 {need}"))
    return issues


# ---------------------------------------------------------------------------
# 主程式
# ---------------------------------------------------------------------------
def validate_experiments(paths: W.Paths, curriculum: dict | None = None, articles: list[W.Article] | None = None) -> list[W.Issue]:
    """Phase 5.5 Visual Debugger 實驗（wiki/practice/experiments/*.yaml）。

    EXP_SCHEMA：資料無法編譯（格式、行、參考、面板）；EXP_ARTICLE：對應文章不存在；EXP_CHAPTER：章節未登錄；
    EXP_UNVERIFIED：程式碼未建置驗證，或步驟與實際執行結果（輸出、紀錄、測試）不一致。
    """
    import experiments as EX
    curriculum = curriculum if curriculum is not None else W.load_curriculum(paths)
    articles = articles if articles is not None else W.collect_articles(paths)
    ids = {a.id for a in articles if not a.parse_error}
    chapters = {str(c.get("id")) for c in curriculum.get("chapters") or []} or {"CH08"}
    exps, errors = EX.load_experiments(paths)
    issues = [W.err(f, "EXP_SCHEMA", msg) for f, msg in errors]
    for e in exps:
        w = f"wiki/practice/experiments/{e['id']}.yaml"
        for a in e["articles"]:
            if a not in ids:
                issues.append(W.err(w, "EXP_ARTICLE", f"對應文章 {a} 不存在"))
        if e["chapter"] not in chapters:
            issues.append(W.err(w, "EXP_CHAPTER", f"章節 {e['chapter']} 未登錄於 chapters.yaml"))
        if e["verification"]["status"] != "verified":
            bad = "；".join(c["detail"] for c in e["verification"]["checks"] if not c["ok"]) or "沒有實際執行的證據"
            issues.append(W.err(w, "EXP_UNVERIFIED", f"實驗未通過驗證：{bad}"))
    return issues


def run_all(root: Path, extra_sites: list[Path] | None = None) -> tuple[list[W.Issue], dict]:
    paths = W.Paths(root)
    registry = W.load_registry(paths)
    curriculum = W.load_curriculum(paths)
    absorb_log = W.load_absorb_log(paths)
    articles = W.collect_articles(paths)
    issues: list[W.Issue] = []
    issues += validate_registry(registry, curriculum, paths, absorb_log)
    issues += validate_curriculum(curriculum, registry)
    issues += validate_chapters(paths, curriculum, articles)
    issues += validate_experiments(paths, curriculum, articles)
    issues += validate_articles(articles, registry, curriculum, paths)
    issues += validate_absorb_log(absorb_log, registry, articles)
    issues += validate_generated(paths, curriculum, articles, registry)
    issues += validate_publication_gate(articles, registry, curriculum)
    issues += validate_repo(paths)
    issues += validate_license_copies(paths, registry, articles)
    issues += validate_site(paths.docs, expect_mode="production")
    issues += validate_site_isolation(paths, articles)
    for site in extra_sites or []:
        issues += validate_site(site, expect_mode="preview")
    stats = {
        "sources": W.source_counts(registry),
        "articles": dict(Counter(a.status for a in articles if not a.parse_error)),
        "article_total": len(articles),
        "lessons_planned": len(curriculum.get("lessons", [])),
        "teaching_absorbed": len(W.countable_teaching_sources(registry, ("absorbed",))),
        "teaching_verified_or_absorbed": len(W.countable_teaching_sources(registry, ("verified", "absorbed"))),
    }
    return sorted(set(issues)), stats


def format_report(issues: list[W.Issue], stats: dict) -> str:
    errors = [i for i in issues if i.level == "error"]
    warnings = [i for i in issues if i.level == "warning"]
    s = stats["sources"]["by_status"]
    lines = [
        "# 驗證報告",
        "",
        f"- 結果：{'FAIL' if errors else 'PASS'}（errors {len(errors)}、warnings {len(warnings)}）",
        f"- 來源：共 {stats['sources']['total']} 筆；verified {s['verified']}、absorbed {s['absorbed']}、"
        f"pending {s['pending']}、blocked {s['blocked']}",
        f"- 發布門檻：已吸收教學來源 {stats['teaching_absorbed']}/{W.MIN_ABSORBED_TEACHING_SOURCES}"
        f"（verified 或 absorbed：{stats['teaching_verified_or_absorbed']}）",
        f"- Wiki 文章：{stats['article_total']} 篇 {stats['articles'] or ''}；課程規劃單元 {stats['lessons_planned']} 個",
        "",
    ]
    if issues:
        lines += ["## 問題清單", ""] + [f"- {i}" for i in issues]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ARCHITECT 驗證工具")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--site", type=Path, action="append", default=[], help="額外驗證的預覽站目錄")
    ap.add_argument("--report", type=Path, help="另存 Markdown 報告的路徑")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    sites = [(p if p.is_absolute() else root / p) for p in args.site]
    issues, stats = run_all(root, sites)
    report = format_report(issues, stats)
    sys.stdout.reconfigure(encoding="utf-8")
    print(report)
    if args.report:
        out = args.report if args.report.is_absolute() else root / args.report
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8", newline="\n")
    return 1 if any(i.level == "error" for i in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
