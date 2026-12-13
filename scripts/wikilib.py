"""ARCHITECT 共用函式庫：讀取 registry、curriculum、Wiki 文章，並提供 build.py 與 validate.py 共用的規則。

設計原則：
- 規則只在這裡定義一次（單一真相），build 與 validate 皆引用。
- 不寫入任何檔案；寫入動作只在 build.py 與 sources_tool.py。
- 所有輸出排序固定，確保可重複建置（deterministic）。
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import unquote, urlsplit

import yaml
from markdown_it import MarkdownIt

# ---------------------------------------------------------------------------
# 常數（規範請見 AGENTS.md §3、§6）
# ---------------------------------------------------------------------------
SOURCE_STATUSES = ("pending", "verified", "blocked", "absorbed")
SOURCE_ROLES = ("methodology", "teaching", "official")
SOURCE_TYPES = ("gist", "article", "series-index", "video", "course-material", "official-doc", "book", "other")
ARTICLE_STATUSES = ("draft", "reviewed", "published")
ARTICLE_KINDS = ("lesson", "concept")
SELF_SOURCE = "SELF"  # 自撰內容（自製範例、比喻）的來源標記

SOURCE_ID_RE = re.compile(r"^(MT\d{2}|MS\d{2}|S\d{2}(-\d{2})?)$")
# 既有（CH08）lesson ID 為 [OWMDCP] + 兩位數字；之後的章節加上「CHnn-」前綴（Phase 5.0，P50-D2）
LESSON_ID_RE = re.compile(r"^(CH\d{2}-)?[OWMDCP]\d{2}$")
CHAPTER_ID_RE = re.compile(r"^CH\d{2}$")
CHAPTER_STATUSES = ("draft", "published")
# 封面色只能用 style.css 已定義的分類色（.t-<color>）；新增顏色要同時修改 style.css
CHAPTER_COLORS = ("oop", "web", "mvc", "data-access", "comparisons", "practice")
CONCEPT_ID_RE = re.compile(r"^K-[a-z0-9]+(-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HASH_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
# 引文格式：[S02-01]、[S02-01 §封裝的目的]、[S03 @05:12-06:40]、[MS05 §Bind]
CITATION_RE = re.compile(r"\[((?:MT|MS)\d{2}|S\d{2}(?:-\d{2})?)(?:\s+([^\]\n]+))?\]")

REQUIRED_SOURCE_FIELDS = (
    "source_id", "role", "title", "author", "url", "alt_urls", "parent_id", "source_type",
    "published_at", "accessed_at", "status", "license", "applicable_version",
    "related_topics", "content_hash", "raw_path", "notes_path", "notes",
)
REQUIRED_FRONT_MATTER = (
    "id", "kind", "title", "summary", "tags", "prerequisites", "related",
    "sources", "version_scope", "status", "updated",
)
# reviewed / published 的 lesson 必備章節（H2 標題，依 AGENTS.md §6；Phase 2 起增加先修知識、重點整理、相關知識頁面，決策 I15）
LESSON_SECTIONS = (
    "學習目標", "先修知識", "白話解釋", "正式定義", "為何需要", "範例",
    "逐步解說", "常見誤解", "練習與解析", "重點整理", "延伸與來源", "相關知識頁面",
)
CONCEPT_SECTIONS = ("白話解釋", "正式定義", "常見誤解", "延伸與來源")

# 選填 front matter：code_verified（布林）。未填視為 false：頁面上的 C# / Razor 程式碼尚未編譯驗證（決策 I16）。
OPTIONAL_FRONT_MATTER = ("code_verified",)

# ---------------------------------------------------------------------------
# 程式碼區塊掃描（決策 I17）：MVC 5 / EF6 / C# 7.3 範例不得混入 ASP.NET Core、EF Core 或 C# 8+ 語法。
# 區塊 info 字串第一個字是語言；之後的旗標可豁免檢查，用於「刻意展示對照組」的比較範例：
#   ```csharp core     → 不檢查 ASP.NET Core API（例如 C01 的 Core 對照）
#   ```csharp efcore   → 不檢查 EF Core API
#   ```csharp modern   → 不檢查 C# 8 以上語法（例如說明 C# 版本差異）
# 只掃描下列語言的區塊；text、http、html、sql 等不掃描。
# ---------------------------------------------------------------------------
CODE_LANGS = ("csharp", "cs", "c#", "cshtml", "razor", "aspx-cs")
CODE_EXEMPT_FLAGS = {"core": "ART_CORE_API", "efcore": "ART_EFCORE_API", "modern": "ART_CSHARP_VERSION"}
CORE_API_PATTERNS = (
    (r"\bIActionResult\b", "IActionResult（ASP.NET Core；MVC 5 用 ActionResult）"),
    (r"\bMicrosoft\.AspNetCore\b", "Microsoft.AspNetCore 命名空間"),
    (r"\basp-(?:for|action|controller|route|validation-for|validation-summary|items|page)\b", "Tag Helper 屬性（asp-*）"),
    (r"@inject\b", "@inject（ASP.NET Core Razor 指示詞）"),
    (r"@addTagHelper\b", "@addTagHelper"),
    (r"\bAddControllersWithViews\b|\bAddMvc\s*\(", "Core 服務註冊（AddControllersWithViews / AddMvc）"),
    (r"\bbuilder\.Services\b|\bWebApplication\.CreateBuilder\b", "Core 主機設定（WebApplication / builder.Services）"),
    (r"\bMapControllerRoute\b", "MapControllerRoute（Core 路由）"),
    (r"\[FromBody\]|\[FromForm\]|\[FromQuery\]|\[FromRoute\]", "[From*] 繫結屬性（Core）"),
    (r"\bViewComponent\b", "View Component（Core）"),
    (r"\bNotFound\s*\(\s*\)", "NotFound()（Core；MVC 5 用 HttpNotFound()）"),
    (r"\bBadRequest\s*\(", "BadRequest()（Core；MVC 5 用 new HttpStatusCodeResult(HttpStatusCode.BadRequest)）"),
    (r"\bBind\s*\(\s*\"", "[Bind(\"...\")] 位置參數寫法（Core；MVC 5 用 Bind(Include = \"...\")）"),
)
EFCORE_API_PATTERNS = (
    (r"\bMicrosoft\.EntityFrameworkCore\b", "Microsoft.EntityFrameworkCore 命名空間"),
    (r"\bDbContextOptions\b", "DbContextOptions（EF Core）"),
    (r"\bUseSqlServer\b|\bUseSqlite\b|\bUseInMemoryDatabase\b", "Use* 提供者設定（EF Core）"),
    (r"\bAddDbContext\b", "AddDbContext（EF Core DI 註冊）"),
    (r"\bOnConfiguring\b", "OnConfiguring（EF Core）"),
    (r"\bModelBuilder\.Entity<.+>\(\)\.HasData\b|\.HasData\s*\(", "HasData 種子資料（EF Core）"),
    (r"\bdotnet\s+ef\b", "dotnet ef 命令列（EF Core）"),
)
CSHARP8_PATTERNS = (
    (r"\brecord\s+(?:class\s+|struct\s+)?[A-Z]\w*\s*[({]", "record 型別（C# 9）"),
    (r"\binit\s*;", "init 存取子（C# 9）"),
    (r"\?\?=", "??= 運算子（C# 8）"),
    (r"(?m)^\s*using\s+(?:var|[A-Z][\w.<>]*)\s+\w+\s*=", "using 宣告（C# 8）"),
    (r"(?m)^\s*namespace\s+[\w.]+\s*;", "檔案範圍 namespace（C# 10）"),
    (r"=\s*new\s*\(", "目標型別 new()（C# 9）"),
    (r"\bis\s+not\b", "is not 模式（C# 9）"),
    (r"\[\s*\^\d+\s*\]|\[\s*\d*\s*\.\.\s*\^?\d*\s*\]", "索引 / 範圍運算子 ^、..（C# 8）"),
    (r"\bswitch\s*\{", "switch 運算式（C# 8）"),
    (r"(?m)^\s*#nullable\b", "#nullable（C# 8）"),
    # 排除 C# 7.3 合法的可為 null 實值型別（DateTime?、Guid? 等）；小寫的 int?、bool? 本來就不會命中
    (r"\b(?!(?:DateTime|DateTimeOffset|TimeSpan|Guid|Decimal|Double|Single|Int16|Int32|Int64|Boolean|Byte|Char)\?)"
     r"(?:string|object|[A-Z]\w*)\?\s+\w+\s*[;=,){]", "可為 null 的參考型別註記 T?（C# 8）"),
)

# 發布門檻（AGENTS.md §11、G7）
MIN_ABSORBED_TEACHING_SOURCES = 5
TEACHING_ROLES = ("teaching", "official")
COUNTED_SOURCE_TYPES = ("article", "video", "course-material", "official-doc", "book")

GENERATED_BEGIN = "<!-- BEGIN GENERATED: catalog（由 scripts/build.py 產生，請勿手動修改此區段） -->"
GENERATED_END = "<!-- END GENERATED: catalog -->"

SITE_TITLE = "ARCHITECT — From Objects to Architecture"
SITE_SUBTITLE = "從物件到架構"


# ---------------------------------------------------------------------------
# 問題回報
# ---------------------------------------------------------------------------
@dataclass(frozen=True, order=True)
class Issue:
    level: str  # "error" | "warning"
    where: str
    code: str
    message: str

    def __str__(self) -> str:
        return f"[{self.level.upper()}] {self.code} @ {self.where}: {self.message}"


def err(where: str, code: str, message: str) -> Issue:
    return Issue("error", where, code, message)


def warn(where: str, code: str, message: str) -> Issue:
    return Issue("warning", where, code, message)


# ---------------------------------------------------------------------------
# 專案路徑
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Paths:
    root: Path

    @property
    def registry(self) -> Path:
        return self.root / "sources" / "registry.json"

    @property
    def wiki(self) -> Path:
        return self.root / "wiki"

    @property
    def curriculum(self) -> Path:
        return self.wiki / "curriculum.yaml"

    @property
    def chapters(self) -> Path:
        return self.wiki / "chapters.yaml"

    @property
    def index_md(self) -> Path:
        return self.wiki / "index.md"

    @property
    def backlinks(self) -> Path:
        return self.wiki / "_backlinks.json"

    @property
    def absorb_log(self) -> Path:
        return self.wiki / "_absorb_log.json"

    @property
    def templates(self) -> Path:
        return self.root / "templates"

    @property
    def docs(self) -> Path:
        return self.root / "docs"

    @property
    def preview(self) -> Path:
        return self.root / "build" / "preview"


# ---------------------------------------------------------------------------
# 讀取資料
# ---------------------------------------------------------------------------
def read_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if text.startswith("﻿"):
        text = text[1:]
    return text.replace("\r\n", "\n")


def load_json(path: Path) -> Any:
    return json.loads(read_text(path))


def load_registry(paths: Paths) -> dict:
    return load_json(paths.registry)


def load_chapters(paths: Paths) -> dict:
    """wiki/chapters.yaml（多章節 registry）。檔案不存在時回傳空的 registry，沿用單一 curriculum.yaml。"""
    if not paths.chapters.exists():
        return {"schema_version": 1, "default_chapter": None, "chapters": []}
    data = yaml.safe_load(read_text(paths.chapters)) or {}
    if not isinstance(data.get("chapters"), list):
        data["chapters"] = []
    return data


def chapter_curriculum_path(paths: Paths, chapter: dict) -> Path:
    return paths.wiki / str(chapter.get("curriculum") or "")


def load_curriculum(paths: Paths) -> dict:
    """回傳合併後的 curriculum：tracks、lessons 為所有章節的合集，每筆帶 chapter 欄位；
    chapters 為依 number 排序的章節（含 track_ids、lesson_ids）。沒有 chapters.yaml 時只讀 curriculum.yaml。"""
    reg = load_chapters(paths)
    if not reg["chapters"]:
        data = yaml.safe_load(read_text(paths.curriculum)) or {}
        data.setdefault("tracks", [])
        data.setdefault("lessons", [])
        data["chapters"] = []
        return data
    merged: dict = {"tracks": [], "lessons": [], "chapters": [], "default_chapter": reg.get("default_chapter")}
    for ch in sorted((c for c in reg["chapters"] if isinstance(c, dict)), key=lambda c: (c.get("number") or 0, str(c.get("id")))):
        cid = ch.get("id")
        cpath = chapter_curriculum_path(paths, ch)
        cur: dict = {}
        if cpath.is_file():
            cur = yaml.safe_load(read_text(cpath)) or {}
        tracks = [{**t, "chapter": cid} for t in cur.get("tracks") or [] if isinstance(t, dict)]
        lessons = [{**l, "chapter": cid} for l in cur.get("lessons") or [] if isinstance(l, dict)]
        merged["tracks"] += tracks
        merged["lessons"] += lessons
        merged["chapters"].append({**ch, "track_ids": [t.get("id") for t in tracks],
                                   "lesson_ids": [l.get("id") for l in lessons], "curriculum_found": cpath.is_file()})
    return merged


def chapter_of(curriculum: dict, lesson_id: str) -> dict | None:
    """lesson 所屬的章節（沒有 chapters.yaml 時為 None）。"""
    cid = next((l.get("chapter") for l in curriculum.get("lessons", []) if l.get("id") == lesson_id), None)
    return next((c for c in curriculum.get("chapters", []) if c.get("id") == cid), None)


def visible_chapter_ids(curriculum: dict, mode: str) -> set[str] | None:
    """本次建置要呈現的章節：正式站只含 status: published，預覽站含全部。沒有 chapters.yaml 時回傳 None（不過濾）。"""
    chapters = curriculum.get("chapters") or []
    if not chapters:
        return None
    return {c["id"] for c in chapters if mode != "production" or c.get("status") == "published"}


def filter_curriculum(curriculum: dict, chapter_ids: set[str] | None) -> dict:
    """只保留指定章節的 tracks、lessons、chapters（None 表示不過濾）。"""
    if chapter_ids is None:
        return curriculum
    return {**curriculum,
            "tracks": [t for t in curriculum.get("tracks", []) if t.get("chapter") in chapter_ids],
            "lessons": [l for l in curriculum.get("lessons", []) if l.get("chapter") in chapter_ids],
            "chapters": [c for c in curriculum.get("chapters", []) if c.get("id") in chapter_ids]}


def load_absorb_log(paths: Paths) -> dict:
    if not paths.absorb_log.exists():
        return {"schema_version": 1, "entries": []}
    return load_json(paths.absorb_log)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


# ---------------------------------------------------------------------------
# Wiki 文章
# ---------------------------------------------------------------------------
@dataclass
class Article:
    path: Path          # 絕對路徑
    rel: str            # 相對 wiki/ 的 POSIX 路徑，例如 oop/O01-oop-intro.md
    meta: dict
    body: str
    parse_error: str | None = None
    links: list[str] = field(default_factory=list)
    citations: list[tuple[str, str | None]] = field(default_factory=list)
    headings: list[str] = field(default_factory=list)
    code_blocks: list[tuple[str, str, int]] = field(default_factory=list)  # (info, content, 正文行號)

    @property
    def id(self) -> str:
        return str(self.meta.get("id", ""))

    @property
    def status(self) -> str:
        return str(self.meta.get("status", ""))


def split_front_matter(text: str) -> tuple[dict, str]:
    """回傳 (front matter dict, 正文)。格式錯誤時拋出 ValueError。"""
    if not text.startswith("---\n"):
        raise ValueError("缺少 YAML front matter（檔案需以 --- 開頭）")
    end = text.find("\n---\n", 4)
    if end == -1:
        if text.endswith("\n---"):
            end = len(text) - 4
        else:
            raise ValueError("front matter 未以 --- 結束")
    raw = text[4:end]
    body = text[end + 5:]
    meta = yaml.safe_load(raw)
    if not isinstance(meta, dict):
        raise ValueError("front matter 必須是 YAML mapping")
    # YAML 會把日期解析成 date 物件，統一轉為字串
    for key, value in list(meta.items()):
        if hasattr(value, "isoformat"):
            meta[key] = value.isoformat()
    return meta, body


def make_markdown() -> MarkdownIt:
    # html=False：Markdown 中的原始 HTML 一律跳脫，避免 XSS 與版型被破壞
    return MarkdownIt("commonmark", {"html": False, "linkify": False, "typographer": False}).enable("table")


def _walk_inline(tokens):
    for tok in tokens:
        if tok.type == "inline" and tok.children:
            yield from tok.children


def analyse_body(md: MarkdownIt, body: str) -> tuple[list[str], list[tuple[str, str | None]], list[str]]:
    """以 Markdown token 分析正文：連結、引文、H2 標題。程式碼區塊內的文字不會被誤判。"""
    links, citations, headings, _blocks = analyse_body_full(md, body)
    return links, citations, headings


def analyse_body_full(md: MarkdownIt, body: str):
    """同 analyse_body，另回傳程式碼區塊 [(info, content, 行號)]。"""
    tokens = md.parse(body)
    links: list[str] = []
    citations: list[tuple[str, str | None]] = []
    headings: list[str] = []
    blocks: list[tuple[str, str, int]] = []
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open" and tok.tag == "h2" and i + 1 < len(tokens):
            headings.append(tokens[i + 1].content.strip())
        elif tok.type in ("fence", "code_block"):
            line = (tok.map[0] + 1) if tok.map else 0
            blocks.append((tok.info.strip() if tok.type == "fence" else "", tok.content, line))
    for child in _walk_inline(tokens):
        if child.type == "link_open":
            links.append(str(child.attrGet("href") or ""))
        elif child.type == "image":
            links.append(str(child.attrGet("src") or ""))
        elif child.type == "text":
            for m in CITATION_RE.finditer(child.content):
                citations.append((m.group(1), m.group(2)))
    return links, citations, headings, blocks


def code_language(info: str) -> tuple[str, set[str]]:
    words = info.lower().split()
    return (words[0] if words else ""), set(words[1:])


def scan_code_block(info: str, content: str) -> list[tuple[str, str, str]]:
    """回傳 [(issue code, 說明, 命中的文字)]。只掃描 C# / Razor 區塊；註解行（// 開頭）不掃描。"""
    lang, flags = code_language(info)
    if lang not in CODE_LANGS:
        return []
    exempt = {CODE_EXEMPT_FLAGS[f] for f in flags if f in CODE_EXEMPT_FLAGS}
    text = "\n".join("" if l.lstrip().startswith(("//", "@*")) else l for l in content.splitlines())
    found: list[tuple[str, str, str]] = []
    for code, patterns in (("ART_CORE_API", CORE_API_PATTERNS), ("ART_EFCORE_API", EFCORE_API_PATTERNS),
                           ("ART_CSHARP_VERSION", CSHARP8_PATTERNS)):
        if code in exempt:
            continue
        for pattern, label in patterns:
            m = re.search(pattern, text)
            if m:
                found.append((code, label, m.group(0).strip()))
    return found


