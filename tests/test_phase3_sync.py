"""Phase 3：Wiki 程式碼區塊與 examples 範例檔的同步規則（決策 P3-I1～P3-I4）。

涵蓋：src= 旗標解析、#region wiki: 區域擷取（C#、Razor、JavaScript、巢狀）、縮排正規化、
區塊分類（verified / synced-unverified / drift / missing / sketch / contrast / unlabeled / compile-fail），
validate 的 ART_CODE_* 規則，以及 build 在程式碼區塊上方輸出的狀態標示。
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from helpers import FixtureProject, W, codes, replace_in

import build as B
import validate as V

O01 = "wiki/oop/O01-intro.md"
O02 = "wiki/oop/O02-class.md"
SKETCH_BLOCK = "```csharp sketch\n// 程式碼中的 [S99] 不是引文\nvar g = new Guestbook();\n```"
REL = "examples/mvc5/Demo/Thing.cs"
CS_FILE = (
    "namespace Demo\n"
    "{\n"
    "    #region wiki:Thing\n"
    "    public class Thing\n"
    "    {\n"
    "        public int Id { get; set; }\n"
    "    }\n"
    "    #endregion\n"
    "}\n"
)
BLOCK_BODY = "public class Thing\n{\n    public int Id { get; set; }\n}"


def write_example(root: Path, rel: str = REL, text: str = CS_FILE) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def write_evidence(root: Path, name: str, inputs: dict, result: str = "PASS") -> None:
    ev = root / "reports" / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / f"{name}-latest.json").write_text(json.dumps({"name": name, "result": result, "steps": [], "inputs": inputs}),
                                            encoding="utf-8")


def classify(root: Path, info: str, content: str) -> dict:
    return W.classify_code_block(info, content, root, W.load_evidence(root))


def run_articles(root: Path):
    paths = W.Paths(root)
    return V.validate_articles(W.collect_articles(paths), W.load_registry(paths), W.load_curriculum(paths), paths)


class RegionExtraction(unittest.TestCase):
    def test_code_src_parsing(self):
        self.assertEqual(W.code_src("csharp src=examples/a.cs#R1"), ("examples/a.cs", "R1"))
        self.assertEqual(W.code_src("cshtml sketch src=examples/v.cshtml#View-Edit"), ("examples/v.cshtml", "View-Edit"))
        self.assertIsNone(W.code_src("csharp sketch"))
        self.assertIsNone(W.code_src("csharp"))

    def test_csharp_razor_and_js_markers(self):
        cs = "x\n    #region wiki:A\n    int a;\n    #endregion\n"
        razor = "@* #region wiki:B *@\n<p>@Model.Name</p>\n@* #endregion *@\n"
        js = "// #region wiki:C\nlet c = 1;\n// #endregion\n"
        self.assertEqual(W._normalize_code(W.extract_region(cs, "A")), ["int a;"])
        self.assertEqual(W.extract_region(razor, "B"), "<p>@Model.Name</p>")
        self.assertEqual(W.extract_region(js, "C"), "let c = 1;")

    def test_nested_regions_and_missing_region(self):
        text = "#region wiki:Outer\nA\n#region wiki:Inner\nB\n#endregion\nC\n#endregion\n"
        self.assertEqual(W.extract_region(text, "Outer"), "A\nB\nC")
        self.assertEqual(W.extract_region(text, "Inner"), "B")
        self.assertIsNone(W.extract_region(text, "Nope"))
        self.assertIsNone(W.extract_region("#region wiki:Open\nA\n", "Open"))

    def test_normalize_dedents_and_trims(self):
        self.assertEqual(W._normalize_code("\n    a\r\n      b  \n\n"), ["a", "  b"])


class BlockClassification(unittest.TestCase):
    def test_verified_requires_pass_and_matching_hash(self):
        with FixtureProject() as root:
            path = write_example(root)
            write_evidence(root, "mvc5", {REL: W.sha256_file(path)})
            self.assertEqual(classify(root, f"csharp src={REL}#Thing", BLOCK_BODY)["kind"], "verified")

    def test_changed_file_after_evidence_is_unverified(self):
        with FixtureProject() as root:
            path = write_example(root)
            write_evidence(root, "mvc5", {REL: W.sha256_file(path)})
            path.write_text(CS_FILE + "// 之後修改了檔案\n", encoding="utf-8")
            c = classify(root, f"csharp src={REL}#Thing", BLOCK_BODY)
            self.assertEqual(c["kind"], "synced-unverified")
            self.assertIsNone(c["error"])

    def test_failed_evidence_is_unverified(self):
        with FixtureProject() as root:
            path = write_example(root)
            write_evidence(root, "mvc5", {REL: W.sha256_file(path)}, result="FAIL")
            self.assertEqual(classify(root, f"csharp src={REL}#Thing", BLOCK_BODY)["kind"], "synced-unverified")

    def test_drift_and_missing_are_errors(self):
        with FixtureProject() as root:
            write_example(root)
            drift = classify(root, f"csharp src={REL}#Thing", BLOCK_BODY.replace("Id", "Key"))
            self.assertEqual((drift["kind"], drift["error"][0]), ("drift", "ART_CODE_SRC_DRIFT"))
            no_region = classify(root, f"csharp src={REL}#Other", BLOCK_BODY)
            self.assertEqual(no_region["error"][0], "ART_CODE_SRC_MISSING")
            no_file = classify(root, "csharp src=examples/mvc5/none.cs#Thing", BLOCK_BODY)
            self.assertEqual(no_file["error"][0], "ART_CODE_SRC_MISSING")

    def test_compile_fail_example(self):
        with FixtureProject() as root:
            rel = "examples/oop/compile-fail/X.cs"
            path = write_example(root, rel)
            write_evidence(root, "oop", {rel: W.sha256_file(path)})
            self.assertEqual(classify(root, f"csharp src={rel}#Thing", BLOCK_BODY)["kind"], "verified-compile-fail")

    def test_synced_javascript_is_not_reported_as_verified(self):
        with FixtureProject() as root:
            rel = "examples/mvc5/Demo/app.js"
            path = write_example(root, rel, "// #region wiki:App\nlet a = 1;\n// #endregion\n")
            write_evidence(root, "mvc5", {rel: W.sha256_file(path)})
            c = classify(root, f"js src={rel}#App", "let a = 1;")
            self.assertEqual(c["kind"], "synced-script")
            self.assertIn("尚未在瀏覽器中實際執行", c["label"])

    def test_javascript_with_browser_steps_is_browser_verified(self):
        with FixtureProject() as root:
            rel = "examples/mvc5/Demo/app.js"
            path = write_example(root, rel, "// #region wiki:App\nlet a = 1;\n// #endregion\n")
            ev = root / "reports" / "evidence"
            ev.mkdir(parents=True, exist_ok=True)
            data = {"name": "mvc5", "result": "PASS", "inputs": {rel: W.sha256_file(path)},
                    "steps": [{"step": "BT-01 首頁", "ok": True, "detail": ""}, {"step": "BT-02 回覆", "ok": True, "detail": ""}]}
            (ev / "mvc5-latest.json").write_text(json.dumps(data), encoding="utf-8")
            c = classify(root, f"js src={rel}#App", "let a = 1;")
            self.assertEqual(c["kind"], "verified-browser")
            self.assertIn("2 項 BT 測試通過", c["label"])

    def test_evidence_of_other_project_does_not_count(self):
        with FixtureProject() as root:
            path = write_example(root)
            write_evidence(root, "oop", {REL: W.sha256_file(path)})
            self.assertEqual(classify(root, f"csharp src={REL}#Thing", BLOCK_BODY)["kind"], "synced-unverified")

    def test_flags_without_src(self):
        with FixtureProject() as root:
            self.assertEqual(classify(root, "csharp sketch", "x")["kind"], "sketch")
            self.assertEqual(classify(root, "csharp core", "x")["kind"], "contrast")
            self.assertEqual(classify(root, "cshtml modern", "x")["kind"], "contrast")
            self.assertEqual(classify(root, "csharp", "x")["kind"], "unlabeled")
            self.assertEqual(classify(root, "text", "x")["kind"], "none")


class ValidateCodeRules(unittest.TestCase):
    def test_unlabeled_is_warning_in_draft_and_error_when_published(self):
        with FixtureProject() as root:
            replace_in(root / O01, SKETCH_BLOCK, "```csharp\nvar g = 1;\n```")
            self.assertIn("ART_CODE_UNLABELED", codes(run_articles(root), "error"))
        with FixtureProject() as root:
            replace_in(root / O02, "草稿內容 [S97]", "草稿內容 [S97]\n\n```csharp\nvar g = 1;\n```\n")
            issues = run_articles(root)
            self.assertIn("ART_CODE_UNLABELED", codes(issues, "warning"))
            self.assertNotIn("ART_CODE_UNLABELED", codes(issues, "error"))

    def test_drift_is_error(self):
        with FixtureProject() as root:
            write_example(root)
            replace_in(root / O01, SKETCH_BLOCK, f"```csharp src={REL}#Thing\npublic class Thing {{ }}\n```")
            self.assertIn("ART_CODE_SRC_DRIFT", codes(run_articles(root)))

    def test_code_verified_claim_needs_every_block_verified(self):
        with FixtureProject() as root:
            replace_in(root / O01, "status: published", "status: published\ncode_verified: true")
            self.assertIn("ART_CODE_VERIFIED_CLAIM", codes(run_articles(root)))   # 只有 sketch 區塊

    def test_code_verified_claim_accepted_with_verified_block(self):
        with FixtureProject() as root:
            path = write_example(root)
            write_evidence(root, "mvc5", {REL: W.sha256_file(path)})
            replace_in(root / O01, SKETCH_BLOCK, f"```csharp src={REL}#Thing\n{BLOCK_BODY}\n```")
            replace_in(root / O01, "status: published", "status: published\ncode_verified: true")
            found = codes(run_articles(root))
            self.assertFalse(found & {"ART_CODE_VERIFIED_CLAIM", "ART_CODE_UNVERIFIED", "ART_CODE_SRC_DRIFT"}, found)

    def test_synced_but_unverified_block_is_flagged_outside_draft(self):
        with FixtureProject() as root:
            write_example(root)
            replace_in(root / O01, SKETCH_BLOCK, f"```csharp src={REL}#Thing\n{BLOCK_BODY}\n```")
            self.assertIn("ART_CODE_UNVERIFIED", codes(run_articles(root)))


class BuildCodeStatus(unittest.TestCase):
    def test_status_badge_rendered_before_code(self):
        with FixtureProject() as root:
            path = write_example(root)
            write_evidence(root, "mvc5", {REL: W.sha256_file(path)})
            replace_in(root / O01, SKETCH_BLOCK, f"```csharp src={REL}#Thing\n{BLOCK_BODY}\n```\n\n" + SKETCH_BLOCK)
            B.build(root, "production")
            html = (root / "docs/lessons/O01.html").read_text(encoding="utf-8")
            self.assertIn("code-status-verified", html)
            self.assertIn(f"<code>{REL}#Thing</code>", html)
            self.assertIn("code-status-sketch", html)
            # Phase 4：程式碼經語法上色後關鍵字被 span 分開，改以第一個 <pre 的位置確認狀態標示在程式碼之前
            self.assertLess(html.index("code-status-verified"), html.index("<pre"))
            self.assertIn('<span class="tok-keyword">public</span>', html)
            # Phase 4.2：區塊數移到中繼資料列（「已驗證 1 / 2（示意 1）」），不再在提示中重複
            self.assertIn('已驗證 1 / 2<span class="meta-sub">（示意 1）</span>', html)


if __name__ == "__main__":
    unittest.main()
