"""Phase 4：網站產生器、語法上色、搜尋索引與正式站隔離的測試（瀏覽器行為另由 scripts/site_browser_test.py 以 Playwright 測試）。"""
from __future__ import annotations

import json
import re
import unittest

from helpers import FixtureProject, codes, replace_in, REPO  # noqa: F401

import build as B  # noqa: E402
import highlight as H  # noqa: E402
import searchindex as SI  # noqa: E402
import validate as V  # noqa: E402
import wikilib as W  # noqa: E402

O01 = "wiki/oop/O01-intro.md"


def load_index(path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"window\.ARCHITECT_SEARCH=(\{.*\});\s*$", text, re.S)
    return json.loads(m.group(1))


class HighlightTests(unittest.TestCase):
    def strip(self, lines):
        import html
        return "\n".join(html.unescape(re.sub(r"<[^>]+>", "", l)) for l in lines)

    def test_round_trip_preserves_text(self):
        samples = {
            "csharp": 'public class A { // 註解\n  string s = "x<y>"; /* 多行\n註解 */ int n = 42; }',
            "cshtml": '@model Foo\n<p class="a">@Model.Name</p>\n@Html.AntiForgeryToken()',
            "sql": "SELECT TOP (2) * FROM [dbo].[Guestbooks] WHERE Id = @p0 -- x",
            "http": "POST /Guestbooks/Edit/2 HTTP/1.1\nHost: localhost\n\nName=a&Content=b",
            "javascript": "const x = `a`; // c\nfetch(url, { redirect: 'manual' });",
            "text": "Browser -> Controller -> View",
        }
        for lang, code in samples.items():
            with self.subTest(lang=lang):
                self.assertEqual(self.strip(H.highlight_lines(lang, code)), code)

    def test_markup_is_escaped(self):
        out = "".join(H.highlight_lines("csharp", 'var s = "<script>alert(1)</script>";'))
        self.assertNotIn("<script>", out)
        self.assertIn("&lt;script&gt;", out)

    def test_multiline_comment_reopens_span_per_line(self):
        lines = H.highlight_lines("csharp", "/* a\nb */ int x;")
        self.assertEqual(len(lines), 2)
        for l in lines:
            self.assertEqual(l.count("<span"), l.count("</span>"))


class SearchTokenizerTests(unittest.TestCase):
    def test_bigrams_and_words(self):
        self.assertEqual(SI.tokenize("物件導向"), ["物件", "件導", "導向"])
        self.assertEqual(SI.tokenize("Model Binding"), ["model", "binding"])
        self.assertEqual(SI.tokenize("M04"), ["m04"])
        self.assertEqual(SI.tokenize("類"), ["類"])

    def test_normalization_case_and_fullwidth(self):
        self.assertEqual(SI.tokenize("ＤｂＣｏｎｔｅｘｔ"), ["dbcontext"])
        self.assertEqual(SI.tokenize("RedirectToAction()"), ["redirecttoaction"])

    def test_symbols_only_yield_nothing(self):
        self.assertEqual(SI.tokenize("!@#$%^&*()<>"), [])
        self.assertEqual(SI.tokenize(""), [])

    def test_js_tokenizer_matches_python(self):
        """app.js 的斷詞規則必須與 searchindex.py 相同（字元範圍一致）。"""
        js = (REPO / "templates/assets/app.js").read_text(encoding="utf-8")
        self.assertIn(r"var WORD = /[a-z0-9]+|[㐀-鿿豈-﫿぀-ヿ]+/g;", js)
        self.assertIn('normalize("NFKC").toLowerCase()', js)
        self.assertEqual(SI.WORD_RE.pattern, "[a-z0-9]+|[㐀-鿿豈-﫿぀-ヿ]+")