def has_compilable_code(art: "Article") -> bool:
    """文章是否含 C# / Razor 程式碼區塊（用於顯示「尚未編譯驗證」提示）。"""
    return any(code_language(info)[0] in CODE_LANGS for info, _c, _l in art.code_blocks)


# ---------------------------------------------------------------------------
# Wiki ↔ 範例程式碼同步（Phase 3，決策 P3-I1～P3-I4）
# 區塊 info 字串的旗標：
#   src=<專案根目錄相對路徑>#<區域名稱>  → 內容必須與該檔案中 `#region wiki:<區域名稱>` … `#endregion` 之間的程式碼一致
#   sketch                               → 示意片段（不是完整可編譯單元），未單獨驗證
#   core / efcore / modern               → 對照組（非 MVC 5 / EF6 / C# 7.3），不編譯
# 範例檔中的區域標記：C# `#region wiki:X`；Razor `@* #region wiki:X *@`；JavaScript `// #region wiki:X`。
# 「已驗證」需要：內容同步，且 reports/evidence/<oop|mvc5>-latest.json 結果為 PASS、記錄的檔案雜湊與目前檔案相同。
# ---------------------------------------------------------------------------
SYNC_LANGS = CODE_LANGS + ("javascript", "js")
EVIDENCE_FOR_PREFIX = (("examples/oop/", "oop"), ("examples/mvc5/", "mvc5"))
REGION_BEGIN_RE = re.compile(r"^\s*(?:@\*\s*)?(?://\s*)?#region\s+wiki:(?P<name>[\w.-]+)\s*(?:\*@)?\s*$")
REGION_END_RE = re.compile(r"^\s*(?:@\*\s*)?(?://\s*)?#endregion\b.*$")
CONTRAST_FLAGS = ("core", "efcore", "modern")


