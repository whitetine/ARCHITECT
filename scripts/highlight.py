"""建置時的程式碼語法高亮（不依賴第三方函式庫或 CDN；決策 P4-D3）。

以正規表示式把程式碼切成 (類別, 文字) 片段，再輸出 <span class="tok-…">。只做「閱讀輔助」等級的高亮，
不是完整的語法剖析；遇到無法辨識的內容一律當成一般文字輸出（仍會 HTML 跳脫）。

支援：C#、Razor（cshtml）、HTML / XML、JavaScript、SQL、PowerShell、HTTP、JSON、YAML、Shell；其他語言不高亮。
"""
from __future__ import annotations

import html
import re

LANG_ALIASES = {
    "cs": "csharp", "c#": "csharp", "csharp": "csharp", "aspx-cs": "csharp",
    "cshtml": "razor", "razor": "razor",
    "html": "html", "xml": "xml", "config": "xml",
    "js": "javascript", "javascript": "javascript",
    "sql": "sql", "tsql": "sql",
    "powershell": "powershell", "ps1": "powershell", "pwsh": "powershell",
    "http": "http", "json": "json", "yaml": "yaml", "yml": "yaml",
    "bash": "shell", "sh": "shell", "shell": "shell", "console": "shell",
    "text": "text", "txt": "text", "": "text",
}

LANG_LABELS = {
    "csharp": "C#", "razor": "Razor（cshtml）", "html": "HTML", "xml": "XML", "javascript": "JavaScript",
    "sql": "SQL", "powershell": "PowerShell", "http": "HTTP", "json": "JSON", "yaml": "YAML", "shell": "Shell",
    "text": "文字 / 圖解",
}

CS_KEYWORDS = (
    "abstract as base bool break byte case catch char checked class const continue decimal default delegate do double "
    "else enum event explicit extern false finally fixed float for foreach get goto if implicit in int interface "
    "internal is lock long namespace new null object operator out override params partial private protected public "
    "readonly ref return sbyte sealed set short sizeof stackalloc static string struct switch this throw true try "
    "typeof uint ulong unchecked unsafe ushort using value var virtual void volatile while async await nameof when "
    "where yield dynamic"
).split()
JS_KEYWORDS = (
    "async await break case catch class const continue debugger default delete do else export extends false finally "
    "for function if import in instanceof let new null of return super switch this throw true try typeof undefined "
    "var void while yield"
).split()
SQL_KEYWORDS = (
    "select from where insert into values update set delete create table alter drop index primary key foreign "
    "references not null identity int nvarchar varchar datetime bit join inner left right outer on and or order by "
    "group having top as distinct count exists begin end if database use go declare exec union all in is like "
    "constraint default unique case when then else asc desc nocount rollback commit transaction single_user with "
    "immediate"
).split()


def _kw(words) -> str:
    return r"\b(?:" + "|".join(sorted(map(re.escape, words), key=len, reverse=True)) + r")\b"


