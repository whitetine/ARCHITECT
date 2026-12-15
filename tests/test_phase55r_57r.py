"""Phase 5.5R／5.7R：Visual Debugger 的逐步變化與各檢視資料、Knowledge Graph 的三種檢視頁面。

- 編譯器新增的資料（diff、db 同步、stage／phase／carry、Model Binding 對應）都由 YAML 與範例證據推導，這裡驗證推導的結果。
- schema_version 仍為 1：新增的鍵都是選填（view、stage、carry、binding），舊資料不需修改即可編譯。
- 知識圖譜：graph.json（schema v2）不變；頁面改為焦點／學習路徑／全覽三種檢視，文字版清單照常輸出。
"""
from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

import yaml

from helpers import REPO, W  # noqa: F401

import build as B  # noqa: E402
import experiments as EX  # noqa: E402
import knowledge_graph as KG  # noqa: E402
from test_phase5_chapters import copy_repo  # noqa: E402

PATHS = W.Paths(REPO)


def compiled(eid: str) -> dict:
    data = yaml.safe_load((EX.experiments_dir(PATHS) / f"{eid}.yaml").read_text(encoding="utf-8"))
    return EX.compile_experiment(data, REPO, f"wiki/practice/experiments/{eid}.yaml")


def scenario(exp: dict, sid: str) -> dict:
    return next(s for s in exp["scenarios"] if s["id"] == sid)


class ExplanationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exps, cls.errors = EX.load_experiments(PATHS)

    def test_every_explanation_is_short(self):
        """人工驗收：說明太長、資訊密度太高。每一步的主要說明 ≤ 60 字，其餘放在可展開的 note。"""
        self.assertEqual(self.errors, [])
        for e in self.exps:
            for sc in e["scenarios"]:
                for s in sc["steps"]:
                    with self.subTest(f"{e['id']}/{sc['id']}#{s['n']}"):
                        self.assertLessEqual(len(s["explain"]), 60, s["explain"])

    def test_every_experiment_declares_a_view(self):
        views = {e["id"]: e["view"] for e in self.exps}
        self.assertEqual(views["object-reference"], "memory")
        self.assertEqual(views["request-flow"], "flow")
        self.assertEqual(views["crud-prg"], "flow")
        self.assertEqual(views["model-binding"], "binding")
        self.assertEqual(views["change-tracking"], "ef")
        self.assertTrue(set(views.values()) <= set(EX.VIEWS))

    def test_default_view_from_panels(self):
        self.assertEqual(EX.default_view(["locals", "heap"]), "memory")
        self.assertEqual(EX.default_view(["http", "locals"]), "flow")
        self.assertEqual(EX.default_view(["modelstate", "http"]), "binding")
        self.assertEqual(EX.default_view(["locals", "db"]), "ef")


class DiffTests(unittest.TestCase):
    def test_reference_copy_step_reports_the_variable_change(self):
        e = compiled("object-reference")
        sc = e["scenarios"][0]
        k = next(i for i, s in enumerate(sc["steps"]) if "只複製參考" in s["explain"])
        diff = sc["steps"][k]["diff"]
        self.assertTrue(diff, "這一步應該列出變化")
        self.assertTrue(any(d["kind"] == "local" and "指向" in str(d["after"]) for d in diff), diff)
        # 第 1 步之後的每一步：diff 只描述與上一步的差別（前進、後退一致的基礎）
        for a, b in zip(sc["steps"], sc["steps"][1:]):
            for d in b["diff"]:
                self.assertNotEqual(d.get("before"), d.get("after"), (b["n"], d))

    def test_field_change_keeps_previous_value(self):
        e = compiled("encapsulation")
        changed = [d for sc in e["scenarios"] for s in sc["steps"] for d in s["diff"] if d["kind"] == "field"]
        self.assertTrue(changed)
        self.assertTrue(all(d["before"] is not None or d["after"] is not None for d in changed))


