"""來源 registry 與課程規則測試。"""
from __future__ import annotations

import unittest

from helpers import REPO, FixtureProject, W, codes, edit_json

import validate as V


def run_registry(root):
    paths = W.Paths(root)
    return V.validate_registry(W.load_registry(paths), W.load_curriculum(paths), paths, W.load_absorb_log(paths))


class RealRegistryTests(unittest.TestCase):
    """針對真實 sources/registry.json。"""

    def setUp(self):
        self.paths = W.Paths(REPO)
        self.registry = W.load_registry(self.paths)
        self.by_id = {s["source_id"]: s for s in self.registry["sources"]}

    def test_real_registry_has_no_errors(self):
        self.assertEqual(codes(run_registry(REPO)), set())

    def test_blocked_sources_are_blocked(self):
        for sid in ("S01", "S03", "S05"):
            self.assertEqual(self.by_id[sid]["status"], "blocked", sid)
            self.assertTrue(self.by_id[sid]["notes"].strip())

    def test_ingested_sources_have_evidence(self):
        # Phase 2：verified / absorbed 必須有 raw 檔路徑、雜湊、存取日、作者與自撰筆記（AGENTS §3、§8 ingest）
        done = [s for s in self.registry["sources"] if s["status"] in ("verified", "absorbed")]
        self.assertGreaterEqual(len([s for s in done if s["role"] != "methodology"]), 5)
        for s in done:
            with self.subTest(source=s["source_id"]):
                self.assertTrue(s["raw_path"] and s["raw_path"].startswith("raw/"))
                self.assertRegex(s["content_hash"] or "", r"^sha256:[0-9a-f]{64}$")
                self.assertTrue(s["accessed_at"] and s["title"] and s["author"])
                self.assertTrue(s["notes_path"] and (REPO / s["notes_path"]).exists())
                self.assertNotEqual(s["license"].strip(), "")

    def test_deferred_sources_explain_why(self):
        # MS08（延後）與 MS14（版本不符）維持 pending，notes 須說明原因
        for sid in ("MS08", "MS14"):
            self.assertEqual(self.by_id[sid]["status"], "pending", sid)
            self.assertIn("Phase 2", self.by_id[sid]["notes"])

    def test_ef_core_and_aspnet_core_sources_are_scoped(self):
        # MS17、MS18 只能作為比較依據，版本欄位必須標示非 MVC 5 / EF6 依據
        self.assertIn("非 MVC 5", self.by_id["MS18"]["applicable_version"])
        self.assertIn("EF Core", self.by_id["MS17"]["applicable_version"])

    def test_igouist_series_1_to_8_registered_individually(self):
        for n in range(1, 9):
            sid = f"S02-{n:02d}"
            self.assertIn(sid, self.by_id)
            self.assertEqual(self.by_id[sid]["parent_id"], "S02")

    def test_methodology_ids_renamed(self):
        self.assertEqual(self.by_id["MT01"]["role"], "methodology")
        self.assertEqual(self.by_id["MT02"]["role"], "methodology")
        self.assertNotIn("M01", self.by_id)

    def test_real_curriculum_valid(self):
        self.assertEqual(codes(V.validate_curriculum(W.load_curriculum(self.paths), self.registry)), set())


class RegistryRuleTests(unittest.TestCase):
    def test_fixture_registry_valid(self):
        with FixtureProject() as root:
            self.assertEqual(codes(run_registry(root)), set())

    def test_verified_without_hash_rejected(self):
        with FixtureProject() as root:
            def m(d):
                d["sources"][5]["status"] = "verified"  # S97 pending，沒有雜湊
            edit_json(root / "sources/registry.json", m)
            self.assertIn("REG_UNVERIFIED", codes(run_registry(root)))

    def test_unknown_status_rejected(self):
        with FixtureProject() as root:
            edit_json(root / "sources/registry.json", lambda d: d["sources"][0].update(status="done"))
            self.assertIn("REG_STATUS", codes(run_registry(root)))

    def test_duplicate_id_rejected(self):
        with FixtureProject() as root:
            edit_json(root / "sources/registry.json", lambda d: d["sources"][1].update(source_id="S91"))
            self.assertIn("REG_DUP_ID", codes(run_registry(root)))

    def test_missing_field_rejected(self):
        with FixtureProject() as root:
            edit_json(root / "sources/registry.json", lambda d: d["sources"][0].pop("license"))
            self.assertIn("REG_MISSING_FIELD", codes(run_registry(root)))

    def test_blocked_requires_reason(self):
        with FixtureProject() as root:
            edit_json(root / "sources/registry.json", lambda d: d["sources"][6].update(notes=""))
            self.assertIn("REG_BLOCKED_REASON", codes(run_registry(root)))

    def test_absorbed_requires_absorb_log(self):
        with FixtureProject() as root:
            edit_json(root / "wiki/_absorb_log.json", lambda d: d["entries"].pop(0))
            self.assertIn("REG_ABSORB_LOG", codes(run_registry(root)))

    def test_raw_hash_mismatch_detected(self):
        with FixtureProject() as root:
            raw = root / "raw" / "S91.html"
            raw.parent.mkdir()
            raw.write_text("changed content", encoding="utf-8")
            self.assertIn("REG_HASH_MISMATCH", codes(run_registry(root)))

    def test_raw_path_must_be_private(self):
        with FixtureProject() as root:
            edit_json(root / "sources/registry.json", lambda d: d["sources"][0].update(raw_path="docs/S91.html"))
            self.assertIn("REG_RAW_PATH", codes(run_registry(root)))

    def test_unknown_topic_rejected(self):
        with FixtureProject() as root:
            edit_json(root / "sources/registry.json", lambda d: d["sources"][0].update(related_topics=["Z99"]))
            self.assertIn("REG_TOPICS", codes(run_registry(root)))


class CurriculumRuleTests(unittest.TestCase):
    def test_cycle_detected(self):
        cur = {"tracks": [{"id": "oop", "title": "t", "dir": "oop"}], "lessons": [
            {"id": "O01", "track": "oop", "title": "a", "prerequisites": ["O02"]},
            {"id": "O02", "track": "oop", "title": "b", "prerequisites": ["O01"]},
        ]}
        self.assertIn("CUR_CYCLE", codes(V.validate_curriculum(cur, {"sources": []})))

    def test_unknown_prerequisite_detected(self):
        cur = {"tracks": [{"id": "oop", "title": "t", "dir": "oop"}], "lessons": [
            {"id": "O01", "track": "oop", "title": "a", "prerequisites": ["X01"]},
        ]}
        self.assertIn("CUR_PREREQ", codes(V.validate_curriculum(cur, {"sources": []})))


if __name__ == "__main__":
    unittest.main()
