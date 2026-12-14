"""Phase 5.0 多章節架構：Chapter → Volume → Lesson → Concept（P50-D1～D6）。

- 真實專案：只有 CH08，冊、ID、網址與 V1.0 相同。
- 暫存專案：把 tests/fixtures/chapter2（虛構的 CH99）加入真實 wiki 的複本，證明第二章節可以建置；
  虛構教材只存在於暫存目錄，不會進入真實的 wiki/ 或 docs/。
"""
from __future__ import annotations

import re
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from helpers import REPO, W, codes  # noqa: F401  (helpers 會把 scripts/ 加入 sys.path)

import build as B  # noqa: E402
import validate as V  # noqa: E402

CHAPTER2 = Path(__file__).resolve().parent / "fixtures" / "chapter2"
IGNORE = shutil.ignore_patterns("bin", "obj", "packages", ".vs", "__pycache__", "TestResults")


def copy_repo(dest: Path) -> Path:
    """建置需要的部分：wiki、sources、templates、examples（程式碼同步）、reports/evidence 的 JSON。"""
    root = dest / "repo"
    root.mkdir()
    for d in ("wiki", "sources", "templates", "examples"):
        shutil.copytree(REPO / d, root / d, ignore=IGNORE)
    (root / "reports" / "evidence").mkdir(parents=True)
    for pattern in ("*-latest.json", "*-latest.log", "mvc5-flow-*.log"):
        for f in (REPO / "reports" / "evidence").glob(pattern):
            shutil.copyfile(f, root / "reports" / "evidence" / f.name)
    shutil.copyfile(REPO / ".gitignore", root / ".gitignore")
    return root


def add_chapter2(root: Path, status: str = "published") -> None:
    shutil.copytree(CHAPTER2 / "wiki", root / "wiki", dirs_exist_ok=True)
    reg_path = root / "wiki" / "chapters.yaml"
    reg = yaml.safe_load(reg_path.read_text(encoding="utf-8"))
    entry = yaml.safe_load((CHAPTER2 / "chapter-entry.yaml").read_text(encoding="utf-8"))
    entry["status"] = status
    reg["chapters"].append(entry)
    reg_path.write_text(yaml.safe_dump(reg, allow_unicode=True, sort_keys=False), encoding="utf-8")


def site_text(site: Path) -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in site.rglob("*") if p.suffix in (".html", ".js", ".json"))


class RealRepoChapterTests(unittest.TestCase):
    def test_registry_has_only_chapter_08_with_all_lessons(self):
        cur = W.load_curriculum(W.Paths(REPO))
        self.assertEqual([c["id"] for c in cur["chapters"]], ["CH08"])
        self.assertEqual(cur["default_chapter"], "CH08")
        self.assertEqual(len(cur["lessons"]), 17)
        self.assertTrue(all(l["chapter"] == "CH08" for l in cur["lessons"]))
        # 使用者決策 D5：暫定顯示名稱，必須附上「不是正式章名」的說明
        self.assertEqual(cur["chapters"][0]["title"], "物件導向與 MVC 架構")
        self.assertIn("不是課堂教材的正式章名", cur["chapters"][0]["title_note"])

    def test_volumes_match_v1_bookshelf(self):
        cur = W.load_curriculum(W.Paths(REPO))
        stages = B.journey_stages(cur)
        self.assertEqual([s["zh"] for s in stages],
                         ["物件導向基礎", "Web 基礎", "ASP.NET MVC 5", "資料存取（EF6）", "架構比較與實作"])
        self.assertEqual([len(s["units"]) for s in stages], [5, 2, 6, 1, 3])
        self.assertEqual([s["anchor"] for s in stages], ["01", "02", "03", "04", "05"])

    def test_published_site_keeps_v1_ids_and_urls(self):
        docs = REPO / "docs"
        index = (docs / "index.html").read_text(encoding="utf-8")
        learn = (docs / "learn.html").read_text(encoding="utf-8")
        for n in range(1, 6):
            self.assertIn(f'id="book-0{n}"', index)
            self.assertIn(f'href="learn.html#stage-0{n}"', index)
            self.assertIn(f'id="stage-0{n}"', learn)
        self.assertNotIn("shelf-chapter", index, "單一章節時首頁不顯示章節標題")
        lessons = {p.stem for p in (docs / "lessons").glob("*.html")}
        self.assertIn("O01", lessons)
        self.assertIn("K-model-binding", lessons)
        self.assertFalse(any(x.startswith("CH") for x in lessons))

    def test_fixture_chapter_never_in_real_repo(self):
        self.assertFalse((REPO / "wiki" / "chapters" / "CH99").exists())
        self.assertNotIn("CH99", (REPO / "wiki" / "chapters.yaml").read_text(encoding="utf-8"))
        self.assertNotIn("測試用虛構", site_text(REPO / "docs"))


class SecondChapterBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="architect-ch2-")
        cls.root = copy_repo(Path(cls._tmp.name))
        add_chapter2(cls.root, "published")
        B.build(cls.root, "production")
        B.build(cls.root, "preview")
        cls.docs = cls.root / "docs"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_validation_passes_with_second_chapter(self):
        issues, _ = V.run_all(self.root, extra_sites=[self.root / "build" / "preview"])
        self.assertEqual([str(i) for i in issues if i.level == "error"], [])

    def test_second_chapter_lesson_is_built_with_prefixed_id(self):
        self.assertTrue((self.docs / "lessons" / "CH99-O01.html").exists())
        self.assertFalse((self.docs / "lessons" / "CH99-O02.html").exists(), "draft 文章不得進入正式站")
        self.assertNotIn("測試單元二</a>", site_text(self.docs))

    def test_existing_chapter_ids_and_anchors_unchanged(self):
        index = (self.docs / "index.html").read_text(encoding="utf-8")
        learn = (self.docs / "learn.html").read_text(encoding="utf-8")
        for n in range(1, 6):
            self.assertIn(f'id="book-0{n}"', index)
            self.assertIn(f'id="stage-0{n}"', learn)
        self.assertIn('id="book-ch99-01"', index)
        self.assertIn('href="learn.html#stage-ch99-01"', index)
        self.assertIn('id="stage-ch99-01"', learn)
        self.assertEqual(len(re.findall(r'class="bookshelf"', index)), 2)
        self.assertIn("Chapter 08", index)
        self.assertIn("Chapter 99：測試用虛構章節", index)
        ids = re.findall(r'\sid="([^"]+)"', index)
        self.assertEqual(len(ids), len(set(ids)), "首頁的 id 不得重複")

    def test_cross_chapter_links_resolve(self):
        html = (self.docs / "lessons" / "CH99-O01.html").read_text(encoding="utf-8")
        self.assertIn('href="K-model-binding.html"', html)
        self.assertIn('href="O01.html"', html)

    def test_book_toc_links_only_published(self):
        index = (self.docs / "index.html").read_text(encoding="utf-8")
        spread = index[index.index('id="book-ch99-01"'):]
        spread = spread[:spread.index("</li></ol>")]
        self.assertIn('href="lessons/CH99-O01.html"', spread)
        self.assertNotIn('href="lessons/CH99-O02.html"', spread)
        self.assertIn("尚未發布", spread)


class DraftChapterTests(unittest.TestCase):
    def test_draft_chapter_absent_from_production_but_in_preview(self):
        with tempfile.TemporaryDirectory(prefix="architect-ch2d-") as tmp:
            root = copy_repo(Path(tmp))
            add_chapter2(root, "draft")
            B.build(root, "production")
            B.build(root, "preview")
            prod = site_text(root / "docs")
            for leak in ("CH99", "測試單元", "測試冊", "Chapter 99"):
                self.assertNotIn(leak, prod)
            self.assertTrue((root / "build" / "preview" / "lessons" / "CH99-O01.html").exists())
            issues, _ = V.run_all(root)
            self.assertIn("CHAP_ARTICLE_STATUS", codes(issues), "已發布文章屬於 draft 章節須報錯")


class ChapterValidationTests(unittest.TestCase):
    """validate 的 CHAP_* 規則；每個測試在暫存複本中改壞一處。"""

    def _issues(self, mutate_entry=None, mutate_curriculum=None):
        with tempfile.TemporaryDirectory(prefix="architect-ch2v-") as tmp:
            root = copy_repo(Path(tmp))
            add_chapter2(root, "published")
            reg_path = root / "wiki" / "chapters.yaml"
            reg = yaml.safe_load(reg_path.read_text(encoding="utf-8"))
            if mutate_entry:
                mutate_entry(reg, reg["chapters"][-1])
            reg_path.write_text(yaml.safe_dump(reg, allow_unicode=True, sort_keys=False), encoding="utf-8")
            if mutate_curriculum:
                cp = root / "wiki" / "chapters" / "CH99" / "curriculum.yaml"
                cur = yaml.safe_load(cp.read_text(encoding="utf-8"))
                mutate_curriculum(cur)
                cp.write_text(yaml.safe_dump(cur, allow_unicode=True, sort_keys=False), encoding="utf-8")
            paths = W.Paths(root)
            cur = W.load_curriculum(paths)
            return codes(V.validate_chapters(paths, cur, W.collect_articles(paths)) + V.validate_curriculum(cur, W.load_registry(paths)))

    def test_valid_fixture_has_no_chapter_errors(self):
        self.assertEqual(self._issues(), set())

    def test_curriculum_outside_wiki_rejected(self):
        self.assertIn("CHAP_CURRICULUM", self._issues(lambda r, e: e.update(curriculum="../tests/fixtures/x.yaml")))

    def test_new_chapter_must_use_prefix(self):
        self.assertIn("CHAP_PREFIX", self._issues(lambda r, e: e.update(lesson_id_prefix="")))
        self.assertIn("CHAP_PREFIX", self._issues(lambda r, e: e.update(anchor_prefix="")))

    def test_lesson_without_chapter_prefix_rejected(self):
        def m(cur):
            cur["lessons"][0]["id"] = "O09"
            cur["lessons"][1]["prerequisites"] = ["O09"]
        self.assertIn("CHAP_LESSON_ID", self._issues(mutate_curriculum=m))

    def test_duplicate_track_across_chapters_rejected(self):
        def m(cur):
            cur["tracks"][0]["id"] = "oop"
            for l in cur["lessons"]:
                l["track"] = "oop"
        self.assertIn("CHAP_DUP_TRACK", self._issues(lambda r, e: e["volumes"][0].update(tracks=["oop"]), m))

    def test_volume_track_must_belong_to_chapter(self):
        self.assertIn("CHAP_VOLUME", self._issues(lambda r, e: e["volumes"][0]["tracks"].append("mvc")))

    def test_unknown_color_rejected(self):
        self.assertIn("CHAP_VOLUME", self._issues(lambda r, e: e["volumes"][0].update(color="rainbow")))

    def test_bad_chapter_id_and_number(self):
        self.assertIn("CHAP_SCHEMA", self._issues(lambda r, e: e.update(number=98)))
        self.assertIn("CHAP_SCHEMA", self._issues(lambda r, e: e.update(id="Chapter99")))

    def test_duplicate_chapter_and_default(self):
        self.assertIn("CHAP_DUP_ID", self._issues(lambda r, e: e.update(id="CH08", number=8)))
        self.assertIn("CHAP_DEFAULT", self._issues(lambda r, e: r.update(default_chapter="CH01")))


if __name__ == "__main__":
    unittest.main()