class FlowTests(unittest.TestCase):
    def test_request_flow_stages_and_direction(self):
        e = compiled("request-flow")
        for sc in e["scenarios"]:
            steps = sc["steps"]
            with self.subTest(sc["id"]):
                for s in steps:
                    self.assertIn(s["stage"], EX.STAGES)
                    self.assertIn(s["phase"], ("request", "response"))
                    self.assertIn(s["from"], EX.STAGES)
                first_req = next(s for s in steps if any(m["dir"] == "request" for m in s["http"]))
                self.assertEqual(first_req["from"], "browser")
                self.assertEqual(steps[-1]["phase"], "response")
                self.assertEqual(steps[-1]["stage"], "browser")
                # 先 Request 後 Response：一旦開始回應（View 產生 HTML，或 302 重新導向），同一個請求之後都是 Response
                k = next(i for i, s in enumerate(steps) if s["phase"] == "response")
                self.assertTrue(any(s["phase"] == "request" for s in steps[:k]))
                if any(s["stage"] == "view" for s in steps):
                    self.assertEqual(steps[k]["stage"], "view")

    def test_flow_view_requires_stage(self):
        data = yaml.safe_load((EX.experiments_dir(PATHS) / "request-flow.yaml").read_text(encoding="utf-8"))
        for sc in data["scenarios"]:
            for st in sc["steps"]:
                st.pop("stage", None)
        with self.assertRaises(EX.ExperimentError):
            EX.compile_experiment(data, REPO, "wiki/practice/experiments/request-flow.yaml")

    def test_service_is_not_taught_as_required(self):
        with tempfile.TemporaryDirectory(prefix="architect-55r-") as tmp:
            root = copy_repo(Path(tmp))
            B.build(root, "production")
            html = (root / "docs" / "lab" / "request-flow.html").read_text(encoding="utf-8")
            graph = (root / "docs" / "graph.html").read_text(encoding="utf-8")
        self.assertIn("MVC 本身不要求 Service 或 Repository", html)
        self.assertIn('data-view="flow"', html)
        self.assertIn("不會編譯或執行 C#", html)
        # Obsidian-inspired 改版（OG-D2）：預設模式改為全域圖譜；舊網址 #focus 由 graph.js 轉到局部圖譜
        self.assertIn('data-kg-view="global"', graph)


class BindingTests(unittest.TestCase):
    def test_route_vs_form_precedence_matches_ht25(self):
        """MVC 5 DefaultModelBinder：表單 → 路由 → 查詢字串；HT-25 實測 POST /Edit/2 加上表單 Id=1 時 id=1。"""
        e = compiled("model-binding")
        sc = scenario(e, "route-vs-form")
        last = sc["steps"][-1]["bind"]
        src = {(x["src"], x["key"]): x for x in last["sources"]}
        self.assertEqual(src[("form", "Id")]["status"], "bound")
        self.assertEqual(src[("form", "Id")]["target"], "id")
        self.assertEqual(src[("route", "id")]["status"], "shadowed")
        self.assertEqual(src[("form", EX.TOKEN_KEY)]["status"], "token")
        self.assertEqual(src[("route", "controller")]["status"], "select")
        pid = next(p for p in last["params"] if p["name"] == "id")
        self.assertEqual(pid["value"], "1")
        checks = {c["kind"]: c for c in e["verification"]["checks"] if c["kind"] == "log"}
        self.assertTrue(checks and all(c["ok"] for c in e["verification"]["checks"]))
        self.assertTrue(any("HTTP 403" in m.get("text", "") or "403" in m.get("status", "") or "403" in str(m)
                            for m in sc["steps"][-1]["http"]))

    def test_binding_starts_pending_and_ignores_unknown_fields(self):
        e = compiled("model-binding")
        sc = scenario(e, "overposting")
        first_started = next(s for s in sc["steps"] if s.get("bind") and s["bind"]["started"])
        statuses = {x["status"] for s in sc["steps"] if s.get("bind") for x in s["bind"]["sources"]}
        self.assertIn("ignored", statuses, "overposting 情境中沒有對應屬性的欄位（例如 OwnerId）應標示為忽略")
        self.assertTrue(first_started)
        before = [s for s in sc["steps"] if s.get("bind") and not s["bind"]["started"]]
        for s in before:
            self.assertTrue(all(x["status"] in ("pending", "token", "select") for x in s["bind"]["sources"]))


class EfTests(unittest.TestCase):
    def test_memory_versus_database_until_savechanges(self):
        e = compiled("change-tracking")
        steps = e["scenarios"][0]["steps"]
        differs = [any(x.get("db") is not None and x["db"] != x["values"] for x in s["entities"]) for s in steps]
        self.assertTrue(any(differs), "修改之後、SaveChanges 之前，記憶體與資料庫應不同")
        last = steps[-1]
        self.assertFalse(differs[-1], "SaveChanges 之後應一致")
        self.assertTrue(all(x["state"] == "Unchanged" for x in last["entities"] if x.get("db") is not None))
        self.assertTrue(any(x.get("prev_state") == "Modified" for x in last["entities"]))