def code_src(info: str) -> tuple[str, str] | None:
    """從 info 字串取出 (檔案路徑, 區域名稱)；沒有 src= 旗標時回傳 None。"""
    for word in info.split()[1:]:
        if word.startswith("src="):
            target = word[4:]
            path, _, region = target.partition("#")
            return path, region
    return None


def _normalize_code(text: str) -> list[str]:
    lines = [l.rstrip() for l in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    indents = [len(l) - len(l.lstrip(" ")) for l in lines if l.strip()]
    cut = min(indents) if indents else 0
    return [l[cut:] for l in lines]


def extract_region(file_text: str, region: str) -> str | None:
    """取出 `#region wiki:<region>` 與對應 `#endregion` 之間的內容（支援巢狀 region）。"""
    lines = file_text.replace("\r\n", "\n").split("\n")
    for i, line in enumerate(lines):
        m = REGION_BEGIN_RE.match(line)
        if m and m.group("name") == region:
            depth, body = 1, []
            for inner in lines[i + 1:]:
                if REGION_BEGIN_RE.match(inner) or re.match(r"^\s*#region\b", inner):
                    depth += 1
                elif REGION_END_RE.match(inner):
                    depth -= 1
                    if depth == 0:
                        return "\n".join(body)
                    continue
                if depth >= 1 and not (re.match(r"^\s*#region\b", inner) or REGION_BEGIN_RE.match(inner)):
                    body.append(inner)
            return None
    return None


def load_evidence(root: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for _prefix, name in EVIDENCE_FOR_PREFIX:
        p = root / "reports" / "evidence" / f"{name}-latest.json"
        if p.exists():
            try:
                out[name] = json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
    return out


def classify_code_block(info: str, content: str, root: Path, evidence: dict[str, dict]) -> dict:
    """回傳 {'kind', 'label', 'detail', 'error'}。

    kind：verified / verified-compile-fail / verified-browser / synced-script / synced-unverified / drift / missing / sketch / sketch-official / sketch-antipattern / contrast / unlabeled / none
    error：同步檢查失敗時的 (issue code, 說明)；其餘為 None。
    """
    lang, flags = code_language(info)
    src = code_src(info)
    if src:
        rel, region = src
        path = (root / rel)
        if not rel or not region or not path.is_file():
            return {"kind": "missing", "label": "同步錯誤：找不到範例檔", "detail": f"{rel}#{region}",
                    "error": ("ART_CODE_SRC_MISSING", f"找不到範例檔或未指定區域：{rel}#{region}")}
        region_text = extract_region(read_text(path), region)
        if region_text is None:
            return {"kind": "missing", "label": "同步錯誤：找不到區域", "detail": f"{rel}#{region}",
                    "error": ("ART_CODE_SRC_MISSING", f"{rel} 中沒有 #region wiki:{region}")}
        if _normalize_code(region_text) != _normalize_code(content):
            return {"kind": "drift", "label": "與範例專案不同步", "detail": f"{rel}#{region}",
                    "error": ("ART_CODE_SRC_DRIFT", f"內容與 {rel}#{region} 不一致（請以範例檔為準更新）")}
        name = next((n for prefix, n in EVIDENCE_FOR_PREFIX if rel.startswith(prefix)), None)
        ev = evidence.get(name or "")
        current = sha256_file(path)
        verified = bool(ev and ev.get("result") == "PASS" and (ev.get("inputs") or {}).get(rel) == current)
        if not verified:
            return {"kind": "synced-unverified", "label": "自製範例，已同步範例檔，但尚無對應的建置證據", "detail": f"{rel}#{region}",
                    "error": None}
        if lang in ("javascript", "js"):
            bt = [s for s in ev.get("steps", []) if str(s.get("step", "")).startswith("BT-")]
            if bt and all(s.get("ok") for s in bt):
                return {"kind": "verified-browser",
                        "label": f"自製範例，已與範例專案同步，並在真實瀏覽器（Chromium，Playwright）中操作測試（{len(bt)} 項 BT 測試通過）",
                        "detail": f"{rel}#{region}", "error": None}
            return {"kind": "synced-script", "label": "自製範例，已與範例專案同步；JavaScript 不經編譯，尚未在瀏覽器中實際執行",
                    "detail": f"{rel}#{region}", "error": None}
        if "/compile-fail/" in rel:
            return {"kind": "verified-compile-fail", "label": "自製範例，已驗證：此練習預期編譯失敗，錯誤碼已實測",
                    "detail": f"{rel}#{region}", "error": None}
        return {"kind": "verified", "label": "自製範例，已驗證：與範例專案同步，且該專案已實際建置與測試",
                "detail": f"{rel}#{region}", "error": None}
    if lang not in SYNC_LANGS:
        return {"kind": "none", "label": "", "detail": "", "error": None}
    if flags & set(CONTRAST_FLAGS):
        return {"kind": "contrast", "label": "對照用程式碼（非 MVC 5 / EF6 / C# 7.3），未編譯", "detail": "", "error": None}
    if "sketch" in flags:
        if "antipattern" in flags:
            return {"kind": "sketch-antipattern", "label": "反例：刻意寫錯的程式碼，用於找錯或說明問題，不可照抄；未編譯",
                    "detail": "", "error": None}
        if "official" in flags:
            return {"kind": "sketch-official", "label": "示意：改寫自官方文件範例（出處見本頁引用），未編譯；行為依本頁列出的測試",
                    "detail": "", "error": None}
        return {"kind": "sketch", "label": "示意片段：不是完整可編譯單元，未單獨驗證", "detail": "", "error": None}
    return {"kind": "unlabeled", "label": "尚未驗證", "detail": "", "error": None}


def code_blocks_verified(art: "Article", root: Path, evidence: dict[str, dict]) -> tuple[bool, list[str]]:
    """code_verified: true 的條件：所有 C# / Razor 區塊（對照組除外）都已同步且有建置證據。回傳 (是否成立, 不符的說明)。"""
    problems = []
    for info, content, line in art.code_blocks:
        lang, flags = code_language(info)
        if lang not in CODE_LANGS or flags & set(CONTRAST_FLAGS):
            continue
        c = classify_code_block(info, content, root, evidence)
        if c["kind"] not in ("verified", "verified-compile-fail"):
            problems.append(f"第 {line} 行區塊：{c['label']}")
    return (not problems), problems


def collect_articles(paths: Paths, md: MarkdownIt | None = None) -> list[Article]:
    md = md or make_markdown()
    articles: list[Article] = []
    if not paths.wiki.exists():
        return articles
    for path in sorted(paths.wiki.rglob("*.md")):
        rel = path.relative_to(paths.wiki).as_posix()
        # 根目錄的 index.md、log.md 等管理文件不是知識文章
        if "/" not in rel:
            continue
        name = path.name
        if name.startswith("_") or name.lower() == "readme.md":
            continue
        text = read_text(path)
        try:
            meta, body = split_front_matter(text)
            art = Article(path=path, rel=rel, meta=meta, body=body)
            art.links, art.citations, art.headings, art.code_blocks = analyse_body_full(md, body)
        except (ValueError, yaml.YAMLError) as exc:
            art = Article(path=path, rel=rel, meta={}, body=text, parse_error=str(exc))
        articles.append(art)
    return articles


def resolve_wiki_link(article: Article, href: str, wiki_dir: Path) -> tuple[str, Path | None, str]:
    """分類連結。回傳 (kind, 目標路徑, fragment)。

    kind: external | anchor | root-relative | wiki-md | wiki-other
    """
    if href.startswith("#"):
        return "anchor", None, href[1:]
    parts = urlsplit(href)
    if parts.scheme or href.startswith("//"):
        return "external", None, ""
    if href.startswith("/"):
        return "root-relative", None, ""
    target = (article.path.parent / unquote(parts.path)).resolve()
    kind = "wiki-md" if parts.path.endswith(".md") else "wiki-other"
    return kind, target, parts.fragment


def article_by_path(articles: list[Article]) -> dict[Path, Article]:
    return {a.path.resolve(): a for a in articles if not a.parse_error}


def included_statuses(mode: str) -> tuple[str, ...]:
    if mode == "production":
        return ("published",)
    if mode == "preview":
        return ARTICLE_STATUSES
    raise ValueError(f"未知的建置模式：{mode}")


# ---------------------------------------------------------------------------
# 來源統計
# ---------------------------------------------------------------------------
def source_counts(registry: dict) -> dict:
    counts = {s: 0 for s in SOURCE_STATUSES}
    by_role: dict[str, dict[str, int]] = {}
    for src in registry.get("sources", []):
        st = src.get("status")
        if st in counts:
            counts[st] += 1
        role = src.get("role", "?")
        by_role.setdefault(role, {s: 0 for s in SOURCE_STATUSES})
        if st in SOURCE_STATUSES:
            by_role[role][st] += 1
    return {"total": len(registry.get("sources", [])), "by_status": counts, "by_role": by_role}


def countable_teaching_sources(registry: dict, statuses: tuple[str, ...]) -> list[dict]:
    """計入發布門檻的教學來源：role 為 teaching/official、非系列入口、狀態符合。"""
    return [
        s for s in registry.get("sources", [])
        if s.get("role") in TEACHING_ROLES
        and s.get("source_type") in COUNTED_SOURCE_TYPES
        and s.get("status") in statuses
    ]


def track_of_topics(topics: list[str], curriculum: dict) -> set[str]:
    lesson_track = {l["id"]: l["track"] for l in curriculum.get("lessons", [])}
    return {lesson_track[t] for t in topics if t in lesson_track}


# ---------------------------------------------------------------------------
# 衍生資料：反向連結與索引
# ---------------------------------------------------------------------------
def compute_backlinks(articles: list[Article], wiki_dir: Path) -> dict:
    by_path = article_by_path(articles)
    edges: dict[str, set[str]] = {}
    for art in articles:
        if art.parse_error or not art.id:
            continue
        targets: set[str] = set()
        for key in ("prerequisites", "related"):
            for t in art.meta.get(key) or []:
                targets.add(str(t))
        for href in art.links:
            kind, target, _ = resolve_wiki_link(art, href, wiki_dir)
            if kind == "wiki-md" and target in by_path:
                targets.add(by_path[target].id)
        targets.discard(art.id)
        for t in targets:
            edges.setdefault(t, set()).add(art.id)
    return {
        "schema_version": 1,
        "generated_by": "scripts/build.py",
        "backlinks": {k: sorted(v) for k, v in sorted(edges.items())},
    }


def render_index_catalog(curriculum: dict, articles: list[Article], registry: dict) -> str:
    """wiki/index.md 的自動產生區段。內容只依輸入資料決定，不含時間戳記。"""
    art_by_id = {a.id: a for a in articles if not a.parse_error and a.id}
    tracks = {t["id"]: t for t in curriculum.get("tracks", [])}
    lines: list[str] = [GENERATED_BEGIN, "", "## 教學路線與先修關係", ""]
    for track_id, track in tracks.items():
        lessons = [l for l in curriculum.get("lessons", []) if l.get("track") == track_id]
        if not lessons:
            continue
        lines += [f"### {track['title']}（`wiki/{track['dir']}/`）", "",
                  "| ID | 單元 | 範圍 | 先修 | 文章狀態 |", "|---|---|---|---|---|"]
        for l in lessons:
            art = art_by_id.get(l["id"])
            if art:
                status = f"[{art.status}]({art.rel})"
            else:
                status = "planned（尚無文章）"
            prereq = "、".join(l.get("prerequisites") or []) or "—"
            lines.append(f"| {l['id']} | {l['title']} | {l.get('scope', '')} | {prereq} | {status} |")
        lines.append("")
    concepts = sorted((a for a in art_by_id.values() if a.meta.get("kind") == "concept"), key=lambda a: a.id)
    lines += ["## 概念頁", ""]
    if concepts:
        for a in concepts:
            lines.append(f"- [{a.id} {a.meta.get('title', '')}]({a.rel}) — {a.meta.get('summary', '')}（{a.status}）")
    else:
        lines.append("目前沒有概念頁。")
    stats = source_counts(registry)
    bs = stats["by_status"]
    lines += ["", "## 來源狀態", "",
              f"共 {stats['total']} 筆：verified {bs['verified']}、absorbed {bs['absorbed']}、"
              f"pending {bs['pending']}、blocked {bs['blocked']}。詳見 `sources/registry.json`。", "",
              GENERATED_END]
    return "\n".join(lines)


def replace_generated_region(text: str, region: str) -> str:
    start = text.find(GENERATED_BEGIN)
    end = text.find(GENERATED_END)
    if start == -1 or end == -1 or end < start:
        raise ValueError("index.md 缺少自動產生區段標記")
    return text[:start] + region + text[end + len(GENERATED_END):]


def extract_generated_region(text: str) -> str | None:
    start = text.find(GENERATED_BEGIN)
    end = text.find(GENERATED_END)
    if start == -1 or end == -1 or end < start:
        return None
    return text[start:end + len(GENERATED_END)]


def dump_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


def heading_id(text: str, used: set[str]) -> str:
    """標題錨點：保留中英文與數字，空白轉為連字號；重複時加序號。Wiki 連結 #錨點 須使用相同規則。"""
    base = re.sub(r"[^\w\- ]", "", text.strip().lower(), flags=re.UNICODE)
    base = re.sub(r"\s+", "-", base).strip("-") or "section"
    slug, n = base, 2
    while slug in used:
        slug, n = f"{base}-{n}", n + 1
    used.add(slug)
    return slug


def posix_rel(from_dir: PurePosixPath, to: PurePosixPath) -> str:
    """計算站內相對 URL（GitHub Pages 子路徑相容）。"""
    from_parts = [p for p in from_dir.parts if p not in (".", "")]
    to_parts = [p for p in to.parts if p not in (".", "")]
    i = 0
    while i < min(len(from_parts), len(to_parts)) and from_parts[i] == to_parts[i]:
        i += 1
    rel = [".."] * (len(from_parts) - i) + to_parts[i:]
    return "/".join(rel) or "."