class SitePagesTests(unittest.TestCase):
    def test_all_top_pages_generated_in_both_modes(self):
        with FixtureProject() as root:
            for mode, out in (("production", "docs"), ("preview", "build/preview")):
                B.build(root, mode)
                for name in ("index.html", "learn.html", "explore.html", "lab.html", "search.html", "sources.html",
                             "assets/search-index.js", "assets/graph.json", "assets/labs.json", "assets/app.js",
                             "assets/style.css", "assets/favicon.svg"):
                    self.assertTrue((root / out / name).exists(), f"{mode}: 缺少 {name}")

    def test_production_search_index_only_published(self):
        with FixtureProject() as root:
            B.build(root, "production")
            idx = load_index(root / "docs/assets/search-index.js")
            self.assertEqual(idx["mode"], "production")
            self.assertEqual(sorted(d["id"] for d in idx["docs"]), ["K-class-object", "M01", "O01"])
            B.build(root, "preview")
            idx = load_index(root / "build/preview/assets/search-index.js")
            self.assertIn("O02", [d["id"] for d in idx["docs"]])

    def test_search_index_postings_cover_ids_and_titles(self):
        with FixtureProject() as root:
            B.build(root, "production")
            idx = load_index(root / "docs/assets/search-index.js")
            ids = [d["id"] for d in idx["docs"]]
            self.assertIn(ids.index("O01"), idx["post"]["o01"])
            self.assertIn(ids.index("O01"), idx["post"]["物件"])
            # 程式碼識別字可搜尋，但不出現在摘要文字
            self.assertIn(ids.index("O01"), idx["post"]["guestbook"])

    def test_graph_has_no_unpublished_concepts_or_links(self):
        with FixtureProject() as root:
            B.build(root, "production")
            g = json.loads((root / "docs/assets/graph.json").read_text(encoding="utf-8"))
            # Phase 5.7（schema v2，較嚴格）：未發布的 O02 不產生節點，也不出現在任何關聯中
            self.assertEqual(g["schema_version"], 2)
            self.assertNotIn("O02", {n["id"] for n in g["nodes"]})
            self.assertFalse([e for e in g["edges"] if "O02" in (e["from"], e["to"])])

    def test_article_three_column_structure(self):
        with FixtureProject() as root:
            B.build(root, "production")
            page = (root / "docs/lessons/O01.html").read_text(encoding="utf-8")
            for needle in ('class="layout-article', 'class="sidenav"', 'class="breadcrumb"', 'class="article-head"',
                           'class="toc-rail"', 'class="toc-inline"', 'class="doc-content"', 'class="pager"',
                           'aria-current="page"', 'class="sec-objectives"', 'class="sec-pitfalls"', 'class="sec-practice"',
                           'class="search-dialog"', 'data-action="theme"', 'data-action="drawer"'):
                self.assertIn(needle, page)
            # 未發布的 O02 在側欄只是文字
            self.assertIn('<span class="nav-off"><span class="nav-id">O02</span>', page)

    def test_code_figure_has_label_status_copy_and_lines(self):
        with FixtureProject() as root:
            replace_in(root / O01, "var g = new Guestbook();",
                       "var g = new Guestbook();\nvar a = 1;\nvar b = 2;\nvar c = 3;\nvar d = 4;")
            B.build(root, "production")
            page = (root / "docs/lessons/O01.html").read_text(encoding="utf-8")
            self.assertIn('<figure class="code has-lines" data-lang="csharp" data-code-status="sketch">', page)
            self.assertIn('<span class="code-lang">C#</span>', page)
            self.assertIn('class="copy-btn"', page)
            self.assertIn('<pre tabindex="0">', page)
            self.assertEqual(page.count('<span class="line">', page.index("<figure class=\"code")), 6)

    def test_answer_blockquote_becomes_details(self):
        with FixtureProject() as root:
            replace_in(root / O01, "練習。", "練習。\n\n> **解析**：答案在這裡。")
            B.build(root, "production")
            page = (root / "docs/lessons/O01.html").read_text(encoding="utf-8")
            self.assertRegex(page, r'<details class="answer"><summary>查看解析</summary>\s*<blockquote>')

    def test_build_is_deterministic(self):
        with FixtureProject() as root:
            B.build(root, "preview")
            first = {p.relative_to(root).as_posix(): p.read_bytes() for p in (root / "build/preview").rglob("*") if p.is_file()}
            B.build(root, "preview")
            second = {p.relative_to(root).as_posix(): p.read_bytes() for p in (root / "build/preview").rglob("*") if p.is_file()}
            self.assertEqual(first, second)

    def test_no_absolute_paths_or_user_names_in_output(self):
        with FixtureProject() as root:
            B.build(root, "preview")
            for p in (root / "build/preview").rglob("*"):
                if p.is_file() and p.suffix in (".html", ".js", ".json"):
                    text = p.read_text(encoding="utf-8")
                    self.assertNotIn(str(root), text, p.name)
                    self.assertNotRegex(text, r"[A-Za-z]:\\\\Users\\\\|/home/[a-z]", p.name)


class SiteIsolationValidationTests(unittest.TestCase):
    def test_search_index_leak_is_detected(self):
        with FixtureProject() as root:
            B.build(root, "production")
            idx_path = root / "docs/assets/search-index.js"
            idx = load_index(idx_path)
            idx["docs"].append({"id": "O02", "t": "x", "c": "x", "k": "lesson", "u": "lessons/O02.html", "s": "", "g": [], "h": [], "x": ""})
            idx_path.write_text(SI.to_js(idx), encoding="utf-8")
            paths = W.Paths(root)
            arts = W.collect_articles(paths, W.make_markdown())
            self.assertIn("SITE_UNPUBLISHED_LEAK", codes(V.validate_site_isolation(paths, arts)))

    def test_preview_index_in_docs_is_detected(self):
        with FixtureProject() as root:
            B.build(root, "production")
            idx_path = root / "docs/assets/search-index.js"
            idx = load_index(idx_path)
            idx["mode"] = "preview"
            idx_path.write_text(SI.to_js(idx), encoding="utf-8")
            paths = W.Paths(root)
            arts = W.collect_articles(paths, W.make_markdown())
            self.assertIn("SITE_INDEX_MODE", codes(V.validate_site_isolation(paths, arts)))


if __name__ == "__main__":
    unittest.main()
