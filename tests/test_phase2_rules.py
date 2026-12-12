"""Phase 2 新增的 lint 規則測試（決策 I15–I18）。

涵蓋：blocked 來源引用、reviewed 引用 pending、重複值、文章先修循環、草稿孤立概念頁、
ASP.NET Core / EF Core / C# 8+ 程式碼掃描與豁免旗標、code_verified 型別、
未授權原文轉載比對、正式站隔離、重複吸收不重複寫入，以及真實 wiki 的規則檢查。
"""
from __future__ import annotations

import shutil
import unittest

from helpers import REPO, FixtureProject, W, codes, edit_json, replace_in

import build as B
import sources_tool as ST
import validate as V


def run_articles(root):
    paths = W.Paths(root)
    return V.validate_articles(W.collect_articles(paths), W.load_registry(paths), W.load_curriculum(paths), paths)


O01 = "wiki/oop/O01-intro.md"
O02 = "wiki/oop/O02-class.md"
K = "wiki/oop/K-class-object.md"
CODE = "// 程式碼中的 [S99] 不是引文\nvar g = new Guestbook();\n"


class SourceCitationRules(unittest.TestCase):
    def test_draft_citing_blocked_source_is_error(self):
        with FixtureProject() as root:
            replace_in(root / O02, "sources: [S97]", "sources: [S98]")
            replace_in(root / O02, "草稿內容 [S97]", "草稿內容 [S98]")
            self.assertIn("ART_SOURCE_BLOCKED", codes(run_articles(root)))

    def test_reviewed_citing_pending_source_is_error(self):
        with FixtureProject() as root:
            replace_in(root / O02, "status: draft", "status: reviewed")
            self.assertIn("ART_SOURCE_STATUS", codes(run_articles(root)))

    def test_duplicate_values_rejected(self):
        with FixtureProject() as root:
            replace_in(root / O01, "sources: [S91, S92, SELF]", "sources: [S91, S92, S91, SELF]")
            self.assertIn("ART_DUP_VALUE", codes(run_articles(root)))


class StructureRules(unittest.TestCase):
    def test_article_prerequisite_cycle(self):
        with FixtureProject() as root:
            replace_in(root / O01, "prerequisites: []", "prerequisites: [K-class-object]")
            replace_in(root / K, "prerequisites: []", "prerequisites: [O01]")
            self.assertIn("ART_PREREQ_CYCLE", codes(run_articles(root)))

    def test_draft_concept_orphan_is_error(self):
        with FixtureProject() as root:
            (root / "wiki/oop/K-lonely.md").write_text(
                "---\nid: K-lonely\nkind: concept\ntitle: 孤立\nsummary: 沒有人連到我。\ntags: [oop]\n"
                "prerequisites: []\nrelated: []\nsources: [SELF]\nversion_scope: C# 7.3\nstatus: draft\n"
                "updated: 2026-12-06\n---\n\n內容。\n", encoding="utf-8")
            self.assertIn("ART_ORPHAN", codes(run_articles(root)))

    def test_code_verified_must_be_bool(self):
        with FixtureProject() as root:
            replace_in(root / O01, "status: published", "status: published\ncode_verified: maybe")
            self.assertIn("ART_FIELD_TYPE", codes(run_articles(root)))


