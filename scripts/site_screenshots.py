"""Phase 4.1／4.2：拍攝設計前後比較截圖（固定 8 個畫面，加上每輪檢查用的補充畫面）。

用法：
    python scripts/site_screenshots.py before          # 寫入 reports/evidence/<phase>/before/（--phase 預設 phase4.2）
    python scripts/site_screenshots.py after           # 寫入 reports/evidence/<phase>/after/
    python scripts/site_screenshots.py round2 --extra  # 任意標籤；--extra 另拍平板、淺色文章等補充畫面

網站以 /architect/ 子路徑提供（同 site_browser_test.py），來源為 build/preview。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from site_browser_test import serve  # noqa: E402

DESKTOP, TABLET, MOBILE = (1440, 900), (768, 1024), (390, 844)

# (檔名, 頁面, 視窗, 色彩, 模式) 模式：full＝整頁、view＝第一屏、code＝捲到第一個有行號的程式碼區塊
REQUIRED = [
    ("01-home-full-dark", "index.html", DESKTOP, "dark", "full"),
    ("02-learn-dark", "learn.html", DESKTOP, "dark", "full"),
    ("03-M04-article-dark", "lessons/M04.html", DESKTOP, "dark", "view"),
    ("04-code-block-dark", "lessons/M04.html", DESKTOP, "dark", "code"),
    ("05-explore-dark", "explore.html", DESKTOP, "dark", "view"),
    ("06-mobile-home-dark", "index.html", MOBILE, "dark", "full"),
    ("07-mobile-article-dark", "lessons/M04.html", MOBILE, "dark", "view"),
    ("08-home-full-light", "index.html", DESKTOP, "light", "full"),
]
EXTRA = [
    ("x-M04-article-light", "lessons/M04.html", DESKTOP, "light", "view"),
    ("x-code-block-light", "lessons/M04.html", DESKTOP, "light", "code"),
    ("x-learn-light", "learn.html", DESKTOP, "light", "full"),
    ("x-tablet-home-light", "index.html", TABLET, "light", "full"),
    ("x-tablet-article-dark", "lessons/M04.html", TABLET, "dark", "view"),
    ("x-explore-light", "explore.html", DESKTOP, "light", "view"),
    ("x-sources-dark", "sources.html", DESKTOP, "dark", "view"),
    ("x-lab-dark", "lab.html", DESKTOP, "dark", "full"),
    ("x-search-dark", "search.html?q=Model%20Binding", DESKTOP, "dark", "view"),
    ("x-M04-article-mid-dark", "lessons/M04.html", DESKTOP, "dark", "mid"),
    ("x-mobile-learn-light", "learn.html", MOBILE, "light", "full"),
]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("label")
    ap.add_argument("--extra", action="store_true")
    ap.add_argument("--only", help="只拍檔名包含此字串的畫面")
    ap.add_argument("--phase", default="phase4.2", help="輸出資料夾 reports/evidence/<phase>/")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from playwright.sync_api import sync_playwright
    out = ROOT / "reports" / "evidence" / args.phase / args.label
    out.mkdir(parents=True, exist_ok=True)
    srv, base, _ = serve(ROOT / "build" / "preview")
    shots = REQUIRED + (EXTRA if args.extra else [])
    if args.only:
        shots = [s for s in shots if args.only in s[0]]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for name, path, vp, scheme, mode in shots:
                ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme=scheme)
                pg = ctx.new_page()
                pg.goto(base + path)
                pg.wait_for_timeout(250)
                if mode == "code":
                    pg.locator("figure.code.has-lines").first.scroll_into_view_if_needed()
                    pg.evaluate("window.scrollBy(0,-120)")
                    pg.wait_for_timeout(150)
                elif mode == "mid":
                    pg.evaluate("window.scrollTo(0, document.body.scrollHeight*0.55)")
                    pg.wait_for_timeout(150)
                pg.screenshot(path=str(out / f"{name}.png"), full_page=(mode == "full"))
                print(f"  {name}.png")
                ctx.close()
            browser.close()
    finally:
        srv.shutdown()
    print(f"{len(shots)} 張 → reports/evidence/{args.phase}/{args.label}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