# 每種語言：依序嘗試的 (類別, 正規表示式)；第一個符合者勝出。類別 None 代表一般文字。
_RULES: dict[str, list[tuple[str | None, str]]] = {
    "csharp": [
        ("comment", r"//[^\n]*|/\*[\s\S]*?\*/"),
        ("meta", r"^[ \t]*#[a-z]+[^\n]*"),
        ("string", r'\$@"(?:[^"]|"")*"|@\$"(?:[^"]|"")*"|@"(?:[^"]|"")*"|\$?"(?:\\.|[^"\\\n])*"'),
        ("string", r"'(?:\\.|[^'\\\n])'"),
        ("attr", r"(?<=\[)[A-Z][A-Za-z0-9_]*(?=[\](])"),
        ("keyword", _kw(CS_KEYWORDS)),
        ("number", r"\b\d+(?:\.\d+)?[mMdDfFlLuU]?\b"),
        ("type", r"\b[A-Z][A-Za-z0-9_]*\b"),
        ("ident", r"\b[a-z_][A-Za-z0-9_]*\b"),
    ],
    "javascript": [
        ("comment", r"//[^\n]*|/\*[\s\S]*?\*/"),
        ("string", r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`'),
        ("keyword", _kw(JS_KEYWORDS)),
        ("number", r"\b\d+(?:\.\d+)?\b"),
        ("type", r"\b[A-Z][A-Za-z0-9_]*\b"),
        ("ident", r"\b[a-z_$][A-Za-z0-9_$]*\b"),
    ],
    "sql": [
        ("comment", r"--[^\n]*|/\*[\s\S]*?\*/"),
        ("string", r"N?'(?:''|[^'])*'"),
        ("keyword", r"(?i:" + _kw(SQL_KEYWORDS) + ")"),
        ("number", r"\b\d+(?:\.\d+)?\b"),
        ("variable", r"@@?[A-Za-z_][A-Za-z0-9_]*"),
        ("type", r"\[[^\]\n]+\]"),
    ],
    "powershell": [
        ("comment", r"<#[\s\S]*?#>|#[^\n]*"),
        ("string", r'"(?:`.|[^"`])*"|\'(?:\'\'|[^\'])*\''),
        ("variable", r"\$[A-Za-z_][A-Za-z0-9_:]*|\$\{[^}]+\}"),
        ("keyword", r"(?i:\b(?:if|else|elseif|foreach|for|while|function|return|param|try|catch|finally|throw|in)\b)"),
        ("type", r"\b[A-Z][a-z]+-[A-Z][A-Za-z]+\b"),
        ("attr", r"(?<=\s)-[A-Za-z][A-Za-z0-9]*"),
        ("number", r"\b\d+(?:\.\d+)?\b"),
    ],
    "json": [
        ("attr", r'"(?:\\.|[^"\\])*"(?=\s*:)'),
        ("string", r'"(?:\\.|[^"\\])*"'),
        ("keyword", r"\b(?:true|false|null)\b"),
        ("number", r"-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b"),
    ],
    "yaml": [
        ("comment", r"#[^\n]*"),
        ("attr", r"^[ \t-]*[A-Za-z_][\w-]*(?=\s*:)"),
        ("string", r'"(?:\\.|[^"\\])*"|\'(?:\'\'|[^\'])*\''),
        ("keyword", r"\b(?:true|false|null)\b"),
        ("number", r"\b\d+(?:\.\d+)?\b"),
    ],
    "shell": [
        ("comment", r"#[^\n]*"),
        ("string", r'"(?:\\.|[^"\\])*"|\'[^\']*\''),
        ("variable", r"\$[A-Za-z_][A-Za-z0-9_]*"),
        ("attr", r"(?<=\s)--?[A-Za-z][\w-]*"),
    ],
}

_COMPILED = {lang: re.compile("|".join(f"(?P<g{i}>{pat})" for i, (_c, pat) in enumerate(rules)), re.M)
             for lang, rules in _RULES.items()}


def _scan(lang: str, code: str) -> list[tuple[str | None, str]]:
    rules = _RULES[lang]
    out: list[tuple[str | None, str]] = []
    pos = 0
    for m in _COMPILED[lang].finditer(code):
        if m.start() > pos:
            out.append((None, code[pos:m.start()]))
        idx = int(m.lastgroup[1:])
        cls = rules[idx][0]
        out.append((None if cls == "ident" else cls, m.group(0)))
        pos = m.end()
    if pos < len(code):
        out.append((None, code[pos:]))
    return out


_MARKUP_RE = re.compile(
    r"(?P<comment><!--[\s\S]*?-->)"
    r"|(?P<razorcomment>@\*[\s\S]*?\*@)"
    r"|(?P<tag></?[A-Za-z][\w:.-]*)(?P<attrs>(?:\s+[^\s=>/]+(?:\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+))?)*)\s*(?P<close>/?>)"
    r"|(?P<razor>@(?:model|using|section|foreach|if|else|for|while|switch|helper|functions|inherits)\b"
    r"|@[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)*|@\(|@\{|@:)"
)
_ATTR_RE = re.compile(r"(\s+)([^\s=>/]+)(?:(\s*=\s*)(\"[^\"]*\"|'[^']*'|[^\s>]+))?")


def _scan_markup(code: str, razor: bool) -> list[tuple[str | None, str]]:
    out: list[tuple[str | None, str]] = []
    pos = 0
    for m in _MARKUP_RE.finditer(code):
        if m.group("razorcomment") and not razor:
            continue
        if m.group("razor") and not razor:
            continue
        if m.start() > pos:
            out.append((None, code[pos:m.start()]))
        if m.group("comment") or m.group("razorcomment"):
            out.append(("comment", m.group(0)))
        elif m.group("razor"):
            out.append(("razor", m.group("razor")))
        else:
            out.append(("tag", m.group("tag")))
            attrs = m.group("attrs") or ""
            apos = 0
            for a in _ATTR_RE.finditer(attrs):
                if a.start() > apos:                       # 例如 Razor 的 "@Url.Action("Reply")"：引號內還有引號
                    out.append(("string", attrs[apos:a.start()]))
                out.append((None, a.group(1)))
                out.append(("attr", a.group(2)))
                if a.group(3):
                    out.append((None, a.group(3)))
                    out.append(("string", a.group(4)))
                apos = a.end()
            if apos < len(attrs):
                out.append(("string", attrs[apos:]))
            gap = m.group(0)[len(m.group("tag")) + len(m.group("attrs") or ""):-len(m.group("close"))]
            if gap:
                out.append((None, gap))
            out.append(("tag", m.group("close")))
        pos = m.end()
    if pos < len(code):
        out.append((None, code[pos:]))
    if razor:   # Razor：標記以外的文字裡若有 C# 關鍵字（例如 @foreach 之後的 var、in），再以 C# 規則掃描
        refined: list[tuple[str | None, str]] = []
        for cls, text in out:
            if cls is None and re.search(_kw(CS_KEYWORDS) + r"|\"", text):
                refined += [(c if c in ("keyword", "string", "number") else None, t) for c, t in _scan("csharp", text)]
            else:
                refined.append((cls, text))
        out = refined
    return out


def _scan_http(code: str) -> list[tuple[str | None, str]]:
    out: list[tuple[str | None, str]] = []
    in_body = False
    for i, line in enumerate(code.split("\n")):
        if i:
            out.append((None, "\n"))
        if in_body or not line.strip():
            in_body = in_body or (i > 0 and not line.strip())
            out.append((None, line))
            continue
        m = re.match(r"^(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)(\s+\S+)(\s+HTTP/[\d.]+)?(.*)$", line)
        s = re.match(r"^(HTTP/[\d.]+)(\s+\d{3})(.*)$", line)
        h = re.match(r"^([A-Za-z][\w-]*)(:)(.*)$", line)
        if m:
            out += [("keyword", m.group(1)), ("string", m.group(2)), ("type", m.group(3) or ""), (None, m.group(4))]
        elif s:
            out += [("type", s.group(1)), ("number", s.group(2)), (None, s.group(3))]
        elif h:
            out += [("attr", h.group(1)), (None, h.group(2) + h.group(3))]
        else:
            out.append((None, line))
    return out


def tokenize(lang: str, code: str) -> list[tuple[str | None, str]]:
    key = LANG_ALIASES.get(lang.lower(), "text")
    if key in _RULES:
        return _scan(key, code)
    if key in ("html", "xml"):
        return _scan_markup(code, razor=False)
    if key == "razor":
        return _scan_markup(code, razor=True)
    if key == "http":
        return _scan_http(code)
    return [(None, code)]


def highlight_lines(lang: str, code: str) -> list[str]:
    """回傳每一行的 HTML（已跳脫、已加上 span）；跨行的註解或字串會在每行各自開關 span。"""
    lines: list[list[str]] = [[]]
    for cls, text in tokenize(lang, code.rstrip("\n")):
        if not text:
            continue
        parts = text.split("\n")
        for j, part in enumerate(parts):
            if j:
                lines.append([])
            if part:
                esc = html.escape(part, quote=False)
                lines[-1].append(f'<span class="tok-{cls}">{esc}</span>' if cls else esc)
    return ["".join(l) for l in lines]


def language_key(lang: str) -> str:
    return LANG_ALIASES.get(lang.lower(), lang.lower() or "text")


def language_label(lang: str) -> str:
    key = language_key(lang)
    return LANG_LABELS.get(key, lang.upper() or "TEXT")
