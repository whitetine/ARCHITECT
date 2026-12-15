"""Phase 5.5R／5.7R：Visual Debugger 與 Knowledge Graph 的修改前後對照截圖與 UX 量測。

用法：
    python scripts/ux_capture.py --out reports/evidence/phase5.5r/before [--site build/preview]

對同一組畫面（桌面／手機 × 淺色／深色）輸出：
- 截圖：只截第一個畫面（讀者剛進入時看到的範圍），另外輸出一張操作到中段的畫面。
- metrics.json：可量測的事實，例如控制列與步驟說明是否在第一個畫面內、可見的面板數、
  圖譜中互相重疊的節點名稱數、預設顯示的關聯數。UX Audit 報告引用這些數字，而不只憑印象。
截圖只留在本機（reports/evidence/*/ 已列入 .gitignore，決策 R1-D4）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import site_browser_test as T  # noqa: E402

MODES = {"desktop-light": ((1440, 900), "light"), "desktop-dark": ((1440, 900), "dark"),
         "mobile-light": ((390, 844), "light"), "mobile-dark": ((390, 844), "dark")}
# (實驗, 情境索引, 前進幾步)：選擇最能看出「理解程度」的那一步
VD_TARGETS = [("object-reference", 0, 8), ("request-flow", 1, 2), ("model-binding", 0, 3), ("change-tracking", 0, 4)]

VD_METRICS_JS = r"""
() => {
  const vh = innerHeight, vw = innerWidth;
  const box = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect();
    return {top: Math.round(r.top + scrollY), bottom: Math.round(r.bottom + scrollY), h: Math.round(r.height), visible: r.height > 0}; };
  const q = s => [...document.querySelectorAll(s)];
  const textAbove = q('main *').filter(e => e.children.length === 0 && e.textContent.trim() && e.getBoundingClientRect().top < vh
      && e.getBoundingClientRect().height > 0 && getComputedStyle(e).visibility !== 'hidden').reduce((n, e) => n + e.textContent.trim().length, 0);
  return {
    viewport: [vw, vh], pageHeight: document.documentElement.scrollHeight,
    toolbar: box('.vd-toolbar, .vd-controls'), explain: box('.vd-explain, .vd-story'), code: box('.vd-source'),
    panels: q('.vd-panel, .vd-view').filter(e => e.offsetParent).length,
    detailsBlocks: q('main details').length,
    headerHeight: (box('.vd-head') || {}).h,
    textCharsInFirstScreen: textAbove,
    buttonsInMain: q('main button').filter(b => b.offsetParent).length,
  };
}
"""

KG_METRICS_JS = r"""
() => {
  const q = s => [...document.querySelectorAll(s)];
  const vis = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0.05; };
  const svg = document.querySelector('.kg-svg'); const sr = svg.getBoundingClientRect();
  const labels = q('.kg-label').filter(vis).map(e => e.getBoundingClientRect())
      .filter(r => r.right > sr.left && r.left < sr.right && r.bottom > sr.top && r.top < sr.bottom);
  let overlaps = 0;
  for (let i = 0; i < labels.length; i++) for (let j = i + 1; j < labels.length; j++) {
    const a = labels[i], b = labels[j];
    if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) overlaps++;
  }
  // 名稱壓在其他節點圖形上（不含自己的節點）
  const shapes = q('.kg-shape').filter(vis).map(e => [e.closest('.kg-node, [data-node]'), e.getBoundingClientRect()]);
  let onShapes = 0;
  q('.kg-label').filter(vis).forEach(l => { const a = l.getBoundingClientRect(), own = l.closest('.kg-node, [data-node]');
    if (shapes.some(([g, b]) => g !== own && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom)) onShapes++; });
  // 可見但透明度偏低的文字（祖先的 opacity 相乘）：對比檢查容易漏掉
  const effOp = e => { let o = 1; for (let x = e; x && x.nodeType === 1; x = x.parentElement || x.parentNode) o *= +getComputedStyle(x).opacity; return o; };
  const faint = q('.kg-label').filter(vis).filter(l => { const r = l.getBoundingClientRect();
    return r.right > sr.left && r.left < sr.right && r.bottom > sr.top && r.top < sr.bottom && effOp(l) < 0.6; }).length;
  const edges = q('.kg-edge').filter(e => !e.hasAttribute('data-hidden') && getComputedStyle(e).display !== 'none');
  const strong = edges.filter(e => +getComputedStyle(e).opacity >= 0.5 || e.classList.contains('is-active'));
  const nodes = q('.kg-node').filter(e => !e.hasAttribute('data-hidden') && getComputedStyle(e).display !== 'none');
  const controls = q('#kg button, #kg input, #kg summary, #kg select').filter(vis).length;
  return {
    viewport: [innerWidth, innerHeight], canvas: [Math.round(sr.width), Math.round(sr.height)],
    canvasTop: Math.round(sr.top + scrollY),
    nodesShown: nodes.length, edgesShown: edges.length, edgesProminent: strong.length,
    labelsVisible: labels.length, labelOverlapPairs: overlaps, labelsOnOtherShapes: onShapes, faintLabels: faint,
    controlsVisible: controls, zoom: document.getElementById('kg').getAttribute('data-zoom'),
    mode: document.getElementById('kg').getAttribute('data-view') || 'single',
  };
}
"""


def capture(site: Path, out: Path) -> dict:
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True)
    srv, base, _ = T.serve(site)
    metrics: dict = {"vd": {}, "kg": {}}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for mode, (vp, scheme) in MODES.items():
                for eid, sc, n in VD_TARGETS:
                    ctx, pg = T.new_page(browser, base, vp, scheme)
                    pg.goto(base + f"lab/{eid}.html")
                    pg.wait_for_selector("#vd.is-ready")
                    m0 = pg.evaluate(VD_METRICS_JS)
                    pg.screenshot(path=str(out / f"vd-{eid}-{mode}-first.png"))
                    if sc:
                        pg.locator("[data-scenario]").nth(sc).click()
                    for _ in range(n):
                        pg.locator("[data-act=next]").first.click()
                    pg.wait_for_timeout(450)
                    # 中段畫面：把步驟說明捲到畫面上方附近，模擬讀者正在看的位置
                    pg.evaluate("() => { const e = document.querySelector('.vd-toolbar, .vd-controls'); if (e) window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top + scrollY - 70)); }")
                    pg.wait_for_timeout(150)
                    pg.screenshot(path=str(out / f"vd-{eid}-{mode}-step.png"))
                    metrics["vd"][f"{eid}/{mode}"] = {"first": m0, "errors": pg._errors[:3]}
                    ctx.close()
                ctx, pg = T.new_page(browser, base, vp, scheme)
                pg.goto(base + "graph.html")
                pg.wait_for_selector("#kg.is-ready")
                pg.wait_for_timeout(300)
                first = pg.evaluate(KG_METRICS_JS)
                pg.screenshot(path=str(out / f"kg-{mode}-first.png"))
                pg.locator("#kg-search").fill("Model Binding")
                pg.wait_for_timeout(200)
                pg.locator("[data-kg-results] [data-kg-select]").first.click()
                pg.wait_for_timeout(700)
                sel = pg.evaluate(KG_METRICS_JS)
                pg.evaluate("() => { const e = document.getElementById('kg'); window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 60); }")
                pg.wait_for_timeout(150)
                pg.screenshot(path=str(out / f"kg-{mode}-selected.png"))
                metrics["kg"][mode] = {"first": first, "selected": sel, "errors": pg._errors[:3]}
                ctx.close()
            browser.close()
    finally:
        srv.shutdown()
    (out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding="utf-8")
    return metrics


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--site", default="build/preview")
    a = ap.parse_args(argv)
    m = capture(ROOT / a.site, ROOT / a.out)
    print(json.dumps(m, ensure_ascii=False, indent=1)[:6000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
