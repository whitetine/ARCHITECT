"""建置流程測試：正式/預覽模式、可重複建置、子路徑相容、產物驗證、發布門檻。"""
from __future__ import annotations

import hashlib
import http.server
import shutil
import threading
import unittest
import urllib.request
from functools import partial
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from helpers import FixtureProject, W, codes, edit_json, replace_in

import build as B
import validate as V


def tree_digest(directory: Path) -> dict[str, str]:
    return {
        p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(directory.rglob("*")) if p.is_file()
    }


class BuildModeTests(unittest.TestCase):
    def test_production_excludes_drafts(self):
        with FixtureProject() as root:
            result = B.build(root, "production")
            self.assertEqual(result["articles_included"], ["K-class-object", "M01", "O01"])
            self.assertFalse((root / "docs/lessons/O02.html").exists())
            index = (root / "docs/index.html").read_text(encoding="utf-8")
            self.assertIn('data-build-mode="production"', index)
            self.assertNotIn("草稿預覽", index)
            # O02 已有草稿但未發布：學習路線的單元清單顯示「尚未發布」且沒有連結（Phase 4 起區分「規劃中」與「尚未發布」；
            # Phase 4.1 起首頁只顯示五個階段，不再展開單元，單元清單在 learn.html）
            self.assertNotIn("lessons/O02.html", index)
            learn = (root / "docs/learn.html").read_text(encoding="utf-8")
            self.assertIn('<span class="unit-link is-off"><span class="unit-id">O02</span><span class="unit-title">類別與物件</span>'
                          '<span class="unit-state">尚未發布</span></span>', learn)
            self.assertNotIn("lessons/O02.html", learn)
            self.assertIn('<span class="unit-id">O01</span>', learn)
            self.assertIn('href="lessons/O01.html"', learn)

    def test_preview_includes_drafts_with_banner(self):
        with FixtureProject() as root:
            result = B.build(root, "preview")
            self.assertIn("O02", result["articles_included"])
            page = (root / "build/preview/lessons/O02.html").read_text(encoding="utf-8")
            self.assertIn("草稿預覽", page)
            self.assertIn('content="noindex, nofollow"', page)
            self.assertFalse((root / "docs").exists(), "預覽模式不得寫入 docs/")

    def test_link_to_unpublished_page_is_disabled_in_production(self):
        with FixtureProject() as root:
            B.build(root, "production")
            page = (root / "docs/lessons/O01.html").read_text(encoding="utf-8")
            self.assertIn('<span class="link-unpublished"', page)
            self.assertNotIn("O02.html", page)

    def test_citations_link_to_sources_page(self):
        with FixtureProject() as root:
            B.build(root, "production")
            page = (root / "docs/lessons/O01.html").read_text(encoding="utf-8")
            self.assertIn('href="../sources.html#S91"', page)
            self.assertIn("[S99]", page)  # 程式碼區塊內保持原文
            self.assertNotIn("sources.html#S99", page)

    def test_raw_html_in_markdown_is_escaped(self):
        with FixtureProject() as root:
            replace_in(root / "wiki/oop/O01-intro.md", "原因。", "<script>alert(1)</script>")
            B.build(root, "production")
            page = (root / "docs/lessons/O01.html").read_text(encoding="utf-8")
            self.assertNotIn("<script>alert(1)</script>", page)

    def test_wiki_asset_copied(self):
        with FixtureProject() as root:
            B.build(root, "production")
            self.assertTrue((root / "docs/assets/wiki/oop/img/diagram.svg").exists())

    def test_build_is_deterministic(self):
        with FixtureProject() as root:
            B.build(root, "production")
            first = tree_digest(root / "docs")
            index_first = (root / "wiki/index.md").read_bytes()
            B.build(root, "production")
            self.assertEqual(first, tree_digest(root / "docs"))
            self.assertEqual(index_first, (root / "wiki/index.md").read_bytes())

    def test_output_outside_allowed_dirs_refused(self):
        with FixtureProject() as root:
            with self.assertRaises(B.BuildError):
                B.build(root, "production", out=root / "wiki")