class CodeScanRules(unittest.TestCase):
    def _with_code(self, info: str, code: str) -> set[str]:
        with FixtureProject() as root:
            replace_in(root / O01, "```csharp sketch\n" + CODE, f"```{info}\n{code}\n")
            return codes(run_articles(root))

    def test_aspnet_core_api_detected(self):
        self.assertIn("ART_CORE_API", self._with_code("csharp", "public IActionResult Index() { return View(); }"))
        self.assertIn("ART_CORE_API", self._with_code("cshtml", '<input asp-for="Name" />'))

    def test_core_flag_exempts_comparison_block(self):
        self.assertNotIn("ART_CORE_API", self._with_code("csharp core", "public IActionResult Index() { return View(); }"))

    def test_ef_core_api_detected(self):
        self.assertIn("ART_EFCORE_API", self._with_code("csharp", "using Microsoft.EntityFrameworkCore;"))
        self.assertIn("ART_EFCORE_API", self._with_code("csharp", "options.UseSqlServer(cs);"))

    def test_csharp8_syntax_detected(self):
        for code in ("string? name = null;", "using var db = new GuestbookContext();",
                     "Guestbook g = new();", "public record Entry(string Name);", "x ??= y;"):
            with self.subTest(code=code):
                self.assertIn("ART_CSHARP_VERSION", self._with_code("csharp", code))

    def test_csharp73_syntax_allowed(self):
        code = ("public ActionResult Edit(int? id) { DateTime? t = null; "
                "using (var db = new GuestbookContext()) { } return HttpNotFound(); }")
        found = self._with_code("csharp", code)
        self.assertFalse(found & {"ART_CORE_API", "ART_EFCORE_API", "ART_CSHARP_VERSION"}, found)

    def test_mvc5_bind_include_allowed_but_core_bind_detected(self):
        self.assertNotIn("ART_CORE_API", self._with_code("csharp", 'Edit([Bind(Include = "Name,Content")] Entry e)'))
        self.assertIn("ART_CORE_API", self._with_code("csharp", 'Edit([Bind("Name,Content")] Entry e)'))


class LicenseAndIsolationRules(unittest.TestCase):
    def test_verbatim_copy_of_unlicensed_source_detected(self):
        with FixtureProject() as root:
            sentence = "這是一段來自未授權來源的長句子，用來測試是否有人把原文整段複製到公開的 Wiki 文章之中，不應該被允許。"
            (root / "raw/text").mkdir(parents=True)
            (root / "raw/text/S91.md").write_text("<!-- S91 https://example.com/S91 -->\n" + sentence + "\n", encoding="utf-8")
            paths = W.Paths(root)
            reg = W.load_registry(paths)
            arts = W.collect_articles(paths)
            self.assertNotIn("LIC_VERBATIM", codes(V.validate_license_copies(paths, reg, arts)))
            replace_in(root / O01, "步驟。", "步驟。" + sentence)
            arts = W.collect_articles(paths)
            self.assertIn("LIC_VERBATIM", codes(V.validate_license_copies(paths, reg, arts)))

    def test_urls_are_not_counted_as_copies(self):
        with FixtureProject() as root:
            url = "https://example.com/a/very/long/path/that/is/longer/than/fifty/characters/for/sure"
            (root / "raw/text").mkdir(parents=True)
            (root / "raw/text/S91.md").write_text(url + "\n", encoding="utf-8")
            replace_in(root / O01, "步驟。", f"步驟。<{url}>")
            paths = W.Paths(root)
            issues = V.validate_license_copies(paths, W.load_registry(paths), W.collect_articles(paths))
            self.assertNotIn("LIC_VERBATIM", codes(issues))

    def test_unpublished_page_in_docs_detected(self):
        with FixtureProject() as root:
            B.build(root, "production")
            B.build(root, "preview")
            shutil.copyfile(root / "build/preview/lessons/O02.html", root / "docs/lessons/O02.html")
            paths = W.Paths(root)
            self.assertIn("SITE_UNPUBLISHED_LEAK", codes(V.validate_site_isolation(paths, W.collect_articles(paths))))

    def test_code_notice_toc_and_relations_rendered(self):
        with FixtureProject() as root:
            B.build(root, "production")
            html = (root / "docs/lessons/O01.html").read_text(encoding="utf-8")
            self.assertIn("並未全部編譯驗證", html)
            self.assertIn('class="toc"', html)
            self.assertIn('class="relations"', html)
            # M01 沒有 C# 程式碼，不顯示提示
            self.assertNotIn("並未全部編譯驗證", (root / "docs/lessons/M01.html").read_text(encoding="utf-8"))
            replace_in(root / O01, "status: published", "status: published\ncode_verified: true")
            B.build(root, "production")
            verified_html = (root / "docs/lessons/O01.html").read_text(encoding="utf-8")
            self.assertNotIn("並未全部編譯驗證", verified_html)
            self.assertIn("notice-code-ok", verified_html)


