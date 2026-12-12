"""實際建置並執行 examples/ 中的範例，保存命令、輸出與結束碼作為驗證證據。

用法（在專案根目錄，Windows + Visual Studio 2022）：
    .venv\\Scripts\\python scripts\\verify_examples.py oop
    .venv\\Scripts\\python scripts\\verify_examples.py mvc5          # 需要 IIS Express 與 LocalDB
    .venv\\Scripts\\python scripts\\verify_examples.py all

證據寫入 reports/evidence/<name>-latest.log 與 <name>-latest.json。
本腳本只呼叫既有工具（MSBuild、csc、IIS Express、sqlcmd），不安裝任何系統元件。
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "reports" / "evidence"
VS = Path(r"C:\Program Files\Microsoft Visual Studio\2022\Community")
MSBUILD = VS / "MSBuild" / "Current" / "Bin" / "MSBuild.exe"
CSC = VS / "MSBuild" / "Current" / "Bin" / "Roslyn" / "csc.exe"
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
INPUT_SUFFIXES = {".cs", ".cshtml", ".js", ".css", ".config", ".csproj", ".sln", ".asax", ".py", ".txt"}


def hash_inputs(base: Path) -> dict[str, str]:
    """記錄本次驗證的輸入檔雜湊；validate 以此判斷 Wiki 區塊引用的範例檔是否「驗證後未再變更」。"""
    out = {}
    for p in sorted(base.rglob("*")):
        parts = set(p.relative_to(base).parts)
        if p.is_file() and p.suffix.lower() in INPUT_SUFFIXES and not parts & {"bin", "obj", "packages", ".vs", "__pycache__", "App_Data"}:
            out[p.relative_to(ROOT).as_posix()] = "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def scrub(text: str) -> str:
    """證據檔不保存本機使用者路徑（隱私）：專案根目錄 → <ROOT>，使用者家目錄 → <HOME>。"""
    for real, alias in ((str(ROOT), "<ROOT>"), (str(Path.home()), "<HOME>")):
        for variant in {real, real.replace("\\", "/"), real.lower(), real.upper()}:
            text = text.replace(variant, alias)
    return text


class Log:
    def __init__(self, name: str):
        self.name = name
        self.lines: list[str] = []
        self.steps: list[dict] = []
        self.started = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        self.inputs: dict[str, str] = {}

    def run(self, step: str, cmd: list[str], cwd: Path | None = None, expect_zero: bool = True,
            timeout: int = 900, env: dict | None = None) -> subprocess.CompletedProcess:
        shown = " ".join(f'"{c}"' if " " in c else c for c in cmd)
        self.lines.append(f"\n$ {shown}" + (f"   (cwd={cwd})" if cwd else ""))
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout, env=env)
        out = (proc.stdout or b"").decode("utf-8", "replace") + (proc.stderr or b"").decode("utf-8", "replace")
        self.lines.append(out.rstrip())
        self.lines.append(f"[exit code {proc.returncode}]")
        ok = (proc.returncode == 0) if expect_zero else (proc.returncode != 0)
        self.steps.append({"step": step, "command": shown, "exit_code": proc.returncode, "ok": ok})
        proc.text = out  # type: ignore[attr-defined]
        return proc

    def note(self, step: str, ok: bool, detail: str):
        self.lines.append(f"\n# {step}: {'OK' if ok else 'FAIL'} — {detail}")
        self.steps.append({"step": step, "ok": ok, "detail": detail})

    def save(self) -> bool:
        EVIDENCE.mkdir(parents=True, exist_ok=True)
        ok = all(s["ok"] for s in self.steps)
        header = [f"# 範例驗證證據：{self.name}", f"# 開始：{self.started}",
                  f"# 結束：{dt.datetime.now().astimezone().isoformat(timespec='seconds')}",
                  f"# 結果：{'PASS' if ok else 'FAIL'}（{sum(s['ok'] for s in self.steps)}/{len(self.steps)} 步驟成功）"]
        (EVIDENCE / f"{self.name}-latest.log").write_text(scrub("\n".join(header + self.lines)) + "\n", encoding="utf-8")
        steps = [{k: scrub(v) if isinstance(v, str) else v for k, v in s.items()} for s in self.steps]
        (EVIDENCE / f"{self.name}-latest.json").write_text(json.dumps(
            {"name": self.name, "started": self.started, "result": "PASS" if ok else "FAIL", "steps": steps,
             "inputs": self.inputs},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{self.name}: {'PASS' if ok else 'FAIL'} → {EVIDENCE / (self.name + '-latest.log')}")
        for s in self.steps:
            print(f"  [{'OK' if s['ok'] else 'FAIL'}] {s['step']}")
        return ok


def tool_versions(log: Log):
    log.run("MSBuild 版本", [str(MSBUILD), "-version", "-nologo"])
    log.run("C# 編譯器版本", [str(CSC), "-version"])


# ---------------------------------------------------------------- OOP
def verify_oop() -> bool:
    log = Log("oop")
    base = ROOT / "examples" / "oop"
    log.inputs = hash_inputs(base)
    proj = base / "Architect.Oop" / "Architect.Oop.csproj"
    exe = base / "Architect.Oop" / "bin" / "Release" / "Architect.Oop.exe"
    tool_versions(log)
    log.run("建置 Architect.Oop（Release, LangVersion 7.3, net48）",
            [str(MSBUILD), str(proj), "/t:Rebuild", "/p:Configuration=Release", "/nologo", "/v:minimal"])
    if not exe.exists():
        log.note("執行", False, "找不到建置產物")
        return log.save()

    run = log.run("執行全部範例", [str(exe)])
    actual = DATE_RE.sub("<DATE>", run.text.replace("\r\n", "\n")).strip()  # type: ignore[attr-defined]
    expected = (base / "expected-output.txt").read_text(encoding="utf-8").replace("\r\n", "\n").strip()
    log.note("輸出與 expected-output.txt 一致（日期正規化為 <DATE>）", actual == expected,
             "一致" if actual == expected else "不一致；請比對上方輸出")
    log.run("行為斷言（--check）", [str(exe), "--check"])

    # 預期無法編譯的練習：與範例原始碼放在同一次編譯（同一個組件，就像同一個專案中的程式），確認出現指定的錯誤碼。
    # 若檔案另有 `// expect-cross-assembly:`，再以「參考已建置組件」的方式編譯一次：private 成員不會從中繼資料匯入，錯誤碼不同。
    sources = [str(p) for p in sorted((base / "Architect.Oop").rglob("*.cs")) if "obj" not in p.parts]
    for src in sorted((base / "compile-fail").glob("*.cs")):
        want = re.search(r"//\s*expect:\s*(.+)", src.read_text(encoding="utf-8")).group(1)
        codes = [c.strip() for c in want.split(",")]
        with tempfile.TemporaryDirectory() as tmp:
            proc = log.run(f"預期編譯失敗：{src.name}（{want}）",
                           [str(CSC), "/nologo", "/langversion:7.3", "/target:library",
                            f"/out:{Path(tmp) / 'x.dll'}", str(src), *sources], expect_zero=False)
        missing = [c for c in codes if c not in proc.text]  # type: ignore[attr-defined]
        log.note(f"錯誤碼檢查：{src.name}", not missing, "全部出現" if not missing else f"缺少 {missing}")
        cross = re.search(r"//\s*expect-cross-assembly:\s*(.+)", src.read_text(encoding="utf-8"))
        if cross:
            # 呼叫端在另一個組件：參考已建置的 Architect.Oop.exe，而不是一起編譯
            xcodes = [c.strip() for c in cross.group(1).split(",")]
            with tempfile.TemporaryDirectory() as tmp:
                proc = log.run(f"預期編譯失敗（跨組件）：{src.name}（{cross.group(1).strip()}）",
                               [str(CSC), "/nologo", "/langversion:7.3", "/target:library",
                                f"/out:{Path(tmp) / 'x.dll'}", f"/r:{exe}", str(src)], expect_zero=False)
            missing = [c for c in xcodes if c not in proc.text]  # type: ignore[attr-defined]
            log.note(f"錯誤碼檢查（跨組件）：{src.name}", not missing, "全部出現" if not missing else f"缺少 {missing}")
    return log.save()


# ---------------------------------------------------------------- MVC 5
def verify_mvc5() -> bool:
    sys.path.insert(0, str(ROOT / "examples" / "mvc5" / "tools"))
    import mvc5_verify  # noqa: E402  (examples/mvc5/tools/mvc5_verify.py)
    log = Log("mvc5")
    log.inputs = hash_inputs(ROOT / "examples" / "mvc5")
    tool_versions(log)
    return mvc5_verify.run(log, ROOT, MSBUILD)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", choices=["oop", "mvc5", "all"])
    args = ap.parse_args(argv)
    if not MSBUILD.exists():
        print(f"找不到 MSBuild：{MSBUILD}（需要 Visual Studio 2022）")
        return 2
    ok = True
    if args.target in ("oop", "all"):
        ok &= verify_oop()
    if args.target in ("mvc5", "all"):
        ok &= verify_mvc5()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