class GraphPageTests(unittest.TestCase):
    """以目前建置的正式站（docs/）檢查；docs/ 由 scripts/build.py 產生，validate 會檢查衍生檔同步。"""

    def _page(self) -> tuple[str, dict]:
        docs = REPO / "docs"
        g = json.loads((docs / "assets" / "graph.json").read_text(encoding="utf-8"))
        return (docs / "graph.html").read_text(encoding="utf-8"), g

    def test_three_views_with_aria_tabs(self):
        """改版（OG-D2）：三種模式為全域圖譜／局部圖譜／學習路徑；全域與局部共用力導向畫布（net），學習路徑另有分欄面板。"""
        page, g = self._page()
        for k in ("global", "local", "path"):
            self.assertIn(f'data-kg-view="{k}"', page)
        for pane in ("net", "path"):
            self.assertIn(f'data-kg-pane="{pane}"', page)
        self.assertIn('role="tablist"', page)
        self.assertEqual(page.count('role="tab"'), 3)
        self.assertIn('aria-selected="true"', page)
        self.assertIn('data-kg-wheel-hint', page)
        for act in ("zoom-in", "zoom-out", "fit", "reset", "max", "settings"):
            self.assertIn(f'data-kg-act="{act}"', page)
        # 設定面板與詳細資訊預設收合（減法：工具列只留模式、搜尋、設定、縮放、重設、最大化）
        self.assertRegex(page, r'class="kg-settings"[^>]*hidden')
        self.assertRegex(page, r'<aside class="kg-detail"[^>]*hidden')
        # 單一章節時不輸出章節篩選（減少控制項）
        if len(g["chapters"]) == 1:
            self.assertNotIn('data-kg-filter="chapter"', page)

    def test_pair_summary_matches_graph(self):
        page, g = self._page()
        ps = KG.pair_summary(g)
        non_belongs = [e for e in g["edges"] if e["type"] != "belongs-to"]
        pairs = {frozenset((e["from"], e["to"])) for e in non_belongs}
        self.assertEqual(ps, {"pairs": len(pairs), "edges": len(non_belongs)})
        self.assertLess(ps["pairs"], ps["edges"])
        self.assertIn(f'{ps["edges"]} 條關聯只連接 {ps["pairs"]} 對頁面', page)

    def test_backlinks_still_kept_in_data(self):
        """減少畫面上的線，但不刪除 graph.json 中有意義的資料。"""
        _, g = self._page()
        types = {e["type"] for e in g["edges"]}
        self.assertEqual(types, {"prerequisite", "related", "belongs-to", "backlink"})

    def test_graph_js_has_three_views_and_force_layout(self):
        """改版（OG-D1）：全域／局部以 d3-force 即時模擬，節點可拖曳（fx／fy）；學習路徑仍是方向性分欄版面。"""
        js = (REPO / "templates" / "assets" / "graph.js").read_text(encoding="utf-8")
        for fn in ("renderNet", "renderPath", "startSim", "labelPass"):
            self.assertIn(f"function {fn}", js)
        for force in ("forceLink", "forceManyBody", "forceCollide", "forceCenter"):
            self.assertIn(f"d3.{force}", js)
        self.assertIn("e.ctrlKey || e.metaKey", js, "一般滾輪不縮放，只有 Ctrl／⌘＋滾輪（或最大化時）縮放")
        self.assertRegex(js, r"\.fx\s*=", "拖曳節點時以 fx／fy 固定在指標位置")
        self.assertIn('"#" + st.view', js)
        self.assertIn('m[1] === "focus" ? "local" : m[1] === "atlas" ? "global"', js, "舊網址 #focus／#atlas 相容")
        for bad in ("innerHTML", "eval(", "new Function"):
            self.assertNotIn(bad, js)

    def test_graph_css_minimum_font_sizes(self):
        css = (REPO / "templates" / "assets" / "style.css").read_text(encoding="utf-8")
        sec = css[css.index("§17 Knowledge Graph"):css.index(".chapter-note {")]
        for m in re.finditer(r"font-size:\s*([0-9.]+)px", sec):
            self.assertGreaterEqual(float(m.group(1)), 12, m.group(0))
        self.assertNotIn("--fs-min", sec)


if __name__ == "__main__":
    unittest.main()