class BuildOutputValidationTests(unittest.TestCase):
    def test_full_validation_passes_after_build(self):
        with FixtureProject() as root:
            B.build(root, "production")
            B.build(root, "preview")
            issues, stats = V.run_all(root, [root / "build/preview"])
            self.assertEqual(codes(issues), set(), [str(i) for i in issues if i.level == "error"])
            self.assertEqual(stats["teaching_absorbed"], 5)

    def test_generated_files_detected_as_stale(self):
        with FixtureProject() as root:
            B.build(root, "production")
            replace_in(root / "wiki/oop/O02-class.md", "related: []", "related: [M01]")  # 改變反向連結
            issues, _ = V.run_all(root)
            self.assertIn("GEN_STALE", codes(issues))

    def test_site_root_relative_url_detected(self):
        with FixtureProject() as root:
            B.build(root, "production")
            page = root / "docs/index.html"
            page.write_text(page.read_text(encoding="utf-8").replace('href="sources.html"', 'href="/sources.html"', 1), encoding="utf-8")
            self.assertIn("SITE_ROOT_URL", codes(V.validate_site(root / "docs", "production")))

    def test_site_broken_link_detected(self):
        with FixtureProject() as root:
            B.build(root, "production")
            (root / "docs/sources.html").unlink()
            self.assertIn("SITE_BROKEN", codes(V.validate_site(root / "docs", "production")))

    def test_preview_output_in_docs_detected(self):
        with FixtureProject() as root:
            B.build(root, "preview")
            shutil.copytree(root / "build/preview", root / "docs")
            self.assertIn("SITE_MODE", codes(V.validate_site(root / "docs", "production")))

    def test_publication_gate_blocks_with_too_few_sources(self):
        with FixtureProject() as root:
            def demote(d):
                for s in d["sources"][:2]:
                    s["status"] = "verified"
            edit_json(root / "sources/registry.json", demote)
            edit_json(root / "wiki/_absorb_log.json", lambda d: d.update(entries=d["entries"][2:]))
            B.build(root, "production")
            issues, _ = V.run_all(root)
            self.assertIn("PUB_GATE_COUNT", codes(issues))


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src") and v:
                self.refs.append(v)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class SubpathServingTests(unittest.TestCase):
    """把 docs/ 放在 /ARCHITECT/ 子路徑下以 HTTP 提供，模擬 GitHub Pages 專案網站。"""

    def test_all_internal_links_resolve_under_subpath(self):
        with FixtureProject() as root:
            B.build(root, "production")
            serve_root = root.parent / "serve"
            shutil.copytree(root / "docs", serve_root / "ARCHITECT")
            handler = partial(_QuietHandler, directory=str(serve_root))
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{server.server_address[1]}/ARCHITECT/"
                seen, queue, checked = set(), [base + "index.html"], 0
                while queue:
                    url = queue.pop()
                    if url in seen:
                        continue
                    seen.add(url)
                    with urllib.request.urlopen(url) as resp:
                        self.assertEqual(resp.status, 200, url)
                        body = resp.read()
                        ctype = resp.headers.get("Content-Type", "")
                    checked += 1
                    if "html" not in ctype:
                        continue
                    p = _Links()
                    p.feed(body.decode("utf-8"))
                    for ref in p.refs:
                        absolute = urljoin(url, ref)
                        parts = urlsplit(absolute)
                        if parts.netloc != urlsplit(base).netloc:
                            continue
                        self.assertTrue(parts.path.startswith("/ARCHITECT/"), f"{ref} 跳出子路徑")
                        queue.append(absolute.split("#", 1)[0])
                self.assertGreaterEqual(checked, 6)  # index、sources、3 篇文章、css、svg
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
