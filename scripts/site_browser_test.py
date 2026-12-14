"""Phase 4 Task 11：以 Playwright（Chromium）實際操作網站的瀏覽器測試。

用法：
    python scripts/site_browser_test.py                 # 測試 build/preview（完整）與 docs（正式站冒煙測試）
    python scripts/site_browser_test.py --no-shots      # 不輸出截圖

網站以 /architect/ 子路徑提供（模擬 GitHub Pages 的 /<repo>/），任何跳出子路徑的請求都記為失敗。
結果寫入 reports/evidence/site-browser-latest.json 與 .md；截圖寫入 reports/evidence/screenshots/site-*.png。
自動測試只能涵蓋部分 WCAG 2.1 AA 準則（對比、焦點、鍵盤、語意結構），不代表已完整符合 WCAG。
需要：pip install -r requirements-dev.txt，並以 PLAYWRIGHT_BROWSERS_PATH=0 安裝 Chromium（見 README）。
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit, unquote

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from searchindex import tokenize as SI_TOKENS  # noqa: E402
SUBPATH = "/architect/"
VIEWPORTS = {"desktop-xl": (1920, 1080), "desktop": (1440, 900), "tablet": (768, 1024), "mobile": (390, 844)}
SEARCH_TERMS = ["MVC", "物件導向", "封裝", "Controller", "Model Binding", "資料庫", "DbContext", "Entity Framework",
                "PartialView", "RedirectToAction", "UpdateData", "M04"]
LONG_ARTICLES = ["M04", "P01"]

CONTRAST_JS = r"""
() => {
  function parse(c){const m=c.match(/rgba?\(([^)]+)\)/); if(!m) return null; const p=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [p[0],p[1],p[2],p.length>3?p[3]:1];}
  function lum(c){const a=c.slice(0,3).map(v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)});return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2];}
  function blend(top,bottom){const a=top[3];return [top[0]*a+bottom[0]*(1-a),top[1]*a+bottom[1]*(1-a),top[2]*a+bottom[2]*(1-a),1];}
  function bgOf(el){const layers=[];let e=el;while(e){const s=getComputedStyle(e);const c=parse(s.backgroundColor);
      if(s.backgroundImage&&s.backgroundImage!=='none'&&!e.classList.contains('blueprint')) return null;
      if(c&&c[3]>0){layers.push(c); if(c[3]>=1) break;} e=e.parentElement;}
    let base=[255,255,255,1]; for(let i=layers.length-1;i>=0;i--) base=blend(layers[i],base); return base;}
  const fails=[]; let checked=0;
  for(const el of document.querySelectorAll('body *')){
    if(el.closest('svg,.visually-hidden,[hidden],noscript,script,style')) continue;
    const own=[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
    if(!own) continue;
    const r=el.getBoundingClientRect(); if(r.width===0||r.height===0) continue;
    const s=getComputedStyle(el); if(s.visibility==='hidden'||parseFloat(s.opacity)===0) continue;
    let fg=parse(s.color); const bg=bgOf(el); if(!fg||!bg) continue;
    if(fg[3]<1) fg=blend(fg,bg);
    const L1=lum(fg),L2=lum(bg); const ratio=(Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
    const size=parseFloat(s.fontSize), bold=parseInt(s.fontWeight)>=700;
    const large=size>=24||(bold&&size>=18.66); const need=large?3:4.5; checked++;
    if(ratio+0.005<need) fails.push({tag:el.tagName.toLowerCase(),cls:String(el.className).slice(0,60),text:el.textContent.trim().slice(0,30),ratio:Math.round(ratio*100)/100,need});
  }
  return {checked, fails: fails.slice(0,25), total_fails: fails.length};
}
"""

# Phase 4.2：實際渲染字級（computed font-size × 祖先 transform／SVG 縮放），含 ::before／::after 生成文字與表單控制項。
FONT_JS = r"""
() => {
  function cssScale(el){let k=1,t=false;for(let e=el;e&&e.nodeType===1;e=e.parentElement){const s=getComputedStyle(e);
      if(s.transform&&s.transform!=='none'){const m=new DOMMatrixReadOnly(s.transform);k*=Math.sqrt(m.a*m.a+m.b*m.b);t=true;}
      const z=parseFloat(s.zoom); if(z&&z!==1) k*=z;}
    // 3D（rotateY＋perspective）會讓文字在水平方向被壓縮：再以「投影後的框 ÷ 未變形的框」取較小者（Bookshelf）
    if(t&&el.offsetWidth>0&&el.offsetHeight>0){const r=el.getBoundingClientRect();
      k=Math.min(k,r.width/el.offsetWidth,r.height/el.offsetHeight);}
    return k;}
  function hiddenText(el){if(el.closest('.visually-hidden,[hidden],noscript,script,style,template,[aria-hidden="true"] .visually-hidden')) return true;
    const r=el.getBoundingClientRect(); if(r.width<1||r.height<1) return true;
    const s=getComputedStyle(el); if(s.visibility==='hidden'||parseFloat(s.opacity)===0||s.display==='none') return true;
    if(s.clip==='rect(0px, 0px, 0px, 0px)'||(s.clipPath&&s.clipPath.startsWith('inset(50%'))) return true;
    // Design V3.0：祖先淡出到幾乎透明（例如書本翻開時淡出的封面文字）時，文字實際上看不見
    let op=1; for(let e=el.parentElement;e&&e.nodeType===1;e=e.parentElement){op*=parseFloat(getComputedStyle(e).opacity);} if(op<0.02) return true;
    return false;}
  const items=[];
  for(const el of document.querySelectorAll('body *')){
    if(hiddenText(el)) continue;
    const isSvg=el instanceof SVGElement;
    const own=[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
    const ctrl=/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)&&el.type!=='hidden'&&el.type!=='checkbox'&&el.type!=='radio';
    const s=getComputedStyle(el);
    if(own||ctrl){
      let px;
      if(isSvg){const m=el.getScreenCTM(); const k=m?Math.sqrt(m.a*m.a+m.b*m.b):1; px=parseFloat(s.fontSize)*k*cssScale(el.ownerSVGElement||el);}
      else px=parseFloat(s.fontSize)*cssScale(el);
      const text=ctrl?(el.value||el.placeholder||'').slice(0,30):[...el.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join('').trim().slice(0,30);
      if(text) items.push({px, tag:el.tagName.toLowerCase(), cls:String(el.className&&el.className.baseVal!==undefined?el.className.baseVal:el.className).slice(0,50), text, kind:isSvg?'svg':(ctrl?'control':'text')});
    }
    if(!isSvg) for(const pe of ['::before','::after']){
      const ps=getComputedStyle(el,pe); const c=ps.content;
      if(!c||c==='none'||c==='normal') continue;
      const t=c.replace(/^["']|["']$/g,'').replace(/\[0-9a-f]+ ?/gi,'').trim();
      const txt=c.startsWith('"')||c.startsWith("'")?t:(c.includes('counter')?'#':'');
      if(!txt||ps.display==='none'||ps.visibility==='hidden') continue;
      items.push({px:parseFloat(ps.fontSize)*cssScale(el), tag:el.tagName.toLowerCase()+pe, cls:String(el.className).slice(0,50), text:txt.slice(0,30), kind:'pseudo'});
    }
  }
  items.sort((a,b)=>a.px-b.px);
  return {checked:items.length, min:items.length?Math.round(items[0].px*100)/100:null,
          under10:items.filter(i=>i.px<9.995), under12:items.filter(i=>i.px<11.995).length,
          smallest:items.slice(0,8)};
}
"""
FONT_PAGES = ["index.html", "learn.html", "explore.html", "lab.html", "sources.html", "search.html?q=MVC",
              "lessons/M04.html", "lessons/P01.html", "lessons/O01.html", "lessons/K-model-binding.html",
              "lab/request-flow.html", "lab/class-object.html"]
FONT_VIEWPORTS = {"desktop": (1440, 900), "tablet": (768, 1024), "mobile": (390, 844)}
OPEN_ALL_JS = "() => { document.querySelectorAll('details').forEach(d => d.open = true); }"


def font_audit(browser, base, pages=FONT_PAGES, viewports=FONT_VIEWPORTS, schemes=("light", "dark")):
    """回傳 (各組合結果, 全部違規)；違規＝實際渲染字級 < 10 CSS px。"""
    rows, bad = [], []
    for vname, vp in viewports.items():
        for scheme in schemes:
            ctx, pg = new_page(browser, base, vp, scheme)
            for p in pages:
                pg.goto(base + p)
                pg.wait_for_timeout(120)
                pg.evaluate(OPEN_ALL_JS)
                r = pg.evaluate(FONT_JS)
                if vname == "mobile":  # 抽屜導覽開啟時的文字也要檢查
                    btn = pg.locator(".menu-btn").first
                    if btn.count() and btn.is_visible():
                        btn.click()
                        pg.wait_for_timeout(250)
                        r2 = pg.evaluate(FONT_JS)
                        r["checked"] += r2["checked"]
                        r["under10"] += r2["under10"]
                        r["under12"] += r2["under12"]
                        if r2["min"] is not None and (r["min"] is None or r2["min"] < r["min"]):
                            r["min"], r["smallest"] = r2["min"], r2["smallest"]
                rows.append({"viewport": vname, "scheme": scheme, "page": p, "checked": r["checked"], "min_px": r["min"],
                             "under12": r["under12"], "smallest": r["smallest"][:5]})
                for f in r["under10"]:
                    bad.append(f"{vname}/{scheme} {p} <{f['tag']} {f['cls']}> 「{f['text']}」 {round(f['px'], 2)}px")
            ctx.close()
    return rows, bad



class SubpathHandler(http.server.SimpleHTTPRequestHandler):
    site_dir = "."
    outside: list = []

    def log_message(self, *a):
        pass

    def translate_path(self, path):
        p = unquote(urlsplit(path).path)
        if not p.startswith(SUBPATH):
            self.outside.append(p)
            return str(Path(self.site_dir) / "__outside_subpath__")
        return super().translate_path("/" + p[len(SUBPATH):])


def serve(site: Path):
    outside: list = []
    handler = type("H", (SubpathHandler,), {"site_dir": str(site), "outside": outside})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(handler, directory=str(site)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}{SUBPATH}", outside


class Runner:
    def __init__(self):
        self.results: list[dict] = []

    def check(self, cid: str, title: str, fn):
        t0 = time.time()
        try:
            ok, detail = fn()
        except Exception as exc:  # noqa: BLE001 - 測試失敗要記錄而非中斷
            ok, detail = False, f"例外：{type(exc).__name__}: {str(exc).splitlines()[0][:300]}"
        self.results.append({"id": cid, "title": title, "ok": bool(ok), "detail": detail, "secs": round(time.time() - t0, 2)})
        print(f"  [{'PASS' if ok else 'FAIL'}] {cid} {title}" + (f" — {detail}" if detail and not ok else ""))


def site_pages(site: Path) -> list[str]:
    pages = sorted(p.relative_to(site).as_posix() for p in site.rglob("*.html"))
    return pages


def new_page(browser, base, vp=(1440, 900), scheme="light", motion="no-preference", storage_clear=True):
    ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme=scheme, reduced_motion=motion)
    page = ctx.new_page()
    page._errors = []  # type: ignore[attr-defined]
    page.on("console", lambda m: page._errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page._errors.append(str(e)))
    return ctx, page


def run_preview(browser, site: Path, shots: Path | None, R: Runner):
    srv, base, outside = serve(site)
    pages = site_pages(site)
    try:
        # ---------- 每個頁面 × 4 個視窗：console error、水平溢出 ----------
        def all_pages_vp():
            problems = []
            for name, vp in VIEWPORTS.items():
                ctx, pg = new_page(browser, base, vp)
                for p in pages:
                    pg._errors.clear()
                    resp = pg.goto(base + p)
                    if not resp or resp.status != 200:
                        problems.append(f"{name} {p} HTTP {resp.status if resp else '無回應'}")
                        continue
                    sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                    if sw > cw + 1:
                        problems.append(f"{name} {p} 水平溢出 {sw}>{cw}")
                    if pg._errors:
                        problems.append(f"{name} {p} console: {pg._errors[:2]}")
                ctx.close()
            return not problems, f"{len(pages)} 頁 × {len(VIEWPORTS)} 視窗" + ("；" + "；".join(problems[:10]) if problems else "")
        R.check("ST-01", "所有頁面在 1920/1440/768/390 寬度載入 200、無 console error、無頁面水平溢出", all_pages_vp)

        # ---------- 長文章 ----------
        def long_articles():
            out = []
            for vpn in ("mobile", "tablet"):
                ctx, pg = new_page(browser, base, VIEWPORTS[vpn])
                for aid in LONG_ARTICLES:
                    pg.goto(base + f"lessons/{aid}.html")
                    sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                    pres = pg.evaluate("[...document.querySelectorAll('pre')].filter(p=>p.scrollWidth>p.clientWidth).length")
                    out.append((vpn, aid, sw <= cw + 1, pres))
                ctx.close()
            ok = all(o[2] for o in out)
            return ok, "；".join(f"{v} {a}: 頁面{'不' if c else ''}溢出、可水平捲動的程式碼 {n} 個" for v, a, c, n in out)
        R.check("ST-02", "長文章 M04、P01：程式碼在區塊內水平捲動，頁面不溢出", long_articles)

        # ---------- 子路徑、深層網址、重新整理 ----------
        def subpath_deep():
            ctx, pg = new_page(browser, base)
            pg.goto(base + "lessons/M04.html#學習目標")
            pg.reload()
            ok1 = pg.title().startswith("M04")
            reqs = []
            pg.on("request", lambda r: reqs.append(r.url))
            pg.goto(base + "index.html")
            pg.click(".primary-nav a[href='learn.html']")
            pg.wait_for_load_state()
            ok2 = pg.url.endswith(SUBPATH + "learn.html")
            pg.goto(base)  # 目錄網址（/architect/）
            h1 = pg.locator("h1").first.inner_text()
            ok3 = "From Objects" in h1 and "Architecture" in h1  # Phase 4.1：首頁主標題改為品牌標語
            bad = [u for u in reqs if not urlsplit(u).path.startswith(SUBPATH)]
            ctx.close()
            ok = ok1 and ok2 and ok3 and not bad and not outside
            return ok, f"深層網址重新整理 {ok1}、導覽 {ok2}、子路徑首頁 {ok3}、跳出子路徑的請求 {bad + outside}"
        R.check("ST-03", "GitHub Pages 子路徑（/architect/）：深層網址、重新整理、導覽皆不跳出子路徑", subpath_deep)

        # ---------- 連結檢查 ----------
        def links():
            ctx, pg = new_page(browser, base)
            checked, bad = 0, []
            ids_cache: dict[str, set] = {}
            for p in pages:
                pg.goto(base + p)
                ids_cache[p] = set(pg.evaluate("[...document.querySelectorAll('[id]')].map(e=>e.id)"))
            for p in pages:
                pg.goto(base + p)
                hrefs = pg.evaluate("[...document.querySelectorAll('a[href], link[href], script[src], img[src]')].map(e=>e.getAttribute('href')||e.getAttribute('src'))")
                for h in set(hrefs):
                    if re.match(r"^(https?:|mailto:)", h):
                        continue
                    checked += 1
                    url = pg.evaluate("h => new URL(h, location.href).href", h)
                    parts = urlsplit(url)
                    if not parts.path.startswith(SUBPATH):
                        bad.append(f"{p}: {h} 跳出子路徑")
                        continue
                    rel = parts.path[len(SUBPATH):] or "index.html"
                    if rel.endswith("/"):
                        rel += "index.html"
                    target = site / unquote(rel)
                    if not target.exists():
                        bad.append(f"{p}: {h} 不存在")
                        continue
                    frag = unquote(parts.fragment)
                    if frag and rel.endswith(".html") and frag not in ids_cache.get(rel, set()):
                        bad.append(f"{p}: {h} 錨點不存在")
            ctx.close()
            return not bad, f"站內連結 {checked} 個" + ("；" + "；".join(bad[:10]) if bad else "，全部有效")
        R.check("ST-04", "斷鏈檢查：所有站內連結、資源與錨點存在", links)

        # ---------- 搜尋 ----------
        def search_terms():
            ctx, pg = new_page(browser, base)
            pg.goto(base + "index.html")
            res = {}
            pg.keyboard.press("/")
            pg.wait_for_selector("#search-dialog:not([hidden])")
            for term in SEARCH_TERMS:
                pg.fill("#search-input", term)
                pg.wait_for_timeout(250)
                n = pg.locator("#search-results .search-hit").count()
                # 第一筆的文章 ID 由連結取得（Phase 4.2 起概念頁不顯示內部 ID）
                first = (pg.locator("#search-results .search-hit").first.get_attribute("href") or "").rsplit("/", 1)[-1].removesuffix(".html") if n else ""
                has_parts = pg.evaluate("""() => { const h=document.querySelector('#search-results .search-hit');
                    return !!(h && h.querySelector('.sh-title') && h.querySelector('.badge') && h.querySelector('.sh-snippet') && h.getAttribute('href')); }""")
                marks = pg.evaluate("[...document.querySelectorAll('#search-results mark')].map(m => m.textContent.toLowerCase())")
                # 片段中標記的文字必須是查詢詞本身（或其斷詞），不得錯位
                aligned = all(m == term.lower() or m in SI_TOKENS(term) for m in marks)
                res[term] = (n, first, has_parts and aligned)
            ctx.close()
            ok = all(v[0] > 0 and v[2] for v in res.values()) and res["M04"][1] == "M04"
            return ok, "；".join(f"{k}→{v[0]} 筆（第一筆 {v[1]}）" for k, v in res.items())
        R.check("ST-05", "搜尋 12 個指定詞：都有結果，結果含標題、分類、片段（標記位置正確）與連結；M04 第一筆為 M04", search_terms)

        def search_edge():
            ctx, pg = new_page(browser, base)
            pg.goto(base + "index.html")
            pg.keyboard.press("Control+k")
            pg.wait_for_selector("#search-dialog:not([hidden])")
            pg.fill("#search-input", "")
            pg.wait_for_timeout(200)
            empty = pg.inner_text("#search-status")
            pg.fill("#search-input", "!@#$%<>")
            pg.wait_for_timeout(200)
            sym = pg.inner_text("#search-status")
            pg.fill("#search-input", "<img src=x onerror=alert(1)>")
            pg.wait_for_timeout(200)
            xss = pg.evaluate("document.querySelectorAll('#search-results img').length")
            pg.fill("#search-input", "mvc")
            pg.wait_for_timeout(200)
            lower = pg.locator("#search-results .search-hit").count()
            pg.fill("#search-input", "MVC")
            pg.wait_for_timeout(200)
            upper = pg.locator("#search-results .search-hit").count()
            pg.fill("#search-input", "zzqqxxnotfound")
            pg.wait_for_timeout(200)
            none = pg.inner_text("#search-status")
            pg.fill("#search-input", "封裝")
            pg.wait_for_timeout(200)
            pg.keyboard.press("ArrowDown")
            active = pg.evaluate("document.getElementById('search-input').getAttribute('aria-activedescendant')")
            with pg.expect_navigation():
                pg.keyboard.press("Enter")
            navigated = "/lessons/" in pg.url
            ctx.close()
            ok = ("輸入關鍵字" in empty and "只有符號" in sym and xss == 0 and lower == upper and lower > 0
                  and "找不到" in none and active and navigated)
            return ok, (f"空白：{empty[:20]}；符號：{sym[:20]}；HTML 注入 img={xss}；mvc={lower}、MVC={upper}；"
                        f"無結果：{none[:20]}；鍵盤選擇 {active} 並以 Enter 前往 {navigated}")
        R.check("ST-06", "搜尋邊界：空白、特殊字元、HTML 注入、大小寫、無結果、方向鍵與 Enter", search_edge)

        def search_page():
            ctx, pg = new_page(browser, base)
            pg.goto(base + "search.html?q=" + "封裝")
            pg.wait_for_timeout(300)
            n = pg.locator("#search-page-results .search-hit").count()
            pg.fill("#search-page-input", "DbContext")
            pg.press("#search-page-input", "Enter")
            pg.wait_for_timeout(300)
            n2 = pg.locator("#search-page-results .search-hit").count()
            url_ok = "q=DbContext" in pg.url
            ctx.close()
            return n > 0 and n2 > 0 and url_ok, f"?q=封裝 → {n} 筆；表單 DbContext → {n2} 筆；網址更新 {url_ok}"
        R.check("ST-07", "搜尋頁：?q= 參數與表單送出", search_page)

        def search_dialog_focus():
            ctx, pg = new_page(browser, base)
            pg.goto(base + "learn.html")
            pg.focus(".search-trigger")
            pg.keyboard.press("Enter")
            pg.wait_for_selector("#search-dialog:not([hidden])")
            in_input = pg.evaluate("document.activeElement.id") == "search-input"
            pg.keyboard.press("Escape")
            closed = pg.evaluate("document.getElementById('search-dialog').hidden")
            back = pg.evaluate("document.activeElement.classList.contains('search-trigger')")
            ctx.close()
            return in_input and closed and back, f"開啟後焦點在輸入框 {in_input}；Esc 關閉 {closed}；焦點回到觸發按鈕 {back}"
        R.check("ST-08", "搜尋對話框的焦點管理（開啟、Esc、焦點返回）", search_dialog_focus)

        # ---------- 主題 ----------
        def theme():
            ctx, pg = new_page(browser, base, scheme="dark")
            pg.goto(base + "index.html")
            sys_dark = pg.evaluate("document.documentElement.dataset.theme") == "dark"
            pg.click("[data-action='theme']")
            after = pg.evaluate("[document.documentElement.dataset.theme, localStorage.getItem('architect-theme'), document.querySelector('[data-action=theme]').getAttribute('aria-pressed')]")
            pg.goto(base + "lessons/M04.html")
            persisted = pg.evaluate("document.documentElement.dataset.theme") == "light"
            ctx.close()
            ok = sys_dark and after[0] == "light" and after[1] == "light" and after[2] == "false" and persisted
            return ok, f"系統深色→預設深色 {sys_dark}；切換後 {after}；換頁保持 {persisted}"
        R.check("ST-09", "主題切換：依系統偏好、localStorage 保存、換頁保持、aria-pressed", theme)

        # ---------- 行動版選單 ----------
        def mobile_menu():
            ctx, pg = new_page(browser, base, VIEWPORTS["mobile"])
            pg.goto(base + "lessons/M04.html")
            hidden_before = not pg.is_visible("#sidenav [aria-current='page']")
            pg.click(".menu-btn")
            pg.wait_for_timeout(450)
            opened = pg.evaluate("document.getElementById('sidenav').classList.contains('is-open')")
            expanded = pg.get_attribute(".menu-btn", "aria-expanded")
            focus_in = pg.evaluate("document.getElementById('sidenav').contains(document.activeElement)")
            if shots:
                pg.screenshot(path=str(shots / "site-mobile-drawer.png"))
            for _ in range(60):
                pg.keyboard.press("Tab")
            trapped = pg.evaluate("document.getElementById('sidenav').contains(document.activeElement)")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(450)
            closed = not pg.evaluate("document.getElementById('sidenav').classList.contains('is-open')")
            back = pg.evaluate("document.activeElement.classList.contains('menu-btn')")
            # 非文章頁也有抽屜導覽
            pg.goto(base + "learn.html")
            pg.click(".menu-btn")
            pg.wait_for_timeout(450)
            other = pg.is_visible("#sidenav .mobile-nav-links")
            ctx.close()
            ok = hidden_before and opened and expanded == "true" and focus_in and trapped and closed and back and other
            return ok, (f"開啟 {opened}、aria-expanded={expanded}、焦點進入 {focus_in}、Tab 留在抽屜 {trapped}、"
                        f"Esc 關閉 {closed}、焦點返回 {back}、非文章頁可用 {other}")
        R.check("ST-10", "行動版抽屜導覽（390×844）：開啟、焦點陷阱、Esc、焦點返回", mobile_menu)

        # ---------- 複製 ----------
        def copy():
            ctx, pg = new_page(browser, base)
            ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base.split(SUBPATH)[0])
            pg.goto(base + "lessons/M04.html")
            fig = pg.locator("figure.code.has-lines").first
            expected = fig.evaluate("f => [...f.querySelectorAll('pre code .line')].map(l=>l.textContent).join('\\n')")
            fig.locator(".copy-btn").click()
            pg.wait_for_timeout(200)
            label = fig.locator(".copy-label").inner_text()
            clip = pg.evaluate("navigator.clipboard.readText()").replace(chr(13) + chr(10), chr(10))  # Windows 剪貼簿把換行轉為 CRLF
            no_numbers = not re.match(r"^\s*1\s", clip)
            ctx.close()
            return clip == expected and label == "已複製" and no_numbers, f"剪貼簿與原始碼一致 {clip == expected}（{len(clip)} 字元）、按鈕回饋「{label}」、不含行號 {no_numbers}"
        R.check("ST-11", "程式碼複製：內容與原始碼一致、不含行號、有文字回饋", copy)

        # ---------- TOC ----------
        def toc():
            ctx, pg = new_page(browser, base, VIEWPORTS["desktop"])
            pg.goto(base + "lessons/M04.html")
            n = pg.locator(".toc-rail a").count()
            target = pg.locator(".toc-rail a").nth(6)
            href = target.get_attribute("href")
            target.click()
            pg.wait_for_function("() => { const h = document.getElementById(decodeURIComponent(location.hash.slice(1))); return h && Math.abs(h.getBoundingClientRect().top - 76) < 30; }", timeout=5000)
            pg.wait_for_timeout(200)
            active = pg.evaluate("document.querySelector('.toc-rail a.is-active')?.getAttribute('href')")
            pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            pg.wait_for_timeout(400)
            to_top_visible = pg.evaluate("document.getElementById('to-top-float').classList.contains('is-visible')")
            pg.click("#to-top-float")
            try:
                pg.wait_for_function("() => window.scrollY < 5", timeout=5000)  # 平滑捲動需要時間
                at_top = True
            except Exception:  # noqa: BLE001
                at_top = False
            ctx.close()
            ctx, pg = new_page(browser, base, VIEWPORTS["tablet"])
            pg.goto(base + "lessons/M04.html")
            inline_vis = pg.is_visible(".toc-inline summary") and not pg.is_visible(".toc-rail")
            pg.click(".toc-inline summary")
            inline_open = pg.is_visible(".toc-inline ol a")
            ctx.close()
            ok = n > 5 and active == href and to_top_visible and at_top and inline_vis and inline_open
            return ok, f"目錄 {n} 項；點選 {href} 後高亮 {active}；回到頁首 {to_top_visible}/{at_top}；平板收合目錄 {inline_vis}/{inline_open}"
        R.check("ST-12", "本頁目錄：高亮目前章節、回到頁首、平板以下改為可收合目錄", toc)

        # ---------- 側欄、麵包屑、上一篇/下一篇、相關 ----------
        def nav_structure():
            ctx, pg = new_page(browser, base)
            pg.goto(base + "lessons/M04.html")
            cur = pg.inner_text(".sidenav a[aria-current='page']")
            crumbs = pg.locator(".breadcrumb li").count()
            pg.click(".nav-track:not([open]) > summary >> nth=0")
            opened = pg.locator(".nav-track[open]").count()
            nxt = pg.get_attribute(".pager a[rel='next']", "href")
            pg.click(".pager a[rel='next']")
            pg.wait_for_load_state()
            moved = pg.url.endswith(nxt)
            pg.goto(base + "lessons/M04.html")
            rel = pg.locator(".relations a.rel-link").count()
            rel_ok = True
            for i in range(rel):
                h = pg.locator(".relations a.rel-link").nth(i).get_attribute("href")
                rel_ok &= (site / "lessons" / h).exists()
            srcs = pg.locator(".source-list a.sid").count()
            ctx.close()
            ok = "M04" in cur and crumbs == 3 and opened >= 2 and moved and rel > 0 and rel_ok and srcs > 0
            return ok, f"側欄高亮「{cur.strip()[:20]}」、麵包屑 {crumbs} 層、展開分類後 {opened} 個開啟、下一篇 {nxt} {moved}、相關連結 {rel} 個有效 {rel_ok}、來源 {srcs}"
        R.check("ST-13", "章節樹收合、目前頁高亮、麵包屑、上一篇/下一篇、相關文章與來源", nav_structure)

        def sources_page():
            ctx, pg = new_page(browser, base)
            pg.goto(base + "sources.html#S08")
            tgt = pg.evaluate("document.querySelector(':target')?.id")
            rows = pg.locator(".sources-table tbody tr").count()
            blocked = pg.locator(".status-blocked").count()
            ctx.close()
            return tgt == "S08" and rows > 10 and blocked > 0, f"#S08 定位 {tgt}；來源列 {rows}；blocked 透明列出 {blocked}"
        R.check("ST-14", "來源頁：錨點定位、blocked 來源列出", sources_page)

        def explore_filter():
            ctx, pg = new_page(browser, base)
            pg.goto(base + "explore.html")
            total = pg.locator(".kb-card").count()
            pg.fill("#kb-filter", "binding")
            n1 = pg.locator(".kb-card:not([hidden])").count()
            pg.click(".filter-btn[data-kind='concept']")
            n2 = pg.locator(".kb-card:not([hidden])").count()
            pg.fill("#kb-filter", "zzzznotfound")
            empty = pg.is_visible("#kb-empty")
            ctx.close()
            return 0 < n2 <= n1 < total and empty, f"全部 {total}；binding {n1}；只看概念頁 {n2}；無結果提示 {empty}"
        R.check("ST-15", "知識庫篩選：關鍵字、類型、空結果狀態", explore_filter)

        # ---------- 鍵盤、焦點 ----------
        def keyboard():
            ctx, pg = new_page(browser, base)
            pg.goto(base + "lessons/M04.html")
            pg.keyboard.press("Tab")
            first = pg.evaluate("document.activeElement.className")
            outline = pg.evaluate("getComputedStyle(document.activeElement).outlineStyle")
            pg.keyboard.press("Enter")
            main = pg.evaluate("document.activeElement.id")
            # 依序 Tab，確認每個取得焦點的元素都有可見焦點樣式
            invisible = []
            pg.goto(base + "index.html")
            tabbed = 0
            for _ in range(40):
                pg.keyboard.press("Tab")
                info = pg.evaluate("""() => { const e=document.activeElement; const s=getComputedStyle(e);
                    return [e.tagName+'.'+e.className, s.outlineStyle, s.outlineWidth, s.boxShadow, e===document.body]; }""")
                # Phase 4.2：首頁可聚焦元素少於 40 個時，焦點會離開頁面回到 body（不是可聚焦元件），到此為止
                if info[4]:
                    break
                tabbed += 1
                if info[1] == "none" and info[3] == "none":
                    invisible.append(info[0])
            pre_focus = pg.evaluate("[...document.querySelectorAll('pre')].every(p=>p.tabIndex===0)")
            ctx.close()
            ok = "skip-link" in first and outline != "none" and main == "main" and not invisible and tabbed >= 10
            return ok, f"第一個 Tab：{first}（outline {outline}）；跳到主要內容 → #{main}；首頁依序 Tab 經過 {tabbed} 個元素，無焦點樣式的元素 {invisible[:5]}；pre 可聚焦 {pre_focus}"
        R.check("ST-16", "鍵盤操作：跳到主要內容、所有可聚焦元素有可見焦點", keyboard)

        # ---------- 對比 ----------
        def contrast():
            summary, fails = [], []
            for scheme in ("light", "dark"):
                ctx, pg = new_page(browser, base, scheme=scheme)
                for p in ("index.html", "learn.html", "explore.html", "lab.html", "sources.html", "search.html?q=MVC",
                          "lessons/M04.html", "lessons/O01.html", "lessons/K-model-binding.html"):
                    pg.goto(base + p)
                    pg.wait_for_timeout(150)
                    r = pg.evaluate(CONTRAST_JS)
                    summary.append(r["checked"])
                    for f in r["fails"]:
                        fails.append(f"{scheme} {p} <{f['tag']} {f['cls']}> 「{f['text']}」 {f['ratio']}:1 < {f['need']}")
                ctx.close()
            return not fails, f"檢查文字元素 {sum(summary)} 個（淺色、深色）" + ("；" + "；".join(fails[:12]) if fails else "，全部達 AA")
        R.check("ST-17", "文字對比（WCAG 2.1 AA 1.4.3，自動估算）：淺色與深色主題", contrast)

        # ---------- reduced motion ----------
        def reduced_motion():
            ctx, pg = new_page(browser, base, motion="reduce")
            pg.goto(base + "index.html")
            dur = pg.evaluate("getComputedStyle(document.querySelector('.hero .btn')).transitionDuration")
            behavior = pg.evaluate("getComputedStyle(document.documentElement).scrollBehavior")
            ctx.close()
            secs = max(float(x.strip().rstrip("s")) for x in dur.split(","))
            return secs <= 0.001 and behavior == "auto", f"transition-duration={dur}、scroll-behavior={behavior}"
        R.check("ST-18", "prefers-reduced-motion：關閉轉場與平滑捲動", reduced_motion)

        # ---------- 語意結構 ----------
        def semantics():
            problems = []
            ctx, pg = new_page(browser, base)
            for p in pages:
                pg.goto(base + p)
                r = pg.evaluate("""() => ({h1: document.querySelectorAll('h1').length, main: document.querySelectorAll('main').length,
                    lang: document.documentElement.lang, title: document.title,
                    noname: [...document.querySelectorAll('button, a[href]')].filter(e => !(e.getAttribute('aria-label') || e.textContent.trim() || e.getAttribute('title'))).length,
                    imgs: [...document.querySelectorAll('img')].filter(i => !i.hasAttribute('alt')).length,
                    dupIds: (() => { const s = {}; let d = 0; document.querySelectorAll('[id]').forEach(e => { if (s[e.id]) d++; s[e.id] = 1; }); return d; })()})""")
                if r["h1"] != 1 or r["main"] != 1 or r["lang"] != "zh-Hant" or not r["title"] or r["noname"] or r["imgs"] or r["dupIds"]:
                    problems.append(f"{p}: {r}")
            ctx.close()
            return not problems, f"{len(pages)} 頁：每頁一個 h1 與 main、lang=zh-Hant、按鈕與連結皆有名稱、圖片有 alt、無重複 id" + ("；" + "；".join(problems[:5]) if problems else "")
        R.check("ST-19", "語意結構：h1、main、lang、可存取名稱、重複 id", semantics)

        # ---------- 最小字級（Phase 4.2） ----------
        def min_font():
            rows, bad = font_audit(browser, base)
            n = sum(r["checked"] for r in rows)
            mn = min(r["min_px"] for r in rows if r["min_px"] is not None)
            u12 = sum(r["under12"] for r in rows)
            return not bad, (f"{len(FONT_PAGES)} 頁 × {len(FONT_VIEWPORTS)} 種視窗 × 深淺色：檢查可見文字 {n} 個（含 SVG、::before/::after、表單控制項、展開的 details、手機抽屜），"
                             f"最小實際字級 {mn}px，小於 12px 共 {u12} 個" + ("；小於 10px：" + "；".join(bad[:12]) if bad else "；無小於 10px 的文字"))
        R.check("ST-23", "最小字級：所有可見文字實際渲染尺寸 ≥ 10 CSS px（computed style × transform／SVG 縮放）", min_font)

        # ---------- 首頁書架（Bookshelf，Design V3.0） ----------
        def stage_units():
            """每冊應有的章節：由 build.py 的 journey_stages 計算（與網站使用同一份資料：wiki/chapters.yaml 的冊
            加上各章 curriculum；Phase 5.0 起冊的組成在 chapters.yaml，不能只讀 curriculum.yaml）。"""
            import build as B  # noqa: PLC0415
            import wikilib as WL  # noqa: PLC0415
            cur = WL.load_curriculum(WL.Paths(ROOT))
            return [[u["id"] for u in st["units"]] for st in B.journey_stages(cur)]

        SHELF_JS = """() => {
          const r=e=>{const x=e.getBoundingClientRect();return [x.left,x.top,x.right,x.bottom];};
          const items=[...document.querySelectorAll('.bookshelf .book-item')];
          return {items: items.map(li=>({open: li.classList.contains('is-open'),
              expanded: li.querySelector('.book-toggle').getAttribute('aria-expanded'),
              inert: li.querySelector('.book-spread').hasAttribute('inert'),
              spreadVis: getComputedStyle(li.querySelector('.book-spread')).visibility,
              spreadOp: parseFloat(getComputedStyle(li.querySelector('.book-spread')).opacity),
              toggle: r(li.querySelector('.book-toggle')), cover: r(li.querySelector('.book-cover')), title: r(li.querySelector('.bc-title')),
              spread: r(li.querySelector('.book-spread')), cap: r(li.querySelector('.book-caption')), stage: r(li.querySelector('.book-stage')),
              stageHref: li.querySelector('.book-stage').getAttribute('href'),
              units: [...li.querySelectorAll('.toc-list li')].map(x=>{const a=x.querySelector('a'); return a? a.dataset.unit : null;}),
              tocText: [...li.querySelectorAll('.toc-t')].map(x=>x.textContent),
              hinge: getComputedStyle(li.querySelector('.book-hinge')).transform,
              obj: getComputedStyle(li.querySelector('.book-obj')).transform})),
            overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            shelf: r(document.querySelector('.bookshelf')), vw: innerWidth, vh: innerHeight,
            theme: document.documentElement.dataset.theme, active: document.activeElement && document.activeElement.className};
        }"""
        # 在某個點上，實際接收滑鼠的元素是否就是目標（或其子孫）：檢查透明圖層或其他書本是否擋住
        HIT_JS = """([sel, i]) => { const all=[...document.querySelectorAll(sel)]; const e=all[i]; if(!e) return 'missing';
          const r=e.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2;
          if (x<0||y<0||x>innerWidth||y>innerHeight) return 'offscreen';
          const h=document.elementFromPoint(x,y); return (h===e||e.contains(h)) ? 'ok' : (h ? h.tagName+'.'+h.className : 'none'); }"""

        def hit_all(pg, sel):
            n = pg.locator(sel).count()
            return [pg.evaluate(HIT_JS, [sel, i]) for i in range(n)]

        def overlap(a, c):
            return a[0] < c[2] - 1 and c[0] < a[2] - 1 and a[1] < c[3] - 1 and c[1] < a[3] - 1

        def bookshelf():
            """預設狀態：3 種視窗 × 深淺色。"""
            bad = []
            stage_ids = set(re.findall(r'id="(stage-\d+)"', (site / "learn.html").read_text(encoding="utf-8")))
            expect = stage_units()
            for vname in ("desktop", "tablet", "mobile"):
                for scheme in ("light", "dark"):
                    ctx, pg = new_page(browser, base, VIEWPORTS[vname], scheme)
                    pg.goto(base + "index.html")
                    pg.wait_for_timeout(150)
                    pg.locator("#journey").scroll_into_view_if_needed()
                    info = pg.evaluate(SHELF_JS)
                    tag = f"{vname}/{scheme}"
                    it = info["items"]
                    if len(it) != 5:
                        bad.append(f"{tag} 書本數 {len(it)}")
                    for i, b in enumerate(it):
                        if b["open"] or b["expanded"] != "false" or not b["inert"] or b["spreadVis"] != "hidden":
                            bad.append(f"{tag} 第 {i + 1} 冊預設不是闔上狀態 {b['open'], b['expanded'], b['inert'], b['spreadVis']}")
                        if b["stageHref"].split("#")[-1] not in stage_ids or not b["stageHref"].startswith("learn.html#"):
                            bad.append(f"{tag} 第 {i + 1} 冊學習階段連結 {b['stageHref']}")
                        if b["units"] != expect[i]:
                            bad.append(f"{tag} 第 {i + 1} 冊章節 {b['units']} ≠ curriculum {expect[i]}")
                        t, c = b["title"], b["cover"]
                        if t[3] > c[3] + 1 or t[1] < c[1] - 1:
                            bad.append(f"{tag} 第 {i + 1} 冊封面標題超出封面")
                        if b["stage"][2] - b["stage"][0] < 44 or b["stage"][3] - b["stage"][1] < 44:
                            bad.append(f"{tag} 第 {i + 1} 冊學習階段按鈕小於 44×44：{b['stage']}")
                    boxes = [b["toggle"] for b in it] + [b["cap"] for b in it]
                    for i in range(len(it)):
                        for j, bx in enumerate(boxes):
                            if j not in (i, i + 5) and overlap(it[i]["toggle"], bx):
                                bad.append(f"{tag} 第 {i + 1} 冊與其他書或說明重疊")
                    blocked = [f"{i + 1}:{h}" for i, h in enumerate(hit_all(pg, ".bookshelf .book-stage")) if h not in ("ok", "offscreen")]
                    blocked += [f"書{i + 1}:{h}" for i, h in enumerate(hit_all(pg, ".bookshelf .book-toggle")) if h not in ("ok", "offscreen")]
                    if blocked:
                        bad.append(f"{tag} 被遮擋 {blocked[:3]}")
                    if info["overflow"] > 0:
                        bad.append(f"{tag} 頁面水平溢出 {info['overflow']}px")
                    if info["theme"] != scheme:
                        bad.append(f"{tag} 主題 {info['theme']}")
                    if pg._errors:
                        bad.append(f"{tag} console error {pg._errors[:2]}")
                    ctx.close()
            return not bad, ("3 種視窗 × 深淺色：5 冊皆闔上（aria-expanded=false、目錄 inert 且隱藏）、章節與 curriculum.yaml 一致、"
                             "學習階段連結指向 learn.html 的現有階段且 ≥ 44×44、封面標題未超出、書本與說明互不重疊、書本與按鈕未被遮擋、無水平溢出、無 console error"
                             + ("；問題：" + "；".join(bad[:10]) if bad else ""))
        R.check("ST-24", "首頁書架（預設狀態）：五冊、章節對應、學習階段按鈕、深淺色、重疊與遮擋、溢出", bookshelf)

        def nav(pg, action, label, bad):
            """執行會換頁的操作；5 秒內沒有換頁就記錄失敗（不丟出例外，讓其他檢查繼續）。"""
            try:
                with pg.expect_navigation(timeout=5000):
                    action()
                return True
            except Exception as e:  # noqa: BLE001
                bad.append(f"{label} 沒有換頁（{type(e).__name__}）")
                return False

        def open_books():
            """實際指標、鍵盤與觸控操作。"""
            bad, notes = [], []
            expect = stage_units()

            def center(box):
                return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)

            def opened(pg):
                return [i for i, b in enumerate(pg.evaluate(SHELF_JS)["items"]) if b["open"]]

            def spread_fonts(pg, i):
                f = pg.evaluate("""([i]) => { const sp=document.querySelectorAll('.bookshelf .book-spread')[i];
                    const out=[]; sp.querySelectorAll('*').forEach(e=>{ if([...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())){
                      const r=e.getBoundingClientRect(); if(r.width<1) return; const s=getComputedStyle(e);
                      if(e.closest('.visually-hidden')) return; out.push(parseFloat(s.fontSize)); }}); return out; }""", [i])
                return min(f) if f else None

            for vname in ("desktop", "tablet"):
                for scheme in ("light", "dark"):
                    tag = f"{vname}/{scheme}"
                    ctx, pg = new_page(browser, base, VIEWPORTS[vname], scheme)
                    pg.goto(base + "index.html")
                    pg.wait_for_timeout(150)
                    pg.locator("#journey").scroll_into_view_if_needed()
                    pg.mouse.move(5, 5)
                    for i in range(5):
                        # 從全部闔上的狀態開始：滑鼠先離開書架，再移到這一冊上
                        pg.mouse.move(3, 3, steps=4)
                        pg.wait_for_timeout(1200)
                        pg.locator(".bookshelf .book-item").nth(i).scroll_into_view_if_needed()
                        info = pg.evaluate(SHELF_JS)
                        x, y = center(info["items"][i]["toggle"])
                        pg.mouse.move(x, y, steps=6)
                        # 動畫期間：只有一冊在開，可見文字 ≥ 10px
                        pg.wait_for_timeout(420)
                        mid = pg.evaluate(FONT_JS)
                        if mid["under10"]:
                            bad.append(f"{tag} 第 {i + 1} 冊翻開途中字級 {mid['under10'][0]['px']:.2f}px <{mid['under10'][0]['cls']}>")
                        if len(opened(pg)) > 1:
                            bad.append(f"{tag} 第 {i + 1} 冊翻開時同時開了 {opened(pg)}")
                        pg.wait_for_timeout(900)
                        info = pg.evaluate(SHELF_JS)
                        b = info["items"][i]
                        if opened(pg) != [i] or b["expanded"] != "true" or b["inert"] or b["spreadOp"] < 0.99:
                            bad.append(f"{tag} 第 {i + 1} 冊滑鼠移入後沒有完整攤開 {opened(pg)} {b['expanded']} {b['spreadOp']}")
                            continue
                        # 封面翻到左側（rotateY(-180deg) → 矩陣 m11 ≈ -1）
                        m11 = float(b["hinge"].split("(")[1].split(",")[0]) if b["hinge"].startswith("matrix3d") else 1
                        if m11 > -0.95:
                            bad.append(f"{tag} 第 {i + 1} 冊封面沒有完整翻開（m11={m11}）")
                        sp = b["spread"]
                        if sp[0] < info["shelf"][0] - 1 or sp[2] > info["shelf"][2] + 1 or sp[0] < 0 or sp[2] > info["vw"]:
                            bad.append(f"{tag} 第 {i + 1} 冊攤開後超出書架或視窗 {sp}")
                        if len(b["units"]) != len(expect[i]):
                            bad.append(f"{tag} 第 {i + 1} 冊章節數 {len(b['units'])}")
                        hits = hit_all(pg, f".bookshelf .book-item:nth-child({i + 1}) a.toc-link")
                        if any(h != "ok" for h in hits) or len(hits) != len(expect[i]):
                            bad.append(f"{tag} 第 {i + 1} 冊章節連結無法點擊 {hits}")
                        stage_hits = hit_all(pg, ".bookshelf .book-stage")
                        if any(h not in ("ok", "offscreen") for h in stage_hits):
                            bad.append(f"{tag} 第 {i + 1} 冊攤開時遮住學習階段按鈕 {stage_hits}")
                        mn = spread_fonts(pg, i)
                        if mn is None or mn < 12:
                            bad.append(f"{tag} 第 {i + 1} 冊書頁文字 {mn}px < 12")
                        f = pg.evaluate(FONT_JS)
                        if f["under10"]:
                            bad.append(f"{tag} 第 {i + 1} 冊攤開後字級 {f['under10'][0]['px']:.2f}px")
                        con = [x for x in pg.evaluate(CONTRAST_JS)["fails"] if "toc" in x["cls"] or x["cls"].startswith(("pl-", "pr-", "book"))]
                        if con:
                            bad.append(f"{tag} 第 {i + 1} 冊書頁對比 {con[0]}")
                        if pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") > 0:
                            bad.append(f"{tag} 第 {i + 1} 冊攤開後水平溢出")
                        # 滑鼠移到左頁、右頁、章節連結：保持開啟
                        for part in (".page-left", ".page-right", "a.toc-link"):
                            loc = pg.locator(f".bookshelf .book-item:nth-child({i + 1}) {part}").last
                            bb = loc.bounding_box()
                            pg.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2, steps=8)
                            pg.wait_for_timeout(450)
                            if opened(pg) != [i]:
                                bad.append(f"{tag} 第 {i + 1} 冊滑鼠移到 {part} 時闔上了")
                        # 章節 hover 有回饋
                        hov = pg.evaluate("""([i]) => { const a=[...document.querySelectorAll('.bookshelf .book-item')][i].querySelectorAll('a.toc-link');
                            const l=a[a.length-1]; return [getComputedStyle(l).backgroundColor, l.matches(':hover')]; }""", [i])
                        if not hov[1] or hov[0] in ("rgba(0, 0, 0, 0)", "transparent"):
                            bad.append(f"{tag} 第 {i + 1} 冊章節 hover 無回饋 {hov}")
                    # 切換 1：第 5 冊開著（滑鼠在它的章節上），移到第 1 冊露出的封面 → 只剩第 1 冊開著；過程中最多兩冊（一開一闔）
                    info = pg.evaluate(SHELF_JS)
                    x, y = center(info["items"][0]["toggle"])
                    pg.mouse.move(x, y, steps=20)
                    pg.wait_for_timeout(1400)
                    if opened(pg) != [0]:
                        bad.append(f"{tag} 從第 5 冊移到第 1 冊後開啟的書 {opened(pg)}")
                    # 切換 2：第 1 冊開著，它的雙頁蓋住第 2 冊封面；移到第 2 冊下方的書名 → 第 2 冊攤開、第 1 冊闔上
                    cap = pg.locator(".bookshelf .book-zh").nth(1).bounding_box()
                    pg.mouse.move(cap["x"] + cap["width"] / 2, cap["y"] + cap["height"] / 2, steps=12)
                    pg.wait_for_timeout(1400)
                    if opened(pg) != [1]:
                        bad.append(f"{tag} 從第 1 冊移到第 2 冊書名後開啟的書 {opened(pg)}")
                    # 離開：滑鼠移到頁面左上角 → 闔上並回到書架上的姿勢
                    rest_obj = info["items"][3]["obj"]
                    pg.mouse.move(3, 3, steps=6)
                    pg.wait_for_timeout(1500)
                    info = pg.evaluate(SHELF_JS)
                    if opened(pg) or any(b["expanded"] != "false" or not b["inert"] for b in info["items"]):
                        bad.append(f"{tag} 滑鼠離開後沒有闔上 {opened(pg)}")
                    if info["items"][0]["obj"] != rest_obj:
                        bad.append(f"{tag} 闔上後沒有回到原本姿勢")
                    if pg._errors:
                        bad.append(f"{tag} console error {pg._errors[:2]}")
                    ctx.close()

            # 章節連結實際點擊（MVC 第 4 章 → M04）與學習階段按鈕
            ctx, pg = new_page(browser, base)
            pg.goto(base + "index.html")
            pg.locator(".bookshelf .book-item").nth(2).locator(".book-toggle").hover()
            pg.wait_for_timeout(1300)
            link = pg.locator(".bookshelf .book-item").nth(2).locator("a.toc-link").nth(3)
            want = link.get_attribute("href")
            nav(pg, lambda: link.click(), 'link.click()', bad)
            chapter_ok = pg.url.endswith(want) and pg.url.endswith("lessons/M04.html")
            pg.goto(base + "index.html")
            stage_nav = []
            for i in (0, 4):
                pg.goto(base + "index.html")
                nav(pg, lambda: pg.locator(".bookshelf .book-stage").nth(i).click(), 'pg.locator(".bookshelf .book-stage").nth(i).click()', bad)
                stage_nav.append(pg.url.endswith(f"learn.html#stage-0{i + 1}") and pg.evaluate("!!document.querySelector(':target')"))
            if not chapter_ok or not all(stage_nav):
                bad.append(f"章節點擊 {chapter_ok}、學習階段按鈕 {stage_nav}")
            ctx.close()

            # 鍵盤：Tab 到書本 → Enter 展開 → Tab 進入章節 → Esc 闔上、焦點回到書本；Space 展開；Enter 開啟章節
            ctx, pg = new_page(browser, base)
            pg.goto(base + "index.html")
            pg.focus("#journey .home-head a")
            pg.keyboard.press("Tab")
            k0 = pg.evaluate("[document.activeElement.className, getComputedStyle(document.activeElement).outlineStyle]")
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(1300)
            k_open = opened(pg) == [0]
            pg.wait_for_timeout(900)   # 滑鼠不在書上：鍵盤開啟的書不會自動闔上
            k_stay = opened(pg) == [0]
            pg.keyboard.press("Tab")
            k1 = pg.evaluate("[document.activeElement.className, document.activeElement.closest('.book-spread') !== null, getComputedStyle(document.activeElement).outlineStyle]")
            pg.keyboard.press("Tab")
            k2 = pg.evaluate("document.activeElement.getAttribute('data-unit')")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            k_esc = [opened(pg), pg.evaluate("[document.activeElement.className, document.activeElement.getAttribute('aria-expanded')]")]
            pg.keyboard.press(" ")
            pg.wait_for_timeout(1300)
            k_space = opened(pg) == [0]
            # Tab 走完第 1 冊（章節、闔上、學習階段）到第 2 冊 → 第 1 冊闔上
            for _ in range(12):
                pg.keyboard.press("Tab")
                if pg.evaluate("document.activeElement.closest('.book-item') === document.querySelectorAll('.bookshelf .book-item')[1]"):
                    break
            pg.wait_for_timeout(300)
            k_leave = opened(pg) == []
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(1300)
            pg.keyboard.press("Tab")
            nav(pg, lambda: pg.keyboard.press("Enter"), 'pg.keyboard.press("Enter")', bad)
            k_nav = pg.url.endswith("lessons/W01.html")
            ctx.close()
            kb_ok = (k0[0] == "book-toggle" and k0[1] != "none" and k_open and k_stay and k1[1] and k1[2] != "none"
                     and k2 == expect[0][1] and k_esc[0] == [] and k_esc[1] == ["book-toggle", "false"] and k_space and k_leave and k_nav)
            if not kb_ok:
                bad.append(f"鍵盤 {k0} 開 {k_open} 保持 {k_stay} 章節 {k1} {k2} Esc {k_esc} Space {k_space} 離開 {k_leave} Enter 章節 {k_nav}")

            # 手機觸控：點書本展開（左右頁上下排列）、點另一本切換、闔上按鈕、點章節前往
            touch = []
            for scheme in ("light", "dark"):
                ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme, has_touch=True, is_mobile=True)
                pg = ctx.new_page()
                errs = []
                pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                pg.goto(base + "index.html")
                pg.locator(".bookshelf .book-toggle").nth(0).scroll_into_view_if_needed()
                pg.locator(".bookshelf .book-toggle").nth(0).tap()
                pg.wait_for_timeout(900)
                info = pg.evaluate(SHELF_JS)
                b = info["items"][0]
                pl = pg.locator(".bookshelf .book-item").nth(0).locator(".page-left").bounding_box()
                pr = pg.locator(".bookshelf .book-item").nth(0).locator(".page-right").bounding_box()
                stacked = pr["y"] >= pl["y"] + pl["height"] - 1
                inside = b["spread"][0] >= 0 and b["spread"][2] <= info["vw"]
                mn = spread_fonts(pg, 0)
                ok1 = opened(pg) == [0] and b["spreadOp"] > 0.99 and stacked and inside and info["overflow"] <= 0 and mn and mn >= 12
                pg.locator(".bookshelf .book-toggle").nth(2).scroll_into_view_if_needed()
                pg.locator(".bookshelf .book-toggle").nth(2).tap()
                pg.wait_for_timeout(900)
                ok2 = opened(pg) == [2]
                pg.locator(".bookshelf .book-item").nth(2).locator(".book-close").tap()
                pg.wait_for_timeout(600)
                ok3 = opened(pg) == [] and pg.evaluate("document.activeElement.className") == "book-toggle"
                pg.locator(".bookshelf .book-toggle").nth(1).scroll_into_view_if_needed()
                pg.locator(".bookshelf .book-toggle").nth(1).tap()
                pg.wait_for_timeout(900)
                lk = pg.locator(".bookshelf .book-item").nth(1).locator("a.toc-link").first
                lk.scroll_into_view_if_needed()
                nav(pg, lambda: lk.tap(), 'lk.tap()', bad)
                ok4 = pg.url.endswith("lessons/W01.html")
                touch.append([scheme, ok1, ok2, ok3, ok4, mn, stacked])
                if not (ok1 and ok2 and ok3 and ok4) or errs:
                    bad.append(f"手機 {scheme} 展開 {ok1}（上下排列 {stacked}、字級 {mn}）切換 {ok2} 闔上 {ok3} 點章節 {ok4} 錯誤 {errs[:1]}")
                ctx.close()
            # 平板觸控：點一下在原地攤開，不超出視窗
            ctx = browser.new_context(viewport={"width": 768, "height": 1024}, has_touch=True)
            pg = ctx.new_page()
            pg.goto(base + "index.html")
            pg.locator(".bookshelf .book-toggle").nth(4).scroll_into_view_if_needed()
            pg.locator(".bookshelf .book-toggle").nth(4).tap()
            pg.wait_for_timeout(1300)
            info = pg.evaluate(SHELF_JS)
            sp = info["items"][4]["spread"]
            tab_ok = opened(pg) == [4] and sp[0] >= 0 and sp[2] <= info["vw"] and all(h == "ok" for h in hit_all(pg, ".bookshelf .book-item:nth-child(5) a.toc-link"))
            tab_open = opened(pg)
            ctx.close()
            if not tab_ok:
                bad.append(f"平板觸控 開啟 {tab_open} 攤開位置 {sp}")

            # Reduced motion：沒有轉場，但展開、目錄與導覽都可用
            ctx, pg = new_page(browser, base, motion="reduce")
            pg.goto(base + "index.html")
            pg.locator(".bookshelf .book-toggle").nth(3).hover()
            pg.wait_for_timeout(450)
            durs = pg.evaluate("""() => ['.book-obj','.book-hinge','.book-spread','.bc-text'].map(s => getComputedStyle(document.querySelectorAll(s)[3]).transitionDuration)""")
            rm_open = opened(pg) == [3] and pg.evaluate(SHELF_JS)["items"][3]["spreadOp"] > 0.99
            rm_hits = hit_all(pg, ".bookshelf .book-item:nth-child(4) a.toc-link")
            nav(pg, lambda: pg.locator(".bookshelf .book-item").nth(3).locator("a.toc-link").first.click(), 'pg.locator(".bookshelf .book-item").nth(3).locator("a.toc-link").first.click()', bad)
            rm_nav = pg.url.endswith("lessons/D01.html")
            ctx.close()
            rm_max = max(float(x.strip().rstrip("s")) for d in durs for x in d.split(","))
            if rm_max > 0.001 or not rm_open or any(h != "ok" for h in rm_hits) or not rm_nav:
                bad.append(f"reduced-motion 轉場 {durs} 展開 {rm_open} 點擊 {rm_hits} 前往 {rm_nav}")
            notes.append(f"手機 {touch}")
            return not bad, ("桌面與平板 × 深淺色，以實際滑鼠移動逐冊測試：移入後完整攤開（封面翻到 180°）、只開一冊、雙頁在書架與視窗內、"
                             "章節數與 curriculum 一致且每個章節連結都沒有被遮擋、學習階段按鈕未被遮住、書頁文字 ≥ 12px、書頁對比達 AA、翻開途中可見文字 ≥ 10px、"
                             "滑鼠移到左頁／右頁／章節時保持開啟、章節 hover 有回饋；切換書本（移到另一冊露出的封面、或被雙頁蓋住的書的書名）、離開後闔上並回到原姿勢；"
                             "點章節前往 M04、學習階段按鈕前往 #stage-01／#stage-05；鍵盤 Tab／Enter／Space／Tab 進章節／Esc（焦點回到書本）／Tab 離開後闔上／Enter 開章節；"
                             f"手機觸控展開（左右頁上下排列）、切換、闔上、點章節；平板觸控原地攤開；reduced-motion 轉場 {rm_max}s 仍可展開與點擊"
                             + ("；問題：" + "；".join(bad[:10]) if bad else ""))
        R.check("ST-25", "書本完整攤開：滑鼠移入、保持開啟、章節點擊、切換、闔上、鍵盤、觸控、reduced-motion、字級、對比、遮擋", open_books)

        # ---------- 截圖 ----------
        if shots:
            def screenshots():
                made = []
                for name, path, vp, scheme in (
                        ("site-home-desktop-light", "index.html", VIEWPORTS["desktop"], "light"),
                        ("site-home-desktop-dark", "index.html", VIEWPORTS["desktop"], "dark"),
                        ("site-home-mobile-light", "index.html", VIEWPORTS["mobile"], "light"),
                        ("site-chapter-desktop-light", "lessons/M04.html", VIEWPORTS["desktop"], "light"),
                        ("site-chapter-desktop-dark", "lessons/M04.html", VIEWPORTS["desktop"], "dark"),
                        ("site-chapter-xl-light", "lessons/P01.html", VIEWPORTS["desktop-xl"], "light"),
                        ("site-chapter-tablet-light", "lessons/M04.html", VIEWPORTS["tablet"], "light"),
                        ("site-chapter-mobile-dark", "lessons/M04.html", VIEWPORTS["mobile"], "dark"),
                        ("site-learn-desktop-light", "learn.html", VIEWPORTS["desktop"], "light"),
                        ("site-explore-desktop-dark", "explore.html", VIEWPORTS["desktop"], "dark"),
                        ("site-lab-desktop-light", "lab.html", VIEWPORTS["desktop"], "light")):
                    ctx, pg = new_page(browser, base, vp, scheme)
                    pg.goto(base + path)
                    pg.wait_for_timeout(200)
                    pg.screenshot(path=str(shots / f"{name}.png"))
                    made.append(name)
                    ctx.close()
                ctx, pg = new_page(browser, base, VIEWPORTS["desktop"])
                pg.goto(base + "lessons/M04.html")
                pg.locator("figure.code.has-lines").first.scroll_into_view_if_needed()
                pg.evaluate("window.scrollBy(0,-90)")
                pg.screenshot(path=str(shots / "site-code-block-light.png"))
                pg.keyboard.press("/")
                pg.fill("#search-input", "Model Binding")
                pg.wait_for_timeout(300)
                pg.screenshot(path=str(shots / "site-search-dialog-light.png"))
                ctx.close()
                made += ["site-code-block-light", "site-search-dialog-light", "site-mobile-drawer"]
                return True, f"{len(made)} 張：" + "、".join(made)
            R.check("ST-20", "截圖（首頁、章節、手機、深淺色、程式碼、搜尋、抽屜）", screenshots)
    finally:
        srv.shutdown()


def run_production(browser, site: Path, shots: Path | None, R: Runner):
    srv, base, outside = serve(site)
    pages = site_pages(site)
    try:
        def prod():
            """V1.0 Beta：正式站只含已發布文章（wiki front matter status: published），且所有發布功能可用。"""
            sys.path.insert(0, str(ROOT / "scripts"))
            import wikilib as W  # noqa: PLC0415
            arts = W.collect_articles(W.Paths(ROOT))
            published = sorted(a.id for a in arts if a.status == "published")
            unpublished = sorted(a.id for a in arts if a.status != "published")
            ctx, pg = new_page(browser, base)
            problems = []
            for p in pages:
                pg._errors.clear()
                r = pg.goto(base + p)
                if r.status != 200 or pg._errors:
                    problems.append(f"{p} {r.status} {pg._errors[:1]}")
                if pg.evaluate("document.documentElement.dataset.buildMode") != "production":
                    problems.append(f"{p} 模式不是 production")
                if pg.locator(".banner-preview").count():
                    problems.append(f"{p} 出現草稿橫幅")
                if pg.evaluate("!!document.querySelector('meta[name=robots][content*=noindex]')"):
                    problems.append(f"{p} 含 noindex")
            files_ok = (site / "index.html").is_file() and (site / ".nojekyll").is_file()
            lesson_files = sorted(f.stem for f in (site / "lessons").glob("*.html")) if (site / "lessons").is_dir() else []
            if lesson_files != published:
                problems.append(f"文章頁 {len(lesson_files)} ≠ 已發布 {len(published)}")
            leaked = [u for u in unpublished if (site / "lessons" / f"{u}.html").exists()]
            raw = "\n".join(f.read_text(encoding="utf-8", errors="ignore") for f in site.rglob("*") if f.suffix in (".html", ".js", ".json"))
            leaked += [u for u in unpublished if f"lessons/{u}.html" in raw]
            # 首頁書架：章節是連結且與已發布文章一致；實際點擊一章
            pg.goto(base + "index.html")
            toc = pg.evaluate("[...document.querySelectorAll('.bookshelf a.toc-link')].map(a => a.dataset.unit)")
            off = pg.locator(".bookshelf .toc-list li.is-off").count()
            pg.locator(".bookshelf .book-toggle").nth(1).hover()
            pg.wait_for_timeout(1300)
            try:
                with pg.expect_navigation(timeout=5000):
                    pg.locator(".bookshelf .book-item").nth(1).locator("a.toc-link").first.click()
                chapter_ok = pg.url.endswith("lessons/W01.html")
            except Exception:  # noqa: BLE001
                chapter_ok = False
            # 搜尋：可查到已發布文章，結果只連到已發布文章
            pg.goto(base + "index.html")
            pg.keyboard.press("/")
            pg.fill("#search-input", "Model Binding")
            pg.wait_for_timeout(300)
            hits = pg.evaluate("[...document.querySelectorAll('#search-results .search-hit')].map(a => a.getAttribute('href'))")
            bad_hits = [h for h in hits if h.split("/")[-1].replace(".html", "") not in published]
            # 知識庫與學習路線
            pg.goto(base + "explore.html")
            cards = pg.locator(".kb-card").count()
            empty = pg.is_visible(".empty-state")
            pg.goto(base + "learn.html")
            unit_links = pg.locator("a.unit-link").count()
            unit_off = pg.locator(".unit.is-off").count()
            ctx.close()
            n_lessons = sum(1 for x in published if not x.startswith("K-"))
            ok = (not problems and files_ok and not leaked and len(toc) == n_lessons and off == 0 and chapter_ok
                  and hits and not bad_hits and cards == len(published) and not empty and unit_links == n_lessons and unit_off == 0 and not outside)
            return ok, (f"正式站 {len(pages)} 頁（index.html、.nojekyll {files_ok}；無草稿橫幅與 noindex）；文章頁 {len(lesson_files)} 篇＝已發布 {len(published)} 篇，"
                        f"未發布外洩 {leaked[:3]}；書內章節連結 {len(toc)}（未發布 {off}），點擊第 2 冊第 1 章 → W01 {chapter_ok}；"
                        f"搜尋 Model Binding → {len(hits)} 筆，非已發布 {bad_hits[:3]}；知識庫 {cards} 篇（空狀態 {empty}）；學習路線單元連結 {unit_links}（未發布 {unit_off}）；"
                        f"問題 {problems[:5]}；跳出子路徑 {outside}")
        R.check("ST-21", "正式站（docs/）：只含已發布文章；書內章節、搜尋、知識庫、學習路線可用；無 noindex、有 .nojekyll", prod)
        if shots:
            def shot():
                ctx, pg = new_page(browser, base)
                pg.goto(base + "index.html")
                pg.screenshot(path=str(shots / "site-production-home-light.png"))
                ctx.close()
                return True, "site-production-home-light"
            R.check("ST-22", "正式站首頁截圖", shot)
    finally:
        srv.shutdown()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-shots", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from playwright.sync_api import sync_playwright
    import playwright
    shots = None if args.no_shots else ROOT / "reports" / "evidence" / "screenshots"
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    R = Runner()
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        version = browser.version
        print(f"預覽站（build/preview） @ {SUBPATH}")
        run_preview(browser, ROOT / "build" / "preview", shots, R)
        print(f"正式站（docs） @ {SUBPATH}")
        run_production(browser, ROOT / "docs", shots, R)
        browser.close()
    passed = sum(r["ok"] for r in R.results)
    result = {"name": "site-browser", "started": started, "result": "PASS" if passed == len(R.results) else "FAIL",
              "environment": {"playwright": getattr(playwright, "__version__", "unknown"), "chromium": version,
                              "subpath": SUBPATH, "viewports": VIEWPORTS},
              "passed": passed, "total": len(R.results), "checks": R.results,
              "note": "自動測試只涵蓋部分 WCAG 2.1 AA 準則（對比估算、焦點、鍵盤、語意結構），不代表完整符合 WCAG；未使用螢幕閱讀器實測。"}
    text = json.dumps(result, ensure_ascii=False, indent=1)
    text = text.replace(str(ROOT), "<ROOT>").replace(str(ROOT).replace("\\", "\\\\"), "<ROOT>")
    out = ROOT / "reports" / "evidence"
    (out / "site-browser-latest.json").write_text(text + "\n", encoding="utf-8")
    md = [f"# 網站瀏覽器測試（{result['result']}，{passed}/{len(R.results)}）", "",
          f"- 時間：{started}", f"- Chromium {version}；Playwright {result['environment']['playwright']}；子路徑 {SUBPATH}",
          f"- {result['note']}", "", "| ID | 項目 | 結果 | 說明 |", "|---|---|---|---|"]
    for r in R.results:
        md.append(f"| {r['id']} | {r['title']} | {'PASS' if r['ok'] else 'FAIL'} | {r['detail'].replace('|', '／')} |")
    (out / "site-browser-latest.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"結果：{result['result']} {passed}/{len(R.results)}")
    return 0 if result["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
