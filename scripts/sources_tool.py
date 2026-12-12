"""來源工具：計算 raw 檔雜湊、以冪等方式寫入吸收紀錄、列出來源狀態。

用法：
    python scripts/sources_tool.py hash raw/S02-01.html
    python scripts/sources_tool.py record-absorb S02-01 --articles O01,O02 --date 2026-12-07
    python scripts/sources_tool.py status

規則（AGENTS.md §8）：
- _absorb_log.json 只能由此工具寫入，agent 不得手動編輯。
- 以 (source_id, content_hash) 判斷是否已吸收；重跑不會新增重複紀錄。
- 只有 verified 或 absorbed（同雜湊）的來源可以記錄吸收；成功後 registry 狀態改為 absorbed。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib as W  # noqa: E402


class SourceToolError(Exception):
    pass


def record_absorb(root: Path, source_id: str, articles: list[str], date: str, notes: str = "") -> bool:
    """回傳 True 表示新增紀錄；False 表示已存在（冪等）。"""
    if not W.DATE_RE.match(date):
        raise SourceToolError("date 需為 YYYY-MM-DD")
    paths = W.Paths(root)
    registry = W.load_registry(paths)
    src = next((s for s in registry["sources"] if s.get("source_id") == source_id), None)
    if src is None:
        raise SourceToolError(f"來源未登錄：{source_id}")
    if src.get("status") not in ("verified", "absorbed"):
        raise SourceToolError(f"{source_id} 狀態為 {src.get('status')}，只有 verified 來源可以吸收")
    h = src.get("content_hash")
    if not h:
        raise SourceToolError(f"{source_id} 沒有 content_hash")
    known_articles = {a.id for a in W.collect_articles(paths) if not a.parse_error}
    missing = [a for a in articles if a not in known_articles]
    if missing:
        raise SourceToolError(f"文章不存在：{', '.join(missing)}")
    log = W.load_absorb_log(paths)
    if any(e.get("source_id") == source_id and e.get("content_hash") == h for e in log["entries"]):
        return False
    log["entries"].append({
        "source_id": source_id,
        "content_hash": h,
        "absorbed_at": date,
        "articles": sorted(set(articles)),
        "notes": notes,
    })
    log["entries"].sort(key=lambda e: (e["source_id"], e["content_hash"]))
    paths.absorb_log.write_text(W.dump_json(log), encoding="utf-8", newline="\n")
    src["status"] = "absorbed"
    paths.registry.write_text(W.dump_json(registry), encoding="utf-8", newline="\n")
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ARCHITECT 來源工具")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_hash = sub.add_parser("hash", help="計算檔案的 sha256")
    p_hash.add_argument("path", type=Path)
    p_abs = sub.add_parser("record-absorb", help="記錄來源已吸收（冪等）")
    p_abs.add_argument("source_id")
    p_abs.add_argument("--articles", required=True, help="逗號分隔的文章 ID")
    p_abs.add_argument("--date", required=True)
    p_abs.add_argument("--notes", default="")
    sub.add_parser("status", help="列出來源狀態統計")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    root = args.root.resolve()
    try:
        if args.cmd == "hash":
            print(W.sha256_file(args.path))
        elif args.cmd == "record-absorb":
            added = record_absorb(root, args.source_id, [a.strip() for a in args.articles.split(",") if a.strip()],
                                  args.date, args.notes)
            print("已新增吸收紀錄" if added else "已存在相同雜湊的紀錄，未變更")
        elif args.cmd == "status":
            registry = W.load_registry(W.Paths(root))
            c = W.source_counts(registry)
            print(f"總計 {c['total']} 筆")
            for role, counts in sorted(c["by_role"].items()):
                print(f"  {role:<12} " + "  ".join(f"{k}={v}" for k, v in counts.items()))
            for s in registry["sources"]:
                print(f"  {s['source_id']:<7} {s['status']:<9} {s.get('title') or '（標題未核對）'}")
    except SourceToolError as exc:
        print(f"ERROR: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
