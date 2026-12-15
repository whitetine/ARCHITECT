"""Visual Debugger 實驗資料：讀取、檢查與編譯（Phase 5.5）。

唯一來源：wiki/practice/experiments/<id>.yaml（AGENTS.md §9 G4：互動資料的唯一來源在 wiki/practice/）。
- 程式碼不複製到 YAML：以 `src: <examples 內路徑>#<區域>` 引用範例檔的 `#region wiki:<區域>`，建置時才取出。
- 每一步只寫「這一步改變了什麼」（delta）；本模組依序套用，產生每一步的完整狀態（snapshot）。
  瀏覽器只顯示第 n 步的 snapshot，不計算任何東西，所以前進、後退、跳步的結果必然一致，也不執行任何程式碼。
- 驗證狀態由證據計算，不由作者宣告：
    compiled  ：每個引用的範例檔都在 reports/evidence/<專案>-latest.json 中 PASS，且雜湊相同（與文章程式碼區塊同一規則）
    output    ：最後一步的主控台輸出與 expected-output.txt 對應段落逐行相同（該段落由實際執行比對過）
    log       ：標了 `log:` 的步驟，依序出現在實際執行紀錄（例如 IIS Express 的流程紀錄）中
    checks    ：列出的測試編號（KV-OOP-xx、UT-xx、HT-xx、BT-xx）在證據紀錄中都是 PASS／OK
  任何一項失敗，validate 會報錯，網站把實驗標為「尚未驗證」。

用法：python scripts/experiments.py [--json]   列出實驗與驗證結果
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib as W  # noqa: E402

SCHEMA_VERSION = 1
EXPERIMENT_ID_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
PANELS = ("locals", "stack", "heap", "console", "http", "modelstate", "db")
PANEL_LABEL = {
    "locals": "區域變數",
    "stack": "呼叫堆疊",
    "heap": "物件與參考",
    "console": "主控台輸出",
    "http": "HTTP 請求與回應",
    "modelstate": "ModelState",
    "db": "資料庫與 Entity 狀態",
}
STEP_KEYS = {"at", "in", "nth", "explain", "call", "ret", "locals", "drop", "statics", "new", "set", "out", "http", "sql",
             "entities", "rows", "modelstate", "log", "evidence", "note", "stage", "carry"}
# Phase 5.5R：每個實驗依類型選擇一種主要視覺化（選填；未填時由面板推定）
VIEWS = ("memory", "flow", "binding", "ef")
VIEW_LABEL = {"memory": "變數與物件", "flow": "請求的資料流向", "binding": "請求資料 → Action 參數", "ef": "Entity State 與資料庫"}
# MVC 資料流的元件（flow 檢視）：stage 指出「這一步在哪個元件」，carry 是此刻在元件之間傳遞的資料
STAGES = ("browser", "routing", "controller", "service", "data", "view")
STAGE_LABEL = {"browser": "瀏覽器", "routing": "Routing", "controller": "Controller", "service": "Service",
               "data": "DbContext／資料庫", "view": "View"}
# MVC 5 DefaultModelBinder 預設的 value provider 查詢順序（同名時先找到的值勝出；HT-25 實測表單優先於路由）
BIND_ORDER = ("form", "route", "query")
BIND_SOURCE_LABEL = {"form": "表單（Form）", "route": "路由（Route）", "query": "查詢字串（Query String）"}
TOKEN_KEY = "__RequestVerificationToken"
ENTITY_STATES = ("Detached", "Unchanged", "Added", "Modified", "Deleted")
TOP_KEYS = {"schema_version", "id", "chapter", "order", "title", "summary", "articles", "panels", "code", "evidence",
            "sources", "scenarios", "notes", "view"}
SCENARIO_KEYS = {"id", "title", "summary", "steps", "binding"}
TEST_ID_RE = re.compile(r"^(KV-OOP|UT-[A-Z]+|HT|BT)-\d{2}$")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


class ExperimentError(Exception):
    pass


def experiments_dir(paths: W.Paths) -> Path:
    return paths.wiki / "practice" / "experiments"


def load_raw(paths: W.Paths) -> list[tuple[Path, dict]]:
    import yaml
    d = experiments_dir(paths)
    out = []
    if not d.is_dir():
        return out
    for p in sorted(d.glob("*.yaml")):
        try:
            data = yaml.safe_load(W.read_text(p)) or {}
        except yaml.YAMLError as exc:
            data = {"__yaml_error__": str(exc).replace("\n", " ")}
        out.append((p, data))
    return out


# ---------------------------------------------------------------------------
# 證據
# ---------------------------------------------------------------------------
def _evidence_log_text(root: Path, project: str) -> str:
    p = root / "reports" / "evidence" / f"{project}-latest.log"
    return W.read_text(p) if p.exists() else ""


def passed_tests(root: Path, project: str) -> set[str]:
    """從證據紀錄取出通過的測試編號：`PASS KV-OOP-01 …`、`PASS UT-EF-13 …`、`# HT-03 …: OK`、`# BT-06 …: OK`。"""
    text = _evidence_log_text(root, project)
    ok = set()
    for line in text.splitlines():
        m = re.match(r"^PASS ((?:KV-OOP|UT-[A-Z]+)-\d{2})\b", line)
        if m:
            ok.add(m.group(1))
            continue
        m = re.match(r"^# ((?:HT|BT)-\d{2}) .*: OK\b", line)
        if m:
            ok.add(m.group(1))
    return ok


def expected_section(root: Path, rel: str, section: str) -> list[str] | None:
    """expected-output.txt 中 `== … （<section>） ==` 之後、下一個空行之前的各行。"""
    p = root / rel
    if not p.exists():
        return None
    lines = W.read_text(p).replace("\r\n", "\n").split("\n")
    for i, line in enumerate(lines):
        if line.startswith("== ") and f"（{section}）" in line:
            body = []
            for l in lines[i + 1:]:
                if not l.strip():
                    break
                body.append(l)
            return body
    return None


# ---------------------------------------------------------------------------
# 編譯
# ---------------------------------------------------------------------------
def _val(spec, where: str, objects: dict) -> dict:
    """變數／欄位值：{t: 型別, v: 顯示文字} 或 {t: 型別, ref: 物件 id}。"""
    if not isinstance(spec, dict) or "t" not in spec or ("v" in spec) == ("ref" in spec):
        raise ExperimentError(f"{where}：值必須是 {{t: 型別, v: 值}} 或 {{t: 型別, ref: 物件}}，收到 {spec!r}")
    out = {"type": str(spec["t"])}
    if "ref" in spec:
        ref = str(spec["ref"])
        if ref not in objects:
            raise ExperimentError(f"{where}：參考了不存在的物件 {ref}")
        out["ref"] = ref
    else:
        out["value"] = str(spec["v"])
    return out


def _find_line(code: list[dict], step: dict, where: str) -> tuple[str, int]:
    text = step.get("at")
    if not isinstance(text, str) or not text.strip():
        raise ExperimentError(f"{where}：at 必須是目前執行那一行中的一段文字")
    pool = [c for c in code if step.get("in") in (None, c["id"])]
    if step.get("in") and not pool:
        raise ExperimentError(f"{where}：in 指定了不存在的程式碼 {step.get('in')}")
    hits = [(c["id"], i + 1) for c in pool for i, line in enumerate(c["lines"]) if text in line]
    nth = step.get("nth")
    if nth is not None:
        if not isinstance(nth, int) or not 1 <= nth <= len(hits) or len(hits) < 2:
            raise ExperimentError(f"{where}：at「{text}」出現 {len(hits)} 次，nth={nth!r} 無效（只有重複出現時才用 nth）")
        return hits[nth - 1]
    if len(hits) != 1:
        raise ExperimentError(f"{where}：at「{text}」在程式碼中出現 {len(hits)} 次，必須剛好 1 次（可用 in 指定檔案，或以 nth 指定第幾次）")
    return hits[0]


def _referrers(state: dict) -> dict[str, list[str]]:
    refs: dict[str, list[str]] = {}
    for fi, fr in enumerate(state["frames"]):
        for v in fr["locals"]:
            if v.get("ref"):
                refs.setdefault(v["ref"], []).append(v["name"] if fi == len(state["frames"]) - 1 else f'{fr["name"]} 的 {v["name"]}')
    for o in state["objects"]:
        for f in o["fields"]:
            if f.get("ref"):
                refs.setdefault(f["ref"], []).append(f'{o["label"]}.{f["name"]}')
    for s in state["statics"]:
        if s.get("ref"):
            refs.setdefault(s["ref"], []).append(s["name"])
    return refs


def default_view(panels: list) -> str:
    """未寫 view 時的推定：有 ModelState → binding；有 HTTP → flow；只有資料庫 → ef；其他 → memory。"""
    if "modelstate" in panels:
        return "binding"
    if "http" in panels:
        return "flow"
    if "db" in panels:
        return "ef"
    return "memory"


def _binding_spec(spec, where: str) -> dict:
    """情境的 binding：route（路由值）與 params（Action 參數；複雜型別以 properties 列出可繫結的屬性）。"""
    if not isinstance(spec, dict) or not isinstance(spec.get("params"), list) or not spec["params"]:
        raise ExperimentError(f"{where}：view: binding 的每個情境都需要 binding.params（Action 的參數）")
    route = {str(k): str(v) for k, v in (spec.get("route") or {}).items()}
    params = []
    for p in spec["params"]:
        if not isinstance(p, dict) or not p.get("name") or not p.get("type"):
            raise ExperimentError(f"{where}：binding.params 的每一項需要 name 與 type")
        props = p.get("properties")
        params.append({"name": str(p["name"]), "type": str(p["type"]),
                       "properties": [str(x) for x in props] if props is not None else None})
    return {"route": route, "params": params}


def _parse_request(msg: dict, route: dict) -> list[dict]:
    """把 HTTP 請求拆成三種來源：路由值（binding.route）、查詢字串（網址 ? 之後）、表單（body 的 name=value）。"""
    target = msg["line"].split(" ", 1)[1] if " " in msg["line"] else msg["line"]
    query = target.split("?", 1)[1] if "?" in target else ""
    out = [{"src": "route", "key": k, "value": v} for k, v in route.items()]
    for part in filter(None, query.split("&")):
        k, _, v = part.partition("=")
        out.append({"src": "query", "key": k, "value": v})
    for line in msg["body"]:
        if "=" in line:
            k, _, v = line.partition("=")
            out.append({"src": "form", "key": k, "value": v})
    return out


def _bind_state(spec: dict, state: dict, where: str) -> dict:
    """某一步的繫結狀態：每個來源欄位對應到哪個參數或屬性、是否已繫結、被忽略或被同名的較前來源蓋過。
    「已繫結」以 ModelState 是否已有該鍵為準（與 DefaultModelBinder 實際記錄的一致）。"""
    req = next((m for m in reversed(state["http"]) if m["dir"] == "request"), None)
    if req is None:
        raise ExperimentError(f"{where}：binding 檢視需要先有 HTTP 請求")
    sources = _parse_request(req, spec["route"])
    ms = state["modelstate"]
    entries = {e["key"].lower(): e for e in (ms or {}).get("entries", [])}
    targets: dict[str, str] = {}                                # 小寫鍵 → 顯示用目標（id、input.Name）
    for p in spec["params"]:
        if p["properties"] is None:
            targets[p["name"].lower()] = p["name"]
        else:
            for prop in p["properties"]:
                targets[prop.lower()] = f'{p["name"]}.{prop}'
    winner: dict[str, int] = {}
    for src in BIND_ORDER:
        for i, s in enumerate(sources):
            if s["src"] == src and s["key"].lower() in targets and s["key"].lower() not in winner:
                winner[s["key"].lower()] = i
    out_sources = []
    for i, s in enumerate(sources):
        k = s["key"].lower()
        if s["key"] == TOKEN_KEY:
            status, target = "token", None
        elif s["src"] == "route" and k in ("controller", "action"):
            status, target = "select", None
        elif k not in targets:
            status, target = ("ignored" if ms is not None else "pending"), None
        elif winner.get(k) != i:
            status, target = ("shadowed" if k in entries else "pending"), targets[k]
        else:
            status, target = ("bound" if k in entries else "pending"), targets[k]
        out_sources.append({**s, "status": status, "target": target})

    def prop_state(name: str) -> dict:
        e = entries.get(name.lower())
        return {"name": name, "bound": e is not None, "value": e["value"] if e else None, "errors": e["errors"] if e else []}

    params = []
    for p in spec["params"]:
        if p["properties"] is None:
            params.append({"name": p["name"], "type": p["type"], **{k: v for k, v in prop_state(p["name"]).items() if k != "name"},
                           "props": None})
        else:
            params.append({"name": p["name"], "type": p["type"], "created": ms is not None,
                           "props": [prop_state(x) for x in p["properties"]]})
    return {"started": ms is not None, "sources": out_sources, "params": params}


def compile_experiment(data: dict, root: Path, src_file: str = "", check_panels: bool = True) -> dict:
    """把 YAML 編譯成網站用的資料；所有錯誤以 ExperimentError 回報。"""
    where0 = src_file or str(data.get("id"))
    if "__yaml_error__" in data:
        raise ExperimentError(f"{where0}：YAML 格式錯誤：{data['__yaml_error__']}")
    unknown = set(data) - TOP_KEYS
    if unknown:
        raise ExperimentError(f"{where0}：未知欄位 {sorted(unknown)}")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ExperimentError(f"{where0}：schema_version 必須是 {SCHEMA_VERSION}")
    eid = str(data.get("id", ""))
    if not EXPERIMENT_ID_RE.match(eid):
        raise ExperimentError(f"{where0}：id 必須是 kebab-case")
    if src_file and PurePosixPath(src_file).stem != eid:
        raise ExperimentError(f"{where0}：檔名必須是 {eid}.yaml")
    for key in ("chapter", "title", "summary"):
        if not data.get(key):
            raise ExperimentError(f"{where0}：{key} 為必填")
    articles = [str(a) for a in data.get("articles") or []]
    if not articles:
        raise ExperimentError(f"{where0}：articles 至少要有一篇對應的 Wiki 文章")
    panels = list(data.get("panels") or [])
    bad = [p for p in panels if p not in PANELS]
    if bad or not panels:
        raise ExperimentError(f"{where0}：panels 只能是 {PANELS}，收到 {panels}")

    # 程式碼：一律從範例檔的 #region 取出
    evidence = W.load_evidence(root)
    code = []
    for c in data.get("code") or []:
        cid, src = str(c.get("id", "")), str(c.get("src", ""))
        rel, _, region = src.partition("#")
        path = root / rel
        if not rel.startswith("examples/") or not region or not path.is_file():
            raise ExperimentError(f"{where0}：code {cid} 的 src 必須是 examples/ 內的檔案與區域，收到 {src}")
        text = W.extract_region(W.read_text(path), region)
        if text is None:
            raise ExperimentError(f"{where0}：{rel} 中沒有 #region wiki:{region}")
        project = next((n for prefix, n in W.EVIDENCE_FOR_PREFIX if rel.startswith(prefix)), None)
        ev = evidence.get(project or "")
        compiled = bool(ev and ev.get("result") == "PASS" and (ev.get("inputs") or {}).get(rel) == W.sha256_file(path))
        lang = "cshtml" if rel.endswith(".cshtml") else "csharp"
        code.append({"id": cid, "label": str(c.get("label") or PurePosixPath(rel).name), "src": src, "file": rel,
                     "region": region, "lang": lang, "project": project, "compiled": compiled,
                     "lines": W._normalize_code(text)})
    if not code or len({c["id"] for c in code}) != len(code):
        raise ExperimentError(f"{where0}：code 至少一段，且 id 不可重複")

    view = str(data.get("view") or default_view(panels))
    if view not in VIEWS:
        raise ExperimentError(f"{where0}：view 只能是 {VIEWS}，收到 {view!r}")

    used_panels: set[str] = set()
    scenarios = []
    for sc in data.get("scenarios") or []:
        sid = str(sc.get("id", ""))
        if not EXPERIMENT_ID_RE.match(sid):
            raise ExperimentError(f"{where0}：scenario id 必須是 kebab-case，收到 {sid!r}")
        unknown = set(sc) - SCENARIO_KEYS
        if unknown:
            raise ExperimentError(f"{where0} 情境 {sid}：未知欄位 {sorted(unknown)}")
        binding = _binding_spec(sc.get("binding"), f"{where0} 情境 {sid}") if view == "binding" else None
        if sc.get("binding") is not None and view != "binding":
            raise ExperimentError(f"{where0} 情境 {sid}：只有 view: binding 的實驗可以寫 binding")
        state = {"frames": [], "statics": [], "objects": [], "console": [], "http": [], "sql": [], "entities": [],
                 "rows": None, "modelstate": None}
        snaps = []
        obj_count = 0
        stage = None
        for n, st in enumerate(sc.get("steps") or [], 1):
            where = f"{where0} 情境 {sid} 第 {n} 步"
            unknown = set(st) - STEP_KEYS
            if unknown:
                raise ExperimentError(f"{where}：未知欄位 {sorted(unknown)}")
            if not str(st.get("explain") or "").strip():
                raise ExperimentError(f"{where}：explain（這一步的白話說明）為必填")
            state = copy.deepcopy(state)
            changes: list[str] = []
            diff: list[dict] = []          # 這一步的「之前 → 之後」（建置時算好，瀏覽器只顯示）
            objects = {o["id"]: o for o in state["objects"]}
            for o in state["objects"]:
                o["changed"] = []
                o.pop("prev", None)
            for fr in state["frames"]:
                for v in fr["locals"]:
                    v.pop("changed", None)
                    v.pop("prev", None)
            for s_ in state["statics"]:
                s_.pop("changed", None)
                s_.pop("prev", None)
            for e in state["entities"]:
                e["changed_now"] = False
                e.pop("prev_state", None)
                e["prev_values"] = {}

            def shown(v: dict | None) -> str | None:
                if v is None:
                    return None
                if v.get("ref"):
                    o = objects.get(v["ref"])
                    return "指向 " + (o["label"] if o else v["ref"])
                return str(v.get("value"))

            if st.get("ret"):
                count = 1 if st["ret"] is True else st["ret"]
                if not isinstance(count, int) or count < 1 or count > len(state["frames"]):
                    raise ExperimentError(f"{where}：ret 必須是 true 或 1～{len(state['frames'])} 的整數（一次返回幾層）")
                for _ in range(count):
                    popped = state["frames"].pop()
                    changes.append(f"{popped['name']} 返回")
                    diff.append({"kind": "frame", "what": popped["name"], "before": "執行中", "after": "返回呼叫端"})
            if "call" in st:
                c = st["call"]
                if not isinstance(c, str) or not c:
                    raise ExperimentError(f"{where}：call 是被呼叫方法的顯示名稱")
                state["frames"].append({"name": c, "locals": []})
                changes.append(f"呼叫 {c}")
                diff.append({"kind": "frame", "what": c, "before": None, "after": "開始執行"})
            for oid, spec in (st.get("new") or {}).items():
                used_panels.add("heap")
                oid = str(oid)
                if oid in objects:
                    raise ExperimentError(f"{where}：物件 {oid} 已存在")
                obj_count += 1
                obj = {"id": oid, "type": str(spec.get("t", "")), "label": f'{spec.get("t", "")} #{obj_count}',
                       "fields": [], "changed": ["*new"]}
                if not obj["type"]:
                    raise ExperimentError(f"{where}：new 的物件需要型別 t")
                state["objects"].append(obj)
                objects[oid] = obj
                for fname, fv in (spec.get("fields") or {}).items():
                    obj["fields"].append({"name": str(fname), **_val(fv, f"{where} 欄位 {fname}", objects)})
                changes.append(f"建立物件 {obj['label']}")
                diff.append({"kind": "object", "what": obj["label"], "before": None, "after": "建立新物件"})
            for oid, fields in (st.get("set") or {}).items():
                used_panels.add("heap")
                obj = objects.get(str(oid))
                if not obj:
                    raise ExperimentError(f"{where}：set 的物件 {oid} 不存在")
                for fname, fv in fields.items():
                    val = _val(fv, f"{where} 欄位 {fname}", objects)
                    cur = next((f for f in obj["fields"] if f["name"] == str(fname)), None)
                    before = shown(cur)
                    if cur is None:
                        obj["fields"].append({"name": str(fname), **val})
                    else:
                        cur.clear()
                        cur.update({"name": str(fname), **val})
                    obj["changed"].append(str(fname))
                    obj.setdefault("prev", {})[str(fname)] = before
                    changes.append(f"{obj['label']}.{fname} 改變")
                    diff.append({"kind": "field", "what": f"{obj['label']}.{fname}", "before": before, "after": shown(val)})
            if "locals" in st or "drop" in st:
                used_panels.add("locals")
                if not state["frames"]:
                    raise ExperimentError(f"{where}：沒有方法框架（先用 call）就不能設定區域變數")
                top = state["frames"][-1]["locals"]
                for name, spec in (st.get("locals") or {}).items():
                    val = {"name": str(name), **_val(spec, f"{where} 變數 {name}", objects), "changed": True}
                    cur = next((i for i, v in enumerate(top) if v["name"] == str(name)), None)
                    before = shown(top[cur]) if cur is not None else None
                    val["prev"] = before
                    if cur is None:
                        top.append(val)
                    else:
                        top[cur] = val
                    changes.append(f"變數 {name} 改變")
                    diff.append({"kind": "local", "what": str(name), "before": before, "after": shown(val)})
                for name in st.get("drop") or []:
                    if not any(v["name"] == str(name) for v in top):
                        raise ExperimentError(f"{where}：drop 的變數 {name} 不存在")
                    gone = next(v for v in top if v["name"] == str(name))
                    diff.append({"kind": "local", "what": str(name), "before": shown(gone), "after": "（離開範圍）"})
                    top[:] = [v for v in top if v["name"] != str(name)]
            for name, spec in (st.get("statics") or {}).items():
                used_panels.add("locals")
                val = {"name": str(name), **_val(spec, f"{where} 靜態欄位 {name}", objects), "changed": True}
                cur = next((i for i, v in enumerate(state["statics"]) if v["name"] == str(name)), None)
                before = shown(state["statics"][cur]) if cur is not None else None
                val["prev"] = before
                if cur is None:
                    state["statics"].append(val)
                else:
                    state["statics"][cur] = val
                changes.append(f"靜態欄位 {name} 改變")
                diff.append({"kind": "static", "what": str(name), "before": before, "after": shown(val)})
            for line in ([st["out"]] if isinstance(st.get("out"), str) else st.get("out") or []):
                used_panels.add("console")
                state["console"].append(str(line))
                changes.append("主控台輸出一行")
                diff.append({"kind": "console", "what": "主控台輸出", "before": None, "after": str(line)})
            if "http" in st:
                used_panels.add("http")
                h = st["http"]
                if h.get("dir") not in ("request", "response") or not h.get("line"):
                    raise ExperimentError(f"{where}：http 需要 dir（request／response）與 line")
                state["http"].append({"dir": h["dir"], "line": str(h["line"]),
                                      "headers": [str(x) for x in h.get("headers") or []],
                                      "body": [str(x) for x in h.get("body") or []]})
                changes.append("瀏覽器送出請求" if h["dir"] == "request" else "伺服器送出回應")
                diff.append({"kind": "http", "what": "HTTP 請求" if h["dir"] == "request" else "HTTP 回應",
                             "before": None, "after": str(h["line"])})
            for q in ([st["sql"]] if isinstance(st.get("sql"), str) else st.get("sql") or []):
                used_panels.add("db")
                state["sql"].append(str(q))
                changes.append("送出 SQL")
                diff.append({"kind": "sql", "what": "送出 SQL", "before": None, "after": str(q).split("\n")[0].strip()})
            for key, spec in (st.get("entities") or {}).items():
                used_panels.add("db")
                key = str(key)
                cur = next((e for e in state["entities"] if e["key"] == key), None)
                if spec is None:
                    if cur is None:
                        raise ExperimentError(f"{where}：要移除的實體 {key} 不在追蹤清單")
                    state["entities"].remove(cur)
                    changes.append(f"{key} 不再被追蹤")
                    diff.append({"kind": "entity", "what": f"{key} 的追蹤", "before": cur["state"], "after": "（不再追蹤）"})
                    continue
                if spec.get("state") not in ENTITY_STATES:
                    raise ExperimentError(f"{where}：實體狀態必須是 {ENTITY_STATES}")
                ent = cur or {"key": key, "type": "", "values": {}, "modified": [], "db": None, "prev_values": {}}
                prev_state = cur["state"] if cur else None
                ent["type"] = str(spec.get("t", ent["type"]))
                ent["state"] = spec["state"]
                for k, v in (spec.get("values") or {}).items():
                    k, v = str(k), str(v)
                    if ent["values"].get(k) != v and cur is not None:
                        ent["prev_values"][k] = ent["values"].get(k)
                        diff.append({"kind": "value", "what": f"{key}.{k}（記憶體）", "before": ent["values"].get(k), "after": v})
                    ent["values"][k] = v
                ent["modified"] = [str(x) for x in spec.get("modified") or []]
                ent["changed_now"] = True
                # 資料庫中的值（由狀態推得，不另外撰寫）：載入時（新追蹤且 Unchanged）與 SaveChanges 後（Added／Modified → Unchanged）
                # 記憶體與資料庫一致；Added 在 SaveChanges 前，資料庫中沒有這一列。
                if cur is None:
                    ent["db"] = dict(ent["values"]) if ent["state"] == "Unchanged" else None
                elif ent["state"] == "Unchanged" and prev_state in ("Added", "Modified"):
                    ent["db"] = dict(ent["values"])
                elif ent["state"] == "Deleted":
                    pass
                if prev_state != ent["state"]:
                    ent["prev_state"] = prev_state or "Detached"
                    diff.append({"kind": "state", "what": f"{key} 的 Entity State", "before": prev_state or "（未追蹤）",
                                 "after": ent["state"]})
                if cur is None:
                    state["entities"].append(ent)
                changes.append(f"{key} 的狀態為 {spec['state']}")
            if "rows" in st:
                used_panels.add("db")
                r = st["rows"]
                state["rows"] = {"table": str(r.get("table")), "columns": [str(c) for c in r.get("columns") or []],
                                 "data": [[str(x) for x in row] for row in r.get("data") or []],
                                 "note": str(r.get("note") or "")}
                changes.append("資料表內容改變")
                diff.append({"kind": "rows", "what": f"資料表 {state['rows']['table']}", "before": None, "after": "內容改變"})
            if "modelstate" in st:
                used_panels.add("modelstate")
                ms = st["modelstate"]
                old = state["modelstate"]
                state["modelstate"] = None if ms is None else {
                    "valid": bool(ms.get("valid")),
                    "entries": [{"key": str(k), "value": str((v or {}).get("value", "")),
                                 "errors": [str(e) for e in (v or {}).get("errors") or []]}
                                for k, v in (ms.get("entries") or {}).items()]}
                changes.append("ModelState 改變")
                new_ms = state["modelstate"]
                if new_ms is not None:
                    old_entries = {e["key"]: e for e in (old or {}).get("entries", [])}
                    if old is None:
                        diff.append({"kind": "modelstate", "what": "ModelState", "before": None, "after": "開始記錄繫結結果"})
                    for e in new_ms["entries"]:
                        o = old_entries.get(e["key"])
                        if o != e:
                            after = (f'"{e["value"]}"' if e["value"] else "（空字串）") + ("；✖ " + "；".join(e["errors"]) if e["errors"] else "")
                            diff.append({"kind": "modelstate", "what": f'ModelState["{e["key"]}"]', "before": None if o is None else "已記錄",
                                         "after": after})
                    if old is not None and old["valid"] != new_ms["valid"]:
                        diff.append({"kind": "modelstate", "what": "ModelState.IsValid", "before": str(old["valid"]).lower(),
                                     "after": str(new_ms["valid"]).lower()})

            # MVC 資料流：這一步在哪個元件（未寫 stage 時沿用上一步）
            step_stage = st.get("stage", stage)
            if view == "flow":
                if step_stage not in STAGES:
                    raise ExperimentError(f"{where}：flow 檢視的每一步都需要 stage（{STAGES}；未寫時沿用上一步），收到 {step_stage!r}")
            elif "stage" in st or "carry" in st:
                raise ExperimentError(f"{where}：只有 view: flow 的實驗可以寫 stage／carry")
            last_http = st.get("http") or {}
            from_stage = "browser" if last_http.get("dir") == "request" else (stage or "browser")
            stage = step_stage
            phase = "response" if (last_http.get("dir") == "response" or step_stage == "view") else "request"

            # 參考完整性：移除後仍被參考的物件不可消失；refs 必須指向存在的物件
            refs = _referrers(state)
            for o in state["objects"]:
                o["referrers"] = refs.get(o["id"], [])
            if len(state["frames"]) >= 2:
                used_panels.add("stack")
            cid, line = _find_line(code, st, where)
            snap = {
                "n": n, "code": cid, "line": line, "explain": str(st["explain"]).strip(),
                "note": str(st.get("note") or "").strip(),
                "evidence": [str(x) for x in st.get("evidence") or []],
                "log": str(st.get("log") or ""),
                "changes": changes, "diff": diff,
                "frames": state["frames"], "statics": state["statics"], "objects": state["objects"],
                "console": state["console"], "http": state["http"], "sql": state["sql"], "entities": state["entities"],
                "rows": state["rows"], "modelstate": state["modelstate"],
            }
            if view == "flow":
                snap.update({"stage": step_stage, "from": from_stage, "phase": phase, "carry": str(st.get("carry") or "")})
            if binding is not None:
                snap["bind"] = _bind_state(binding, state, where)
            snaps.append(snap)
        if len(snaps) < 2:
            raise ExperimentError(f"{where0} 情境 {sid}：至少需要 2 步")
        scenarios.append({"id": sid, "title": str(sc.get("title") or sid), "summary": str(sc.get("summary") or ""),
                          "steps": snaps})
    if not scenarios or len({s["id"] for s in scenarios}) != len(scenarios):
        raise ExperimentError(f"{where0}：scenarios 至少一個，且 id 不可重複")
    unused = [p for p in panels if p not in used_panels]
    undeclared = sorted(used_panels - set(panels))
    if unused and check_panels:
        raise ExperimentError(f"{where0}：宣告了但沒有任何一步用到的面板 {unused}（只顯示需要的面板）")
    if undeclared:
        raise ExperimentError(f"{where0}：步驟用到未宣告的面板 {undeclared}")

    verification = verify(data, code, scenarios, root)
    return {
        "schema_version": SCHEMA_VERSION, "id": eid, "chapter": str(data["chapter"]), "order": int(data.get("order") or 0),
        "title": str(data["title"]), "summary": str(data["summary"]).strip(), "articles": articles,
        "panels": panels, "view": view, "sources": [str(s) for s in data.get("sources") or []],
        "notes": [str(x) for x in data.get("notes") or []],
        "code": [{k: v for k, v in c.items()} for c in code],
        "scenarios": scenarios, "verification": verification,
    }


def verify(data: dict, code: list[dict], scenarios: list[dict], root: Path) -> dict:
    ev = data.get("evidence") or {}
    checks = []
    # 1. 原始碼實際建置
    for c in code:
        checks.append({"kind": "compiled", "ok": c["compiled"],
                       "detail": f"{c['src']}：{'範例專案已建置並測試，檔案雜湊與證據相同' if c['compiled'] else '沒有對應的 PASS 建置證據，或檔案在驗證後變更'}"})
    # 2. 主控台輸出與實際執行一致
    out = ev.get("output")
    if out:
        expected = expected_section(root, str(out.get("file")), str(out.get("section")))
        for sc in scenarios:
            got = sc["steps"][-1]["console"]
            norm = [DATE_RE.sub("<DATE>", x) for x in got]
            ok = expected is not None and norm == expected
            checks.append({"kind": "output", "ok": ok,
                           "detail": f"情境 {sc['id']} 的最後輸出 {'與' if ok else '不同於'} {out.get('file')}（{out.get('section')}）"
                                     + ("" if ok else f"：預期 {expected!r}，實驗為 {norm!r}")})
    # 3. 步驟依序出現在實際執行紀錄
    logs = ev.get("logs") or {}
    for sc in scenarios:
        rel = logs.get(sc["id"])
        marks = [(s["n"], s["log"]) for s in sc["steps"] if s["log"]]
        if not rel:
            if marks:
                checks.append({"kind": "log", "ok": False, "detail": f"情境 {sc['id']} 有 log 標記，但 evidence.logs 沒有指定紀錄檔"})
            continue
        p = root / str(rel)
        text = W.read_text(p).replace("\r\n", "\n") if p.exists() else ""
        pos, ok, miss = 0, bool(text) and bool(marks), None
        for n, needle in marks:
            i = text.find(needle, pos)
            if i < 0:
                ok, miss = False, (n, needle)
                break
            pos = i + len(needle)
        checks.append({"kind": "log", "ok": ok,
                       "detail": f"情境 {sc['id']}：{len(marks)} 個步驟依序出現在 {rel}" if ok else
                       f"情境 {sc['id']}：{rel} " + (f"找不到第 {miss[0]} 步的「{miss[1]}」（或順序不符）" if miss else "不存在或沒有標記")})
    # 4. 測試編號通過
    for project, ids in (ev.get("checks") or {}).items():
        passed = passed_tests(root, str(project))
        for tid in ids:
            tid = str(tid)
            ok = bool(TEST_ID_RE.match(tid)) and tid in passed
            checks.append({"kind": "test", "ok": ok, "detail": f"{tid}（{project}）{'PASS' if ok else '在證據紀錄中不是 PASS'}"})
    # 每一步引用的測試編號也必須通過
    known = set().union(*(passed_tests(root, p) for p in ("oop", "mvc5")))
    for sc in scenarios:
        for s in sc["steps"]:
            for tid in s["evidence"]:
                if tid not in known:
                    checks.append({"kind": "test", "ok": False, "detail": f"情境 {sc['id']} 第 {s['n']} 步引用的 {tid} 不是 PASS"})
    has_runtime = any(c["kind"] in ("output", "log", "test") for c in checks)
    status = "verified" if checks and has_runtime and all(c["ok"] for c in checks) else "unverified"
    return {"status": status, "checks": checks}


def load_experiments(paths: W.Paths) -> tuple[list[dict], list[tuple[str, str]]]:
    """回傳 (編譯成功的實驗, [(檔案, 錯誤)])，依 order、id 排序。"""
    out, errors = [], []
    for p, data in load_raw(paths):
        rel = p.relative_to(paths.root).as_posix()
        try:
            out.append(compile_experiment(data, paths.root, rel))
        except ExperimentError as exc:
            errors.append((rel, str(exc)))
    out.sort(key=lambda e: (e["order"], e["id"]))
    return out, errors


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    paths = W.Paths(Path(__file__).resolve().parent.parent)
    exps, errors = load_experiments(paths)
    if "--json" in (argv or sys.argv[1:]):
        print(json.dumps({"experiments": exps, "errors": errors}, ensure_ascii=False, indent=1))
        return 1 if errors else 0
    for e in exps:
        steps = sum(len(s["steps"]) for s in e["scenarios"])
        print(f"{e['verification']['status']:<10} {e['id']:<18} 情境 {len(e['scenarios'])}、步驟 {steps:>2}、面板 {','.join(e['panels'])}")
        for c in e["verification"]["checks"]:
            if not c["ok"]:
                print(f"    ✖ {c['detail']}")
    for f, msg in errors:
        print(f"ERROR {f}: {msg}")
    return 1 if errors or any(e["verification"]["status"] != "verified" for e in exps) else 0


if __name__ == "__main__":
    raise SystemExit(main())
