"""靜態全文搜尋索引（AGENTS.md §9 G1：中文字元二元組 bigram + 英文詞；決策 P4-D5）。

斷詞規則必須與 templates/assets/app.js 的 tokenize() 完全一致：
1. Unicode NFKC 正規化、轉小寫。
2. 英文與數字：連續的 [a-z0-9] 為一個詞（"Model Binding" → model、binding；"M04" → m04）。
3. 中日韓文字：連續的 CJK 字元取相鄰兩字（bigram）；只有一個字時取單字。
4. 其他符號一律視為分隔。

索引只包含「這次建置會輸出的文章」：正式站只有 published，預覽站包含全部（Task 6）。
"""
from __future__ import annotations

import json
import re
import unicodedata

WORD_RE = re.compile(r"[a-z0-9]+|[㐀-鿿豈-﫿぀-ヿ]+")
CJK_RE = re.compile(r"[㐀-鿿豈-﫿぀-ヿ]")
CODE_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text or "").lower()


def tokenize(text: str) -> list[str]:
    out: list[str] = []
    for m in WORD_RE.finditer(normalize(text)):
        w = m.group(0)
        if CJK_RE.match(w):
            if len(w) == 1:
                out.append(w)
            else:
                out += [w[i:i + 2] for i in range(len(w) - 1)]
        else:
            out.append(w)
    return out


def plain_text(md, body: str) -> tuple[str, str]:
    """把 Markdown 轉為搜尋用純文字：(正文文字, 程式碼識別字)。程式碼區塊不放進片段，只取識別字供搜尋。"""
    tokens = md.parse(body)
    prose: list[str] = []
    code_words: set[str] = set()
    for tok in tokens:
        if tok.type == "inline":
            prose.append(tok.content)
        elif tok.type in ("fence", "code_block"):
            code_words.update(CODE_IDENT_RE.findall(tok.content))
    text = " ".join(prose)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)         # [文字](連結) → 文字
    text = re.sub(r"[*_`>#|]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text, " ".join(sorted(code_words))


def build_index(docs: list[dict], mode: str) -> dict:
    """docs：每篇 {id, title, category, kind, url, summary, tags, headings, text, code}。"""
    postings: dict[str, list[int]] = {}
    out_docs = []
    for i, d in enumerate(docs):
        fields = " ".join([d["id"], d["title"], d["summary"], " ".join(d["tags"]), " ".join(d["headings"]),
                           d["text"], d["code"], d["category"]])
        for tok in set(tokenize(fields)):
            postings.setdefault(tok, []).append(i)
        out_docs.append({"id": d["id"], "t": d["title"], "c": d["category"], "k": d["kind"], "u": d["url"],
                         "s": d["summary"], "g": d["tags"], "h": d["headings"], "x": d["text"]})
    return {"v": 1, "mode": mode, "docs": out_docs, "post": {k: postings[k] for k in sorted(postings)}}


def to_js(index: dict) -> str:
    data = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
    return "/* 由 scripts/build.py 產生，請勿手動修改 */\nwindow.ARCHITECT_SEARCH=" + data + ";\n"
