"""Phase 5.5 Visual Debugger：實驗資料、與 C# 範例結果的一致性、建置輸出。

- 實驗資料：wiki/practice/experiments/*.yaml（唯一來源），由 scripts/experiments.py 編譯成每一步的完整狀態。
- 「前進、後退一致」：任何一步的狀態只由第 1～n 步的資料決定，與瀏覽順序無關；測試以「只編譯前 n 步」驗證。
- 「與 C# 範例一致」：程式碼逐行等於範例檔的 #region；最後的主控台輸出等於 expected-output.txt（由實際執行比對）；
  標了 log 的步驟依序出現在 IIS Express 的實際流程紀錄；引用的測試編號在證據中都是 PASS。
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from helpers import REPO, W  # noqa: F401

import build as B  # noqa: E402
import experiments as EX  # noqa: E402
import validate as V  # noqa: E402
from test_phase5_chapters import add_chapter2, copy_repo  # noqa: E402

FIRST_BATCH = ["class-object", "object-reference", "encapsulation", "polymorphism",
               "request-flow", "model-binding", "change-tracking", "crud-prg"]
PATHS = W.Paths(REPO)


def load(eid: str) -> dict:
    return yaml.safe_load((EX.experiments_dir(PATHS) / f"{eid}.yaml").read_text(encoding="utf-8"))


def compiled(eid: str) -> dict:
    return EX.compile_experiment(load(eid), REPO, f"wiki/practice/experiments/{eid}.yaml")


def step_where(exp: dict, scenario: str, needle: str) -> dict:
    sc = next(s for s in exp["scenarios"] if s["id"] == scenario)
    return next(s for s in sc["steps"] if needle in s["explain"])


class ExperimentDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exps, cls.errors = EX.load_experiments(PATHS)
        cls.by_id = {e["id"]: e for e in cls.exps}

    def test_first_batch_all_present_and_verified(self):
        self.assertEqual(self.errors, [])
        self.assertEqual([e["id"] for e in self.exps], FIRST_BATCH)
        for e in self.exps:
            with self.subTest(e["id"]):
                bad = [c["detail"] for c in e["verification"]["checks"] if not c["ok"]]
                self.assertEqual(e["verification"]["status"], "verified", bad)
                kinds = {c["kind"] for c in e["verification"]["checks"]}
                self.assertIn("compiled", kinds)
                self.assertTrue(kinds & {"output", "log", "test"}, "必須有實際執行的證據，不只是建置")

    def test_articles_exist_and_chapter_registered(self):
        ids = {a.id for a in W.collect_articles(PATHS)}
        chapters = {c["id"] for c in W.load_curriculum(PATHS)["chapters"]}
        for e in self.exps:
            with self.subTest(e["id"]):
                self.assertTrue(set(e["articles"]) <= ids, set(e["articles"]) - ids)
                self.assertIn(e["chapter"], chapters)

    def test_code_is_single_sourced_from_example_regions(self):
        for e in self.exps:
            for c in e["code"]:
                with self.subTest(f'{e["id"]}:{c["id"]}'):
                    rel, region = c["src"].split("#")
                    text = W.extract_region(W.read_text(REPO / rel), region)
                    self.assertEqual(c["lines"], W._normalize_code(text))
                    self.assertTrue(c["compiled"], "範例檔必須在 PASS 證據中且雜湊相同")

    def test_yaml_does_not_contain_code(self):
        """程式碼只能從範例檔取出：YAML 不得有 source/code 文字欄位。"""
        for p in EX.experiments_dir(PATHS).glob("*.yaml"):
            data = yaml.safe_load(p.read_text(encoding="utf-8"))
            for c in data["code"]:
                self.assertEqual(set(c) - {"id", "src", "label"}, set(), p.name)

    def test_every_step_points_at_a_real_line(self):
        for e in self.exps:
            sizes = {c["id"]: len(c["lines"]) for c in e["code"]}
            for sc in e["scenarios"]:
                for s in sc["steps"]:
                    self.assertTrue(1 <= s["line"] <= sizes[s["code"]], f'{e["id"]} {sc["id"]} #{s["n"]}')
                    self.assertTrue(s["explain"])

    def test_only_needed_panels(self):
        self.assertNotIn("http", self.by_id["class-object"]["panels"], "OOP 實驗不需要 HTTP 面板")
        self.assertNotIn("db", self.by_id["polymorphism"]["panels"])
        self.assertIn("http", self.by_id["request-flow"]["panels"])
        self.assertEqual(self.by_id["change-tracking"]["panels"], ["locals", "db"])

    def test_forward_and_backward_give_identical_state(self):
        """第 n 步的狀態＝只編譯前 n 步得到的最後狀態（無論從前面走來或從後面退回）。"""
        for eid in FIRST_BATCH:
            raw = load(eid)
            full = compiled(eid)
            for si, sc in enumerate(raw["scenarios"]):
                for n in range(1, len(sc["steps"]) + 1):
                    if n < 2:
                        continue  # 每個情境至少 2 步
                    part = copy.deepcopy(raw)
                    part["scenarios"] = [dict(sc, steps=sc["steps"][:n])]
                    got = EX.compile_experiment(part, REPO, check_panels=False)["scenarios"][0]["steps"][-1]
                    want = full["scenarios"][si]["steps"][n - 1]
                    self.assertEqual(got, want, f"{eid} {sc['id']} 第 {n} 步")

    def test_console_output_matches_real_run(self):
        for eid, section in (("class-object", "wiki:O02-guestbooks"), ("object-reference", "wiki:O02-value-reference"),
                             ("encapsulation", "wiki:O03-encapsulation-demo"), ("polymorphism", "wiki:O04-formatters")):
            with self.subTest(eid):
                want = EX.expected_section(REPO, "examples/oop/expected-output.txt", section)
                got = self.by_id[eid]["scenarios"][0]["steps"][-1]["console"]
                self.assertEqual(got, want)
                # 實際執行紀錄（oop-latest.log）中也有同一段輸出
                # 證據紀錄保存的是程式實際輸出（Windows 主控台的換行為 \r\r\n），先正規化再取出同一段
                raw = (REPO / "reports/evidence/oop-latest.log").read_bytes().decode("utf-8")
                log = raw.replace("\r\r\n", "\n").replace("\r\n", "\n")
                block = log.split(f"（{section}） ==\n", 1)[1].split("\n\n", 1)[0].splitlines()
                self.assertEqual([re.sub(r"\d{4}-\d{2}-\d{2}", "<DATE>", x) for x in block], want)

    def test_object_reference_semantics(self):
        e = self.by_id["object-reference"]
        s = step_where(e, "main", "只複製參考")
        objs = {o["id"]: o for o in s["objects"]}
        self.assertEqual(objs["p1"]["referrers"], ["o1", "o2"])
        last = e["scenarios"][0]["steps"][-1]
        loc = {v["name"]: v for v in last["frames"][-1]["locals"]}
        self.assertEqual((loc["v1"]["value"], loc["v2"]["value"]), ("{ X = 1 }", "{ X = 99 }"), "struct 各自獨立")
        self.assertEqual(loc["o1"]["ref"], loc["o2"]["ref"])
        self.assertEqual(next(f for f in last["objects"][0]["fields"] if f["name"] == "X")["value"], "99")

    def test_class_object_two_independent_objects_share_static(self):
        last = self.by_id["class-object"]["scenarios"][0]["steps"][-1]
        self.assertEqual(len(last["objects"]), 2)
        names = [next(f["value"] for f in o["fields"] if f["name"] == "Name") for o in last["objects"]]
        self.assertEqual(names, ['"小明"', '"匿名"'])
        self.assertEqual(last["statics"][0]["value"], "2")
        self.assertEqual(len(last["frames"]), 1, "建構式與方法都已返回")

    def test_encapsulation_state_unchanged_after_rejection(self):
        e = self.by_id["encapsulation"]
        before = step_where(e, "main", "丟出 ArgumentException")
        after = step_where(e, "main", "catch 接住它")
        fields = lambda s: {f["name"]: f.get("value") for f in s["objects"][0]["fields"]}  # noqa: E731
        self.assertEqual(fields(after)["_content"], '"第二版內容"')
        self.assertEqual(fields(after), fields(before))
        self.assertEqual([f["name"] for f in after["frames"]], ["Program.Main()"], "例外使 set 與 Edit 兩層都中止")

    def test_polymorphism_dispatches_by_runtime_type(self):
        frames = [f["name"] for sc in self.by_id["polymorphism"]["scenarios"] for s in sc["steps"] for f in s["frames"][-1:]]
        self.assertIn("EntryFormatter.Title()", frames)     # FullFormatter 未覆寫 → 基底版本
        self.assertIn("PreviewFormatter.Title()", frames)   # 覆寫 → 衍生版本
        self.assertIn("FullFormatter.Format(Guestbooks entry)", frames)

    def test_request_flow_matches_iis_express_logs(self):
        e = self.by_id["request-flow"]
        logs = [c for c in e["verification"]["checks"] if c["kind"] == "log"]
        self.assertEqual(len(logs), 2)
        self.assertTrue(all(c["ok"] for c in logs))
        post = next(s for s in e["scenarios"] if s["id"] == "post-edit")
        self.assertEqual(post["steps"][-1]["http"][-1]["line"], "HTTP 302")
        update = next(s for s in post["steps"] if any("UPDATE" in q for q in s["sql"][-1:]))
        self.assertEqual(update["entities"][0]["state"], "Modified")
        self.assertEqual(update["entities"][0]["modified"], ["Name", "Content", "UpdatedAt"])
        get = next(s for s in e["scenarios"] if s["id"] == "get-edit")
        self.assertFalse(any("UPDATE" in q for q in get["steps"][-1]["sql"]), "GET 不修改資料")

    def test_change_tracking_states(self):
        e = self.by_id["change-tracking"]
        states = [{x["key"]: x["state"] for x in s["entities"]} for s in e["scenarios"][0]["steps"]]
        self.assertIn({"小明": "Modified", "小華": "Added"}, states)
        self.assertEqual(states[-1], {"小明": "Unchanged", "小華": "Unchanged"})
        sql = e["scenarios"][0]["steps"][-1]["sql"]
        self.assertEqual(sum(q.startswith("SELECT") for q in sql), 1, "Find 不再查詢（UT-EF-13：SELECT 1 次）")
        self.assertIn("SET [Content] = @0, [UpdatedAt] = @1", sql[1])

    def test_crud_new_request_has_new_context(self):
        steps = self.by_id["crud-prg"]["scenarios"][0]["steps"]
        get = next(s for s in steps if s["http"] and s["http"][-1]["line"] == "GET /")
        self.assertEqual(get["entities"], [], "第二個請求的 DbContext 是新的")
        self.assertEqual(get["frames"], [])
        self.assertEqual([m["line"] for m in steps[-1]["http"]], [
            "POST /Guestbooks/Create?userId=demo-user-2", "HTTP 302", "GET /", "HTTP 200", "GET /"])


class ExperimentValidationTests(unittest.TestCase):
    def bad(self, mutate, needle):
        data = load("object-reference")
        mutate(data)
        with self.assertRaises(EX.ExperimentError) as cm:
            EX.compile_experiment(data, REPO)
        self.assertIn(needle, str(cm.exception))

    def test_rejects_invalid_data(self):
        self.bad(lambda d: d.update(panels=["locals", "heap", "console", "http"]), "宣告了但沒有")
        self.bad(lambda d: d.update(panels=["locals", "console"]), "未宣告的面板")
        self.bad(lambda d: d["scenarios"][0]["steps"][8]["locals"]["o2"].update(ref="nope"), "不存在的物件")
        self.bad(lambda d: d["scenarios"][0]["steps"][2].update(at="X"), "必須剛好 1 次")
        self.bad(lambda d: d["scenarios"][0]["steps"][2].update(ret=5), "ret")
        self.bad(lambda d: d["scenarios"][0]["steps"][2].update(explain=""), "explain")
        self.bad(lambda d: d["code"][0].update(src="scripts/build.py#x"), "examples/")
        self.bad(lambda d: d.update(articles=[]), "articles")
        self.bad(lambda d: d.update(extra=1), "未知欄位")
        self.bad(lambda d: d["scenarios"][0]["steps"][2].update(eval="1"), "未知欄位")

    def test_wrong_output_or_log_is_unverified(self):
        data = load("object-reference")
        data["scenarios"][0]["steps"][5]["out"] = "struct：v1.X = 99，v2.X = 99"
        self.assertEqual(EX.compile_experiment(data, REPO)["verification"]["status"], "unverified")
        data = load("request-flow")
        data["scenarios"][1]["steps"][-1]["log"] = "HTTP 200，Location: /"
        self.assertEqual(EX.compile_experiment(data, REPO)["verification"]["status"], "unverified")
        data = load("crud-prg")
        data["scenarios"][0]["steps"][0]["evidence"] = ["HT-99"]
        self.assertEqual(EX.compile_experiment(data, REPO)["verification"]["status"], "unverified")

    def test_changed_example_file_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_repo(Path(tmp))
            p = root / "examples/oop/Architect.Oop/O02/ValueAndReference.cs"
            p.write_text(p.read_text(encoding="utf-8") + "\n// changed\n", encoding="utf-8")
            exps, errors = EX.load_experiments(W.Paths(root))
            e = next(x for x in exps if x["id"] == "object-reference")
            self.assertEqual(e["verification"]["status"], "unverified")
            issues = V.validate_experiments(W.Paths(root))
            self.assertIn("EXP_UNVERIFIED", {i.code for i in issues})

    def test_yaml_error_reported_per_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_repo(Path(tmp))
            (root / "wiki/practice/experiments/broken.yaml").write_text("a: [", encoding="utf-8")
            exps, errors = EX.load_experiments(W.Paths(root))
            self.assertEqual(len(exps), len(FIRST_BATCH))
            self.assertEqual([f for f, _ in errors], ["wiki/practice/experiments/broken.yaml"])


class DebuggerFrontendTests(unittest.TestCase):
    def test_player_never_executes_or_injects_code(self):
        js = (REPO / "templates/assets/debugger.js").read_text(encoding="utf-8")
        for bad in ("eval(", "new Function", "innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(bad, js)


class DebuggerBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = copy_repo(Path(cls.tmp.name))
        B.build(cls.root, "production")
        cls.docs = cls.root / "docs"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_pages_and_assets(self):
        for eid in FIRST_BATCH:
            page = (self.docs / "lab" / f"{eid}.html").read_text(encoding="utf-8")
            self.assertIn('id="vd-data"', page)
            self.assertIn("教學模擬", page)
            self.assertIn("不會編譯或執行 C#", page)
            self.assertIn('src="../assets/debugger.js"', page)
            self.assertIn("文字版：全部步驟", page, "無 JavaScript 時的替代內容")
            data = page.split('<script type="application/json" id="vd-data">', 1)[1].split("</script>", 1)[0]
            self.assertNotIn("</", data)
            json.loads(data.replace("<\\/", "</"))
        labs = json.loads((self.docs / "assets/labs.json").read_text(encoding="utf-8"))
        self.assertEqual([x["id"] for x in labs["experiments"]], FIRST_BATCH)
        self.assertTrue(all(x["verification"] == "verified" for x in labs["experiments"]))
        hub = (self.docs / "lab.html").read_text(encoding="utf-8")
        self.assertEqual(hub.count('class="vd-card"'), 8)
        self.assertNotIn("規劃中", hub, "入口頁不得出現尚未開發功能的假項目")
        self.assertNotIn("debugger.js", (self.docs / "index.html").read_text(encoding="utf-8"), "首頁不放操作介面")

    def test_lesson_pages_link_their_experiments(self):
        o02 = (self.docs / "lessons/O02.html").read_text(encoding="utf-8")
        self.assertIn('href="../lab/class-object.html"', o02)
        self.assertIn('href="../lab/object-reference.html"', o02)
        m04 = (self.docs / "lessons/M04.html").read_text(encoding="utf-8")
        for eid in ("request-flow", "model-binding", "crud-prg"):
            self.assertIn(f'href="../lab/{eid}.html"', m04)
        self.assertNotIn("../lab/", (self.docs / "lessons/W01.html").read_text(encoding="utf-8"))

    def test_experiment_hidden_when_articles_unpublished_or_chapter_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_repo(Path(tmp))
            add_chapter2(root, status="draft")
            exp = load("object-reference")
            exp.update(id="ch99-demo", chapter="CH99", articles=["CH99-O01"], order=99)
            (root / "wiki/practice/experiments/ch99-demo.yaml").write_text(yaml.safe_dump(exp, allow_unicode=True), encoding="utf-8")
            B.build(root, "production")
            self.assertFalse((root / "docs/lab/ch99-demo.html").exists())
            B.build(root, "preview")
            self.assertTrue((root / "build/preview/lab/ch99-demo.html").exists())


if __name__ == "__main__":
    unittest.main()
