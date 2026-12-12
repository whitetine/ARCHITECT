"""真實倉庫狀態與來源工具測試。"""
from __future__ import annotations

import json
import unittest

from helpers import REPO, FixtureProject, W, codes, edit_json

import sources_tool as ST
import validate as V


class RepoHygieneTests(unittest.TestCase):
    def test_gitignore_protects_private_dirs(self):
        lines = {l.strip() for l in (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()}
        for need in ("raw/", ".venv/", "build/"):
            self.assertIn(need, lines)

    def test_docs_contains_no_raw_material(self):
        docs = REPO / "docs"
        self.assertTrue((docs / ".nojekyll").exists(), "請先執行 python scripts/build.py")
        raw_hashes = set()
        if (REPO / "raw").exists():
            raw_hashes = {W.sha256_file(p) for p in (REPO / "raw").rglob("*") if p.is_file()}
        for p in docs.rglob("*"):
            if p.is_file():
                self.assertNotIn(W.sha256_file(p), raw_hashes, f"{p} 與 raw/ 檔案相同")
                self.assertNotIn(p.suffix.lower(), (".md", ".yaml", ".yml"))

    def test_docs_is_production_build(self):
        self.assertEqual(codes(V.validate_site(REPO / "docs", "production")), set())

    def test_full_repository_validation_has_no_errors(self):
        issues, _ = V.run_all(REPO)
        self.assertEqual(codes(issues), set(), [str(i) for i in issues if i.level == "error"])

    def test_registry_is_valid_json_utf8(self):
        json.loads((REPO / "sources/registry.json").read_text(encoding="utf-8"))


class SourcesToolTests(unittest.TestCase):
    def test_record_absorb_is_idempotent(self):
        with FixtureProject() as root:
            # 把 S91 的紀錄移除並改回 verified，模擬尚未吸收
            edit_json(root / "wiki/_absorb_log.json", lambda d: d.update(entries=d["entries"][1:]))
            edit_json(root / "sources/registry.json", lambda d: d["sources"][0].update(status="verified"))
            self.assertTrue(ST.record_absorb(root, "S91", ["O01"], "2026-12-07"))
            self.assertFalse(ST.record_absorb(root, "S91", ["O01"], "2026-12-08"))
            log = W.load_absorb_log(W.Paths(root))
            self.assertEqual(sum(1 for e in log["entries"] if e["source_id"] == "S91"), 1)
            reg = W.load_registry(W.Paths(root))
            self.assertEqual(next(s for s in reg["sources"] if s["source_id"] == "S91")["status"], "absorbed")

    def test_record_absorb_refuses_pending_source(self):
        with FixtureProject() as root:
            with self.assertRaises(ST.SourceToolError):
                ST.record_absorb(root, "S97", ["O02"], "2026-12-07")

    def test_record_absorb_refuses_unknown_article(self):
        with FixtureProject() as root:
            edit_json(root / "wiki/_absorb_log.json", lambda d: d.update(entries=d["entries"][1:]))
            edit_json(root / "sources/registry.json", lambda d: d["sources"][0].update(status="verified"))
            with self.assertRaises(ST.SourceToolError):
                ST.record_absorb(root, "S91", ["O77"], "2026-12-07")


if __name__ == "__main__":
    unittest.main()