class AbsorbIdempotency(unittest.TestCase):
    def test_rerun_does_not_change_files(self):
        with FixtureProject() as root:
            edit_json(root / "wiki/_absorb_log.json", lambda d: d.update(entries=d["entries"][1:]))
            edit_json(root / "sources/registry.json", lambda d: d["sources"][0].update(status="verified"))
            ST.record_absorb(root, "S91", ["O01"], "2026-12-07")
            before = ((root / "wiki/_absorb_log.json").read_bytes(), (root / "sources/registry.json").read_bytes())
            for _ in range(3):
                self.assertFalse(ST.record_absorb(root, "S91", ["O01"], "2026-12-09"))
            after = ((root / "wiki/_absorb_log.json").read_bytes(), (root / "sources/registry.json").read_bytes())
            self.assertEqual(before, after)


class RealWikiRules(unittest.TestCase):
    """真實 wiki/ 的內容規則（Phase 2 Task 8）。"""

    @classmethod
    def setUpClass(cls):
        cls.paths = W.Paths(REPO)
        cls.articles = W.collect_articles(cls.paths)
        cls.registry = W.load_registry(cls.paths)
        cls.curriculum = W.load_curriculum(cls.paths)

    def test_every_lesson_has_a_draft_or_better(self):
        ids = {a.id for a in self.articles}
        missing = [l["id"] for l in self.curriculum["lessons"] if l["id"] not in ids]
        self.assertEqual(missing, [])

    # 使用者批次核准發布的文章（D14）。2026-12-12 V1.0 Beta：使用者核准 37 篇全部發布（decisions.md R1-D2）。
    # 之後要發布新文章，必須先取得使用者核准，再把 ID 加入新的批次。
    APPROVED_BATCHES = {
        "2026-12-12 V1.0 Beta": {
            "C01", "D01", "M01", "M02", "M03", "M04", "M05", "M06", "O01", "O02", "O03", "O04", "O05", "P01", "P02", "W01", "W02",
            "K-bind-overposting", "K-class-object", "K-code-first-vs-database-first", "K-composition", "K-constructor",
            "K-coupling-cohesion", "K-csrf-antiforgery", "K-dbcontext-change-tracking", "K-encapsulation", "K-http-request-response",
            "K-interface", "K-model-binding", "K-model-entity-viewmodel", "K-modelstate-validation", "K-mvc-vs-three-tier",
            "K-partialview-ajax", "K-prg-redirecttoaction", "K-razor", "K-routing", "K-separation-of-concerns",
        },
    }

    def test_no_article_is_published_without_batch_approval(self):
        approved = set().union(*self.APPROVED_BATCHES.values())
        self.assertEqual(sorted(a.id for a in self.articles if a.status == "published" and a.id not in approved), [])

    def test_article_rules_have_no_errors(self):
        issues = V.validate_articles(self.articles, self.registry, self.curriculum, self.paths)
        self.assertEqual([str(i) for i in issues if i.level == "error"], [])

    def test_lessons_have_code_and_citations(self):
        for a in self.articles:
            if a.meta.get("kind") != "lesson":
                continue
            with self.subTest(article=a.id):
                self.assertTrue(a.code_blocks, "每個單元至少一個程式碼或流程範例區塊")
                self.assertTrue(a.citations, "每個單元至少一個來源引用")
                cited = {c for c, _ in a.citations}
                by_id = {s["source_id"]: s for s in self.registry["sources"]}
                self.assertFalse([c for c in cited if by_id[c]["status"] not in ("verified", "absorbed")])

    def test_no_verbatim_copies_of_unlicensed_sources(self):
        issues = V.validate_license_copies(self.paths, self.registry, self.articles)
        self.assertEqual([str(i) for i in issues if i.level == "error"], [])


if __name__ == "__main__":
    unittest.main()
