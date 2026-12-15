"""全站 UI 截圖與排版量測（Compact Editorial 改版前後對照用；只讀取本機建置的網站）。

用法：python scripts/ui_capture.py --out reports/evidence/compact/before [--site build/preview]

每頁 × 桌面（1440×900）／手機（390×844）× 淺色／深色：
- <page>-<mode>.png：第一屏；<page>-<mode>-full.png：整頁（只在淺色，避免檔案過多）
- metrics.json：整頁高度、主要內容寬度、正文字級、各區塊間距，以及「空白帶」：
  頁面中連續超過 96px 沒有任何可見內容（文字、圖片、SVG、表單元件、有邊框或背景的元件）的垂直區段。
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

PAGES = {
    "home": "index.html",
    "learn": "learn.html",
    "explore": "explore.html",
    "lesson": "lessons/M04.html",
    "lab": "lab.html",
    "vd": "lab/request-flow.html",
    "kg": "graph.html",
    "sources": "sources.html",
    "search": "search.html?q=Model",
}
MODES = {"desktop-light": ((1440, 900), "light"), "desktop-dark": ((1440, 900), "dark"),
         "mobile-light": ((390, 844), "light"), "mobile-dark": ((390, 844), "dark")}

METRICS_JS = r"""
() => {
  const vis = e => { const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return false;
    const s = getComputedStyle(e); return s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
  const bands = [];
  for (const e of document.querySelectorAll('body *')) {
    if (!vis(e)) continue;
    const s = getComputedStyle(e);
    const own = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    const media = /^(IMG|SVG|INPUT|BUTTON|SELECT|TEXTAREA|CANVAS|VIDEO|PRE|HR)$/i.test(e.tagName);
    const painted = (s.borderTopWidth !== '0px' && s.borderTopStyle !== 'none') || (s.borderBottomWidth !== '0px' && s.borderBottomStyle !== 'none')
      || (s.backgroundColor !== 'rgba(0, 0, 0, 0)' && e !== document.body && e.tagName !== 'MAIN' && !e.matches('header.site-header, .site-header *'))
      || s.backgroundImage !== 'none';
    if (!(own || media || painted)) continue;
    if (painted && !own && !media) {
      // 大型背景容器不算內容，只算它的上下邊緣
      const r = e.getBoundingClientRect();
      if (r.height > 160) { bands.push([r.top + scrollY, r.top + scrollY + 2]); bands.push([r.bottom + scrollY - 2, r.bottom + scrollY]); continue; }
    }
    const r = e.getBoundingClientRect();
    bands.push([r.top + scrollY, r.bottom + scrollY]);
  }
  bands.sort((a, b) => a[0] - b[0]);
  const gaps = []; let end = 0;
  for (const [a, b] of bands) { if (a - end > 96) gaps.push([Math.round(end), Math.round(a), Math.round(a - end)]); end = Math.max(end, b); }
  const H = document.documentElement.scrollHeight;
  if (H - end > 96) gaps.push([Math.round(end), H, Math.round(H - end)]);
  const main = document.querySelector('main');
  const p = [...document.querySelectorAll('main p')].find(x => x.offsetParent && x.textContent.trim().length > 40);
  const secs = [...document.querySelectorAll('main section, main > div > section, .section')].filter(vis).slice(0, 12).map(x => {
    const s = getComputedStyle(x); return [x.className.toString().slice(0, 30), Math.round(parseFloat(s.paddingTop)), Math.round(parseFloat(s.paddingBottom)), Math.round(parseFloat(s.marginTop)), Math.round(parseFloat(s.marginBottom))]; });
  const f = document.querySelector('footer');
  return {
    height: H, gaps: gaps.filter(g => g[2] > 96), emptyTotal: gaps.reduce((s, g) => s + g[2], 0),
    mainWidth: main ? Math.round(main.getBoundingClientRect().width) : null,
    paraWidth: p ? Math.round(p.getBoundingClientRect().width) : null,
    bodyFont: p ? getComputedStyle(p).fontSize : null,
    h1: (() => { const h = document.querySelector('main h1'); return h ? [getComputedStyle(h).fontSize, Math.round(h.getBoundingClientRect().top + scrollY)] : null; })(),
    footerTop: f ? Math.round(f.getBoundingClientRect().top + scrollY) : null,
    footerH: f ? Math.round(f.getBoundingClientRect().height) : null,
    sections: secs,
    // 主要容器：內容區的實際寬度（扣除左右內距）與距視窗左緣的距離（Reading／Browse／Wide 容器，UI-D 系列）
    container: (() => { const c = document.querySelector('main.article') || [...document.querySelectorAll('main .container')].find(x => x.offsetParent);
      if (!c) return null; const r = c.getBoundingClientRect(), s = getComputedStyle(c);
      return { outer: Math.round(r.width), inner: Math.round(r.width - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight)),
               left: Math.round(r.left + parseFloat(s.paddingLeft)), padX: Math.round(parseFloat(s.paddingLeft)) }; })(),
    fonts: (() => { const f = sel => { const e = [...document.querySelectorAll(sel)].find(x => x.offsetParent); return e ? parseFloat(getComputedStyle(e).fontSize) : null; };
      return { body: f('.doc-content p, main p'), meta: f('.meta, .article-meta, .card-meta, .src-meta, .status-line span'),
               table: f('main td'), listTitle: f('.explore-item h3, .card h3, .lab-item h3, .unit-title, main li h3, main h3 a'), listSummary: f('.explore-item p, .card p, .lab-item p, main li p') }; })(),
    borders: [...document.querySelectorAll('main *')].filter(e => vis(e) && ['Top','Right','Bottom','Left'].filter(k => getComputedStyle(e)['border' + k + 'Style'] !== 'none' && getComputedStyle(e)['border' + k + 'Width'] !== '0px').length >= 4).length,
    shadows: [...document.querySelectorAll('main *')].filter(e => vis(e) && getComputedStyle(e).boxShadow !== 'none').length,
  };
}
"""


def capture(site: Path, out: Path) -> dict:
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True)
    srv, base, _ = T.serve(site)
    metrics: dict = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for mode, (vp, scheme) in MODES.items():
                for name, path in PAGES.items():
                    ctx, pg = T.new_page(b, base, vp, scheme)
                    pg.goto(base + path)
                    pg.wait_for_load_state("networkidle")
                    if name == "kg":
                        pg.wait_for_selector(".kg.is-ready")
                    if name == "vd":
                        pg.locator("[data-act=next]").click()
                        pg.locator("[data-act=next]").click()
                    pg.wait_for_timeout(500)
                    pg.screenshot(path=str(out / f"{name}-{mode}.png"))
                    if scheme == "light":
                        pg.screenshot(path=str(out / f"{name}-{mode}-full.png"), full_page=True)
                    metrics.setdefault(name, {})[mode] = {**pg.evaluate(METRICS_JS), "errors": list(pg._errors)}
                    ctx.close()
            b.close()
    finally:
        srv.shutdown()
    (out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding="utf-8")
    return metrics


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--site", default="build/preview")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    m = capture(ROOT / a.site, ROOT / a.out)
    for name, modes in m.items():
        for mode, x in modes.items():
            print(f"{name:8} {mode:14} H={x['height']:6} empty={x['emptyTotal']:5} gaps={[(g[0], g[2]) for g in x['gaps']][:5]} "
                  f"main={x['mainWidth']} para={x['paraWidth']} font={x['bodyFont']} footer={x['footerTop']}+{x['footerH']} boxes={x['borders']} shadows={x['shadows']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
