"""測試共用工具：建立 fixture 專案的暫存副本，避免測試修改真實 wiki/ 或 docs/。"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "project"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import wikilib as W  # noqa: E402


class FixtureProject:
    """with FixtureProject() as root: ... 取得可寫入的 fixture 專案根目錄。"""

    def __enter__(self) -> Path:
        self._tmp = tempfile.TemporaryDirectory(prefix="architect-test-")
        root = Path(self._tmp.name) / "project"
        shutil.copytree(FIXTURE, root)
        shutil.copytree(REPO / "templates", root / "templates")
        shutil.copyfile(REPO / ".gitignore", root / ".gitignore")
        return root

    def __exit__(self, *exc) -> None:
        self._tmp.cleanup()


def edit_json(path: Path, mutate) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def replace_in(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def codes(issues, level: str = "error") -> set[str]:
    return {i.code for i in issues if i.level == level}
