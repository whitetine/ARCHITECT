"""Wiki 文章 front matter、ID、連結、引文、狀態規則測試。"""
from __future__ import annotations

import unittest

from helpers import FixtureProject, W, codes, replace_in

import validate as V


def run_articles(root):
    paths = W.Paths(root)
    articles = W.collect_articles(paths)
    return V.validate_articles(articles, W.load_registry(paths), W.load_curriculum(paths), paths)


O01 = "wiki/oop/O01-intro.md"
O02 = "wiki/oop/O02-class.md"


class ArticleRuleTests(unittest.TestCase):
    def test_fixture_articles_valid(self):
        with FixtureProject() as root:
            issues = run_articles(root)
            self.assertEqual(codes(issues), set())
            # 草稿引用 pending 來源只產生 warning
            self.assertIn("ART_SOURCE_STATUS", codes(issues, "warning"))

    def test_citation_inside_code_block_ignored(self):
        with FixtureProject() as root:
            art = next(a for a in W.collect_articles(W.Paths(root)) if a.id == "O01")
            self.assertNotIn("S99", [c for c, _ in art.citations])
            self.assertIn(("S91", "§第一節"), art.citations)

    def test_missing_front_matter_field(self):
        with FixtureProject() as root:
            replace_in(root / O01, "version_scope: C# 7.3 / .NET Framework 4.8\n", "")
            self.assertIn("ART_MISSING_FIELD", codes(run_articles(root)))

    def test_no_front_matter(self):
        with FixtureProject() as root:
            (root / "wiki/oop/O03-x.md").write_text("# 沒有 front matter\n", encoding="utf-8")
            self.assertIn("ART_FRONT_MATTER", codes(run_articles(root)))

    def test_invalid_status(self):
        with FixtureProject() as root:
            replace_in(root / O02, "status: draft", "status: done")
            self.assertIn("ART_STATUS", codes(run_articles(root)))

    def test_duplicate_id(self):
        with FixtureProject() as root:
            replace_in(root / "wiki/oop/K-class-object.md", "id: K-class-object", "id: O01")
            self.assertIn("ART_DUP_ID", codes(run_articles(root)))

    def test_lesson_not_in_curriculum(self):
        with FixtureProject() as root:
            replace_in(root / O02, "id: O02", "id: O09")
            (root / O02).rename(root / "wiki/oop/O09-class.md")
            self.assertIn("ART_UNKNOWN_LESSON", codes(run_articles(root)))

    def test_filename_must_start_with_id(self):
        with FixtureProject() as root:
            (root / O02).rename(root / "wiki/oop/class.md")
            self.assertIn("ART_FILENAME", codes(run_articles(root)))

    def test_broken_link(self):
        with FixtureProject() as root:
            replace_in(root / O01, "(K-class-object.md)", "(K-missing.md)")
            self.assertIn("ART_LINK_BROKEN", codes(run_articles(root)))

    def test_root_relative_link(self):
        with FixtureProject() as root:
            replace_in(root / O01, "(K-class-object.md)", "(/wiki/oop/K-class-object.md)")
            self.assertIn("ART_LINK_ROOT", codes(run_articles(root)))

    def test_unknown_reference_id(self):
        with FixtureProject() as root:
            replace_in(root / O01, "related: [M01]", "related: [M77]")
            self.assertIn("ART_REF", codes(run_articles(root)))

    def test_unknown_citation(self):
        with FixtureProject() as root:
            replace_in(root / O01, "定義 [S92]", "定義 [S90]")
            self.assertIn("ART_CITE_UNKNOWN", codes(run_articles(root)))

    def test_citation_not_listed_in_front_matter(self):
        with FixtureProject() as root:
            replace_in(root / O01, "sources: [S91, S92, SELF]", "sources: [S91, SELF]")
            self.assertIn("ART_CITE_NOT_LISTED", codes(run_articles(root)))

    def test_published_cannot_use_pending_source(self):
        with FixtureProject() as root:
            replace_in(root / O01, "sources: [S91, S92, SELF]", "sources: [S91, S92, S97, SELF]")
            self.assertIn("ART_SOURCE_STATUS", codes(run_articles(root)))

    def test_empty_sources_rejected(self):
        with FixtureProject() as root:
            replace_in(root / O02, "sources: [S97]", "sources: []")
            self.assertIn("ART_NO_SOURCE", codes(run_articles(root)))

    def test_reviewed_requires_sections(self):
        with FixtureProject() as root:
            replace_in(root / O02, "status: draft", "status: reviewed")
            self.assertIn("ART_SECTIONS", codes(run_articles(root)))

    def test_published_cannot_reference_draft(self):
        with FixtureProject() as root:
            replace_in(root / O01, "related: [M01]", "related: [M01, O02]")
            self.assertIn("ART_REF_UNPUBLISHED", codes(run_articles(root)))

    def test_published_concept_orphan(self):
        with FixtureProject() as root:
            replace_in(root / O01, "見[類別與物件概念](K-class-object.md)與", "見")
            self.assertIn("ART_ORPHAN", codes(run_articles(root)))


if __name__ == "__main__":
    unittest.main()
