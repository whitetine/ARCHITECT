"""Phase 4.2：最小字級稽核（Playwright 實際渲染尺寸），輸出 reports/evidence/<phase>/font-audit-<label>.{json,md}（用法：site_font_audit.py <標籤> [phase，預設 phase4.2]）。

用法：python scripts/site_font_audit.py before|after
檢查方式與 site_browser_test.py ST-23 相同（FONT_JS）：可見文字的 computed font-size 乘上祖先 CSS transform／zoom，
SVG 文字再乘上 getScreenCTM() 縮放；另含 ::before/::after 生成文字、表單控制項、展開的 details 與手機抽屜。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from site_browser_test import FONT_PAGES, FONT_VIEWPORTS, font_audit, serve  # noqa: E402


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = argv or sys.argv[1:] or ["latest"]
    label = args[0]
    phase = args[1] if len(args) > 1 else "phase4.2"   # 選填：輸出資料夾 reports/evidence/<phase>/
    from playwright.sync_api import sync_playwright
    out = ROOT / "reports" / "evidence" / phase
    out.mkdir(parents=True, exist_ok=True)
    srv, base, _ = serve(ROOT / "build" / "preview")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            rows, bad = font_audit(b, base)
            b.close()
    finally:
        srv.shutdown()
    n = sum(r["checked"] for r in rows)
    mn = min(r["min_px"] for r in rows if r["min_px"] is not None)
    res = {"label": label, "pages": FONT_PAGES, "viewports": FONT_VIEWPORTS, "schemes": ["light", "dark"],
           "checked": n, "min_px": mn, "under10_count": len(bad), "under10": bad,
           "under12_count": sum(r["under12"] for r in rows), "rows": rows}
    (out / f"font-audit-{label}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = [f"# 最小字級稽核（{label}）", "", f"- 檢查元素（含重複出現於各組合）：{n}", f"- 最小實際字級：{mn}px",
          f"- 小於 10px：{len(bad)}", f"- 小於 12px：{res['under12_count']}", "",
          "| 視窗 | 色彩 | 頁面 | 元素 | 最小 px | <12px | 最小的幾個 |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        sm = "；".join(f"{x['tag']}.{x['cls'].split(' ')[0]}「{x['text'][:12]}」{round(x['px'], 1)}" for x in r["smallest"][:3])
        md.append(f"| {r['viewport']} | {r['scheme']} | {r['page']} | {r['checked']} | {r['min_px']} | {r['under12']} | {sm.replace('|', '／')} |")
    if bad:
        md += ["", "## 小於 10px 的元素", ""] + [f"- {b}" for b in bad]
    (out / f"font-audit-{label}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"checked={n} min={mn}px under10={len(bad)} under12={res['under12_count']}")
    for x in bad[:40]:
        print("  ", x)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
