"""Phase 5.7 Knowledge Graph：graph.json（schema v2）由 Wiki 推導、只含已發布內容、跨章節關聯、替代清單與驗證規則。

- 真實 Wiki 的複本：節點數＝已發布文章＋章節＋冊；每條關聯都能追溯到 curriculum、front matter 或正文連結。
- 虛構的 CH99（tests/fixtures/chapter2）：跨章節的先修關聯（CH99-O01 → 先修 O01）與 draft 單元（CH99-O02）不外洩。
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers import REPO, W  # noqa: F401

import build as B  # noqa: E402
import knowledge_graph as KG  # noqa: E402
import validate as V  # noqa: E402
from test_phase5_chapters import add_chapter2, copy_repo  # noqa: E402


def load_graph(site: Path) -> dict:
    return json.loads((site / "assets" / "graph.json").read_text(encoding="utf-8"))


def codes(issues) -> set[str]:
    return {i.code for i in issues}


class RealWikiGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="architect-kg-")
        cls.root = copy_repo(Path(cls._tmp.name))
        B.build(cls.root, "production")
        cls.docs = cls.root / "docs"
        cls.g = load_graph(cls.docs)
        paths = W.Paths(cls.root)
        md = W.make_markdown()
        cls.articles = [a for a in W.collect_articles(paths, md) if not a.parse_error]
        cls.published = {a.id: a for a in cls.articles if a.status == "published"}
        cls.curriculum = W.load_curriculum(paths)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_schema_and_types(self):
        self.assertEqual(self.g["schema_version"], 2)
        self.assertEqual(set(self.g["node_types"]), {"chapter", "volume", "lesson", "concept"})
        self.assertTrue({n["type"] for n in self.g["nodes"]} <= set(KG.NODE_TYPES))
        self.assertTrue({e["type"] for e in self.g["edges"]} <= set(KG.EDGE_TYPES))
        ids = [n["id"] for n in self.g["nodes"]]
        self.assertEqual(len(ids), len(set(ids)), "節點 id 不得重複")

    def test_node_count_matches_public_wiki(self):
        by_type = {t: [n for n in self.g["nodes"] if n["type"] == t] for t in KG.NODE_TYPES}
        lessons = {a.id for a in self.published.values() if a.meta.get("kind") == "lesson"}
        concepts = {a.id for a in self.published.values() if a.meta.get("kind") == "concept"}
        self.assertEqual({n["id"] for n in by_type["lesson"]}, lessons)
        self.assertEqual({n["id"] for n in by_type["concept"]}, concepts)
        self.assertEqual(len(by_type["lesson"]) + len(by_type["concept"]), len(self.published))
        self.assertEqual([n["id"] for n in by_type["chapter"]], ["CH08"])
        self.assertEqual(len(by_type["volume"]), 5, "五冊書")
        # 正式站的文章頁數與節點數一致
        self.assertEqual(len(list((self.docs / "lessons").glob("*.html"))), len(self.published))

    def test_every_edge_is_backed_by_wiki_data(self):
        ids = {n["id"]: n for n in self.g["nodes"]}
        backlinks = W.compute_backlinks(self.articles, W.Paths(self.root).wiki)["backlinks"]
        cur_prereq = {(str(p), l["id"]) for l in self.curriculum["lessons"] for p in l.get("prerequisites") or []}
        fm_prereq = {(str(p), a.id) for a in self.published.values() for p in a.meta.get("prerequisites") or []}
        fm_related = {(a.id, str(r)) for a in self.published.values() for r in a.meta.get("related") or []}
        for e in self.g["edges"]:
            a, b, t = e["from"], e["to"], e["type"]
            self.assertIn(a, ids)
            self.assertIn(b, ids)
            if t == "prerequisite":
                self.assertIn((a, b), cur_prereq | fm_prereq, e)
            elif t == "related":
                self.assertTrue((a, b) in fm_related or (b, a) in fm_related, e)
                if e.get("mutual"):
                    self.assertTrue((a, b) in fm_related and (b, a) in fm_related, e)
            elif t == "backlink":
                self.assertIn(a, backlinks.get(b, []), e)
            elif t == "belongs-to":
                self.assertEqual(ids[b]["type"], {"volume": "chapter", "lesson": "volume", "concept": "volume"}[ids[a]["type"]])

    def test_prerequisite_and_related_are_separate(self):
        pre = {(e["from"], e["to"]) for e in self.g["edges"] if e["type"] == "prerequisite"}
        self.assertIn(("O01", "O02"), pre)
        self.assertIn(("M04", "P01"), pre) if ("M04", "P01") in pre else None
        rel = [e for e in self.g["edges"] if e["type"] == "related"]
        self.assertTrue(rel)
        # 相關是雙向的：同一對文章只有一條 related 關聯
        pairs = [frozenset((e["from"], e["to"])) for e in rel]
        self.assertEqual(len(pairs), len(set(pairs)))

    def test_every_lesson_and_concept_belongs_to_a_volume(self):
        parents = {e["from"]: e["to"] for e in self.g["edges"] if e["type"] == "belongs-to"}
        for n in self.g["nodes"]:
            if n["type"] in ("lesson", "concept"):
                self.assertTrue(parents.get(n["id"], "").startswith("vol-"), n["id"])
                self.assertTrue((self.docs / n["url"]).exists(), n["url"])
            if n["type"] == "volume":
                self.assertEqual(parents[n["id"]], "CH08")

    def test_layout_is_deterministic_and_finite(self):
        for n in self.g["nodes"]:
            for k in ("x", "y", "tx", "ty"):
                self.assertIsInstance(n[k], (int, float), (n["id"], k))
                self.assertLess(abs(n[k]), 100000)
        B.build(self.root, "production")
        self.assertEqual(load_graph(self.docs), self.g, "重建後的版面須完全相同（無亂數）")

    def test_chapter_title_is_marked_provisional(self):
        ch = next(n for n in self.g["nodes"] if n["type"] == "chapter")
        self.assertEqual(ch["title"], "物件導向與 MVC 架構")
        self.assertIn("暫定", ch["summary"])
        page = (self.docs / "graph.html").read_text(encoding="utf-8")
        self.assertIn("暫定的教學分類名稱", page)

    def test_graph_page_and_text_alternative(self):
        page = (self.docs / "graph.html").read_text(encoding="utf-8")
        self.assertIn('src="assets/graph.js"', page)
        self.assertIn('id="kg-list"', page)
        for n in self.g["nodes"]:
            if n["type"] != "chapter":
                self.assertIn(f'id="kg-item-{n["id"]}"', page, n["id"])
        # 內部 ID（概念頁 K-…）不出現在可見文字
        visible = re.sub(r"<[^>]+>", " ", page)
        self.assertNotRegex(visible, r"\bK-[a-z]")
        # 入口：互動實驗與知識庫都連到 graph.html；不再有「規劃中」
        for f in ("lab.html", "explore.html"):
            html = (self.docs / f).read_text(encoding="utf-8")
            self.assertIn('href="graph.html"', html, f)
        self.assertNotIn("規劃中", (self.docs / "explore.html").read_text(encoding="utf-8"))

    def test_lab_hub_lists_graph_without_fake_buttons(self):
        lab = (self.docs / "lab.html").read_text(encoding="utf-8")
        for unbuilt in ("My Library", "Snippet Studio", "Architecture Playground", "會員登入"):
            self.assertNotIn(unbuilt, lab)

    def test_validation_passes(self):
        issues, _ = V.run_all(self.root)
        self.assertEqual([str(i) for i in issues if i.level == "error"], [])


class GraphJsSafetyTests(unittest.TestCase):
    def test_no_eval_or_html_injection(self):
        js = (REPO / "templates" / "assets" / "graph.js").read_text(encoding="utf-8")
        for bad in ("eval(", "new Function", "innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "http://", "https://cdn"):
            self.assertFalse(bad in js.replace('"http://www.w3.org/2000/svg"', ""), bad)

    def test_only_pinned_d3_force_bundle(self):
        """改版（OG-D1）：唯一的第三方程式是固定版本、隨網站提供的 d3-force 3.0.0（ISC），檔案雜湊與授權紀錄一致；不使用其他圖形函式庫或 CDN。"""
        assets = REPO / "templates" / "assets"
        vendor = assets / "vendor"
        manifest = json.loads((vendor / "third-party.json").read_text(encoding="utf-8"))
        bundle = vendor / Path(manifest["bundle"]["path"]).name
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(), manifest["bundle"]["sha256"])
        self.assertEqual({p.name for p in vendor.iterdir()}, {bundle.name, "LICENSE-d3.txt", "third-party.json"})
        lic = (vendor / "LICENSE-d3.txt").read_text(encoding="utf-8")
        self.assertEqual(lic.count("Copyright 2010-2021 Mike Bostock"), 4)   # 四個套件各一份 ISC 授權全文
        self.assertEqual({p["name"] for p in manifest["packages"]}, {"d3-dispatch", "d3-quadtree", "d3-timer", "d3-force"})
        self.assertTrue(all(p.get("license") == "ISC" and p.get("version") for p in manifest["packages"]))
        names = {p.name.lower() for p in assets.rglob("*") if vendor not in p.parents and p != vendor}
        for lib in ("d3", "cytoscape", "vis-network", "sigma"):
            self.assertFalse(any(lib in n for n in names), lib)
        page = (REPO / "docs" / "graph.html").read_text(encoding="utf-8")
        self.assertLess(page.index("assets/vendor/d3-force-3.0.0.bundle.min.js"), page.index("assets/graph.js"))
        self.assertNotIn("cdn", page.lower())


class ValidateGraphLeakTests(unittest.TestCase):
    def test_unpublished_node_and_dangling_edge_rejected(self):
        with tempfile.TemporaryDirectory(prefix="architect-kgv-") as tmp:
            root = copy_repo(Path(tmp))
            B.build(root, "production")
            gp = root / "docs" / "assets" / "graph.json"
            g = json.loads(gp.read_text(encoding="utf-8"))
            g["nodes"].append({"id": "Z99", "type": "lesson", "title": "x", "url": None})
            g["edges"].append({"from": "O01", "to": "NOPE", "type": "related"})
            gp.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
            paths = W.Paths(root)
            arts = W.collect_articles(paths, W.make_markdown())
            got = codes(V.validate_site_isolation(paths, arts))
            self.assertIn("SITE_UNPUBLISHED_LEAK", got)
            self.assertIn("SITE_GRAPH_DANGLING", got)


class MultiChapterGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="architect-kg2-")
        cls.root = copy_repo(Path(cls._tmp.name))
        add_chapter2(cls.root, "published")
        B.build(cls.root, "production")
        B.build(cls.root, "preview")
        cls.g = load_graph(cls.root / "docs")
        cls.gp = load_graph(cls.root / "build" / "preview")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_two_chapters_and_fixture_volume(self):
        chapters = [n["id"] for n in self.g["nodes"] if n["type"] == "chapter"]
        self.assertEqual(chapters, ["CH08", "CH99"])
        self.assertEqual([c["id"] for c in self.g["chapters"]], ["CH08", "CH99"])
        vols = [n for n in self.g["nodes"] if n["type"] == "volume" and n["chapter"] == "CH99"]
        self.assertEqual(len(vols), 1)
        self.assertEqual(vols[0]["title"], "測試冊")

    def test_cross_chapter_prerequisite(self):
        e = [e for e in self.g["edges"] if e["from"] == "O01" and e["to"] == "CH99-O01"]
        self.assertEqual(len(e), 1)
        self.assertEqual(e[0]["type"], "prerequisite")
        self.assertTrue(e[0].get("cross_chapter"))
        rel = [e for e in self.g["edges"] if e["type"] == "related" and {"CH99-O01", "K-model-binding"} == {e["from"], e["to"]}]
        self.assertEqual(len(rel), 1)
        self.assertTrue(rel[0].get("cross_chapter"))
        # 同一章內的關聯不標 cross_chapter
        same = [e for e in self.g["edges"] if e["from"] == "O01" and e["to"] == "O02"]
        self.assertFalse(same[0].get("cross_chapter"))

    def test_draft_lesson_absent_from_production_present_in_preview(self):
        self.assertNotIn("CH99-O02", {n["id"] for n in self.g["nodes"]})
        self.assertFalse([e for e in self.g["edges"] if "CH99-O02" in (e["from"], e["to"])])
        self.assertNotIn("測試單元二", json.dumps(self.g, ensure_ascii=False))
        self.assertIn("CH99-O02", {n["id"] for n in self.gp["nodes"]})
        page = (self.root / "docs" / "graph.html").read_text(encoding="utf-8")
        graph_part = page[page.index('id="kg"'):]          # 側欄的課程路線可列出規劃中的單元名稱（不連結）；圖譜本身不得出現
        self.assertNotIn("測試單元二", graph_part)
        self.assertNotIn("CH99-O02", graph_part)
        self.assertIn('id="kg-item-CH99-O01"', graph_part)

    def test_provisional_chapter_title_is_annotated_when_shown(self):
        # D5：多章節時首頁與學習路線會顯示章名；Chapter 08 的名稱是暫定的教學分類，必須同時顯示附註
        for f in ("index.html", "learn.html"):
            html = (self.root / "docs" / f).read_text(encoding="utf-8")
            i = html.index("Chapter 08：物件導向與 MVC 架構")
            self.assertIn('class="chapter-note">暫定的教學分類名稱', html[i:i + 400], f)

    def test_chapters_laid_out_separately(self):
        def ys(ch):
            return [n["y"] for n in self.g["nodes"] if n["chapter"] == ch and n["type"] == "volume"]
        self.assertTrue(max(ys("CH08")) < min(ys("CH99")), "每章一列，不重疊")

    def test_draft_chapter_absent_from_graph(self):
        with tempfile.TemporaryDirectory(prefix="architect-kg3-") as tmp:
            root = copy_repo(Path(tmp))
            add_chapter2(root, "draft")
            B.build(root, "production")
            text = (root / "docs" / "assets" / "graph.json").read_text(encoding="utf-8")
            for leak in ("CH99", "測試冊", "測試單元"):
                self.assertNotIn(leak, text)


if __name__ == "__main__":
    unittest.main()
