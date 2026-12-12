"""Phase 4.1／4.2：把 before/ 與 after/ 的同名截圖並排，輸出到 reports/evidence/<phase>/compare/（只用 Playwright，不需影像函式庫）。

用法：python scripts/site_compare.py [phase4.2] [修改前標籤] [修改後標籤]
"""
from __future__ import annotations

import html
import os
import sys
from pathlib import Path

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
ROOT = Path(__file__).resolve().parent.parent
PHASE = sys.argv[1] if len(sys.argv) > 1 else "phase4.2"
BEFORE = sys.argv[2] if len(sys.argv) > 2 else "V2"
AFTER = sys.argv[3] if len(sys.argv) > 3 else "V2.1"
BASE = ROOT / "reports" / "evidence" / PHASE


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    from playwright.sync_api import sync_playwright
    out = BASE / "compare"
    out.mkdir(parents=True, exist_ok=True)
    names = sorted(p.name for p in (BASE / "before").glob("0*.png") if (BASE / "after" / p.name).exists())
    tmp = out / "_compare.html"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1600, "height": 900})
        for n in names:
            doc = f"""<!DOCTYPE html><meta charset="utf-8"><style>
body{{margin:0;background:#1b1f27;font:600 20px "Segoe UI","Microsoft JhengHei",sans-serif;color:#edf1f7}}
.g{{display:grid;grid-template-columns:1fr 1fr;gap:24px;padding:24px}}h2{{margin:0 0 12px;font-size:20px}}
img{{width:100%;display:block;border:1px solid #3a4352}}</style>
<div class="g"><div><h2>修改前（{BEFORE}）· {html.escape(n)}</h2><img src="../before/{n}"></div>
<div><h2>修改後（{AFTER}）· {html.escape(n)}</h2><img src="../after/{n}"></div></div>"""
            tmp.write_text(doc, encoding="utf-8")
            pg.goto(tmp.as_uri())
            pg.wait_for_load_state("load")
            pg.screenshot(path=str(out / n), full_page=True)
            print(f"  compare/{n}")
        b.close()
    tmp.unlink()
    print(f"{len(names)} 張 → reports/evidence/{PHASE}/compare/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
