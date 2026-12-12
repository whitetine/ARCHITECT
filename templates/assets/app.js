/* ARCHITECT 網站前端（Vanilla JS，無第三方函式庫）。
 * 功能：主題切換、行動版抽屜導覽、本頁目錄高亮、返回頁首、程式碼複製、全文搜尋（bigram 索引）、知識庫篩選。
 * 所有功能在 JavaScript 停用時都有可用的替代（連結、原生 <details>、完整內容）。
 * 斷詞規則與 scripts/searchindex.py 一致（決策 P4-D5）。 */
(function () {
  "use strict";
  var doc = document;
  var root = doc.documentElement;
  var base = root.getAttribute("data-root") || "";
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var live = doc.getElementById("live-region");

  function announce(msg) {
    if (!live) return;
    live.textContent = "";
    window.setTimeout(function () { live.textContent = msg; }, 30);
  }

  /* ------------------------------------------------------------------ 主題 */
  var THEME_KEY = "architect-theme";
  function storedTheme() {
    try { return localStorage.getItem(THEME_KEY); } catch (e) { return null; }
  }
  function currentTheme() { return root.getAttribute("data-theme") === "dark" ? "dark" : "light"; }
  function syncThemeButtons() {
    var dark = currentTheme() === "dark";
    doc.querySelectorAll('[data-action="theme"]').forEach(function (btn) {
      btn.setAttribute("aria-pressed", dark ? "true" : "false");
      var label = dark ? "切換為淺色模式" : "切換為深色模式";
      btn.setAttribute("aria-label", label);
      btn.setAttribute("title", label);
    });
  }
  doc.querySelectorAll('[data-action="theme"]').forEach(function (btn) {
    btn.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem(THEME_KEY, next); } catch (e) { /* 無法儲存時只影響本頁 */ }
      syncThemeButtons();
      announce(next === "dark" ? "已切換為深色模式" : "已切換為淺色模式");
    });
  });
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    var onSystem = function (e) {
      if (!storedTheme()) { root.setAttribute("data-theme", e.matches ? "dark" : "light"); syncThemeButtons(); }
    };
    if (mq.addEventListener) mq.addEventListener("change", onSystem); else if (mq.addListener) mq.addListener(onSystem);
  }
  syncThemeButtons();

  /* ------------------------------------------------------------------ 焦點陷阱 */
  function focusables(container) {
    return Array.prototype.filter.call(
      container.querySelectorAll('a[href], button:not([disabled]), input, textarea, select, summary, [tabindex]:not([tabindex="-1"])'),
      function (el) {
        // 收合的 <details> 內除了 summary 以外都無法聚焦；Chromium 對其內容仍回傳 offsetParent，因此另外排除
        var closed = el.closest("details:not([open])");
        if (closed && !(el.tagName === "SUMMARY" && el.parentElement === closed)) return false;
        return el.getClientRects().length > 0 || el === doc.activeElement;
      });
  }
  function trapTab(e, container) {
    if (e.key !== "Tab") return;
    var items = focusables(container);
    if (!items.length) return;
    var first = items[0], last = items[items.length - 1];
    if (e.shiftKey && doc.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
  }

  /* ------------------------------------------------------------------ 抽屜導覽（行動版） */
  var drawer = doc.getElementById("sidenav");
  var overlay = doc.getElementById("drawer-overlay");
  var drawerTrigger = null;
  function drawerIsModal() { return window.matchMedia("(max-width: 1023px)").matches; }
  function openDrawer(trigger) {
    if (!drawer) return;
    drawerTrigger = trigger || null;
    drawer.classList.add("is-open");
    drawer.setAttribute("role", "dialog");
    drawer.setAttribute("aria-modal", "true");
    if (overlay) overlay.hidden = false;
    doc.querySelectorAll('[data-action="drawer"]').forEach(function (b) { b.setAttribute("aria-expanded", "true"); });
    doc.body.style.overflow = "hidden";
    var target = drawer.querySelector('[aria-current="page"]') || drawer.querySelector(".drawer-close");
    window.setTimeout(function () { if (target) target.focus(); }, 20);
  }
  function closeDrawer() {
    if (!drawer || !drawer.classList.contains("is-open")) return;
    drawer.classList.remove("is-open");
    drawer.removeAttribute("role");
    drawer.removeAttribute("aria-modal");
    if (overlay) overlay.hidden = true;
    doc.querySelectorAll('[data-action="drawer"]').forEach(function (b) { b.setAttribute("aria-expanded", "false"); });
    doc.body.style.overflow = "";
    if (drawerTrigger) drawerTrigger.focus();
  }
  doc.querySelectorAll('[data-action="drawer"]').forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (drawer && drawer.classList.contains("is-open")) closeDrawer(); else openDrawer(btn);
    });
  });
  doc.querySelectorAll('[data-action="drawer-close"]').forEach(function (btn) { btn.addEventListener("click", closeDrawer); });
  if (overlay) overlay.addEventListener("click", closeDrawer);
  if (drawer) {
    drawer.addEventListener("keydown", function (e) {
      if (!drawer.classList.contains("is-open")) return;
      if (e.key === "Escape") { e.preventDefault(); closeDrawer(); }
      else trapTab(e, drawer);
    });
    drawer.addEventListener("click", function (e) {
      if (e.target.closest("a[href]") && drawerIsModal()) closeDrawer();
    });
  }
  window.addEventListener("resize", function () { if (!drawerIsModal()) closeDrawer(); });

  /* ------------------------------------------------------------------ 本頁目錄高亮 */
  var tocLinks = Array.prototype.slice.call(doc.querySelectorAll(".toc-rail a[href^='#'], .toc-inline a[href^='#']"));
  var headings = [];
  tocLinks.forEach(function (a) {
    var el = doc.getElementById(decodeURIComponent(a.hash.slice(1)));
    if (el && headings.indexOf(el) < 0) headings.push(el);
  });
  var ticking = false;
  function updateToc() {
    ticking = false;
    var offset = (parseFloat(getComputedStyle(root).getPropertyValue("--header-h")) || 3.75) * 16 + 32;
    var active = null;
    for (var i = 0; i < headings.length; i++) {
      if (headings[i].getBoundingClientRect().top - offset <= 0) active = headings[i]; else break;
    }
    if (!active && headings.length) active = headings[0];
    tocLinks.forEach(function (a) {
      var on = active && decodeURIComponent(a.hash.slice(1)) === active.id;
      a.classList.toggle("is-active", !!on);
      if (on) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
    });
    if (toTop) toTop.classList.toggle("is-visible", window.scrollY > 600);
  }
  var toTop = doc.getElementById("to-top-float");
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; window.requestAnimationFrame(updateToc); }
  }, { passive: true });
  updateToc();

  /* ------------------------------------------------------------------ 返回頁首 */
  doc.querySelectorAll('[data-action="to-top"]').forEach(function (btn) {
    btn.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
      var target = doc.getElementById("main");
      if (target) target.focus({ preventScroll: true });
    });
  });

  /* ------------------------------------------------------------------ 程式碼複製 */
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (resolve, reject) {
      var ta = doc.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      doc.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = doc.execCommand("copy"); } catch (e) { ok = false; }
      doc.body.removeChild(ta);
      if (ok) resolve(); else reject(new Error("copy failed"));
    });
  }
  doc.addEventListener("click", function (e) {
    var btn = e.target.closest(".copy-btn");
    if (!btn) return;
    var fig = btn.closest(".code");
    var lines = fig ? fig.querySelectorAll("pre code .line") : [];
    var text = Array.prototype.map.call(lines, function (l) { return l.textContent; }).join("\n");
    var label = btn.querySelector(".copy-label");
    copyText(text).then(function () {
      btn.setAttribute("data-state", "done");
      if (label) label.textContent = "已複製";
      announce("已複製程式碼到剪貼簿");
    }, function () {
      btn.setAttribute("data-state", "error");
      if (label) label.textContent = "複製失敗";
      announce("無法存取剪貼簿，請手動選取程式碼複製");
    }).then(function () {
      window.setTimeout(function () { btn.removeAttribute("data-state"); if (label) label.textContent = "複製"; }, 2200);
    });
  });

  /* ------------------------------------------------------------------ 搜尋：斷詞與查詢 */
  var WORD = /[a-z0-9]+|[㐀-鿿豈-﫿぀-ヿ]+/g;
  var CJK = /[㐀-鿿豈-﫿぀-ヿ]/;
  function normalize(s) { return String(s || "").normalize("NFKC").toLowerCase(); }
  function tokenize(s) {
    var out = [], m, w, i;
    var text = normalize(s);
    WORD.lastIndex = 0;
    while ((m = WORD.exec(text)) !== null) {
      w = m[0];
      if (CJK.test(w.charAt(0))) {
        if (w.length === 1) out.push(w);
        else for (i = 0; i < w.length - 1; i++) out.push(w.substr(i, 2));
      } else out.push(w);
    }
    return out;
  }
  var indexPromise = null;
  function loadIndex() {
    if (window.ARCHITECT_SEARCH) return Promise.resolve(window.ARCHITECT_SEARCH);
    if (indexPromise) return indexPromise;
    indexPromise = new Promise(function (resolve, reject) {
      var s = doc.createElement("script");
      s.src = base + "assets/search-index.js";
      s.async = true;
      s.onload = function () { window.ARCHITECT_SEARCH ? resolve(window.ARCHITECT_SEARCH) : reject(new Error("empty")); };
      s.onerror = function () { indexPromise = null; reject(new Error("load")); };
      doc.head.appendChild(s);
    });
    return indexPromise;
  }
  function countIn(hay, needle, cap) {
    if (!needle) return 0;
    var n = 0, i = hay.indexOf(needle);
    while (i >= 0 && n < cap) { n++; i = hay.indexOf(needle, i + needle.length); }
    return n;
  }
  function runSearch(index, query) {
    var q = normalize(query).trim();
    var toks = tokenize(q).filter(function (t, i, a) { return a.indexOf(t) === i; });
    if (!toks.length) return { query: q, tokens: [], hits: [], blank: q.length === 0, invalid: q.length > 0 };
    var cand = null;
    toks.forEach(function (t) {
      var list = index.post[t];
      var set = {};
      if (list) list.forEach(function (d) { set[d] = true; });
      else if (t.length === 1 && CJK.test(t)) {          // 單一中文字：索引中沒有單字詞，改用全文比對
        index.docs.forEach(function (d, i) {
          if (normalize([d.t, d.s, d.h.join(" "), d.x].join(" ")).indexOf(t) >= 0) set[i] = true;
        });
      }
      if (cand === null) cand = set;
      else { var next = {}; Object.keys(cand).forEach(function (k) { if (set[k]) next[k] = true; }); cand = next; }
    });
    var hits = Object.keys(cand || {}).map(function (k) {
      var d = index.docs[+k];
      var id = d.id.toLowerCase(), title = normalize(d.t), tags = normalize(d.g.join(" ")),
          heads = normalize(d.h.join(" ")), sum = normalize(d.s), body = normalize(d.x);
      var score = 0;
      if (id === q) score += 120;
      if (title.indexOf(q) >= 0) score += 45;
      if (heads.indexOf(q) >= 0) score += 12;
      if (body.indexOf(q) >= 0) score += 6;
      toks.forEach(function (t) {
        if (title.indexOf(t) >= 0) score += 8;
        if (tags.indexOf(t) >= 0) score += 5;
        if (heads.indexOf(t) >= 0) score += 4;
        if (sum.indexOf(t) >= 0) score += 3;
        score += countIn(body, t, 10) * 0.6;
      });
      if (d.k === "lesson") score += 1;
      return { doc: d, score: score };
    });
    hits.sort(function (a, b) { return b.score - a.score || (a.doc.id < b.doc.id ? -1 : 1); });
    return { query: q, tokens: toks, hits: hits, blank: false, invalid: false };
  }
  function escapeRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
  function snippetNodes(text, q, toks) {
    var norm = text.toLowerCase();
    var at = q ? norm.indexOf(q) : -1;
    var i;
    for (i = 0; at < 0 && i < toks.length; i++) at = norm.indexOf(toks[i]);
    if (at < 0) at = 0;
    var start = Math.max(0, at - 32), end = Math.min(text.length, at + 96);
    var piece = (start > 0 ? "…" : "") + text.slice(start, end) + (end < text.length ? "…" : "");
    var terms = (q && norm.indexOf(q) >= 0 ? [q] : toks).filter(function (t) { return t.length > 1 || CJK.test(t); });
    var frag = doc.createDocumentFragment();
    if (!terms.length) { frag.appendChild(doc.createTextNode(piece)); return frag; }
    var re = new RegExp("(" + terms.map(escapeRe).join("|") + ")", "gi");
    // 以只轉小寫的字串比對位置（NFKC 可能改變長度，例如「…」→「...」，會讓標記錯位）
    var last = 0, m, pnorm = piece.toLowerCase();
    while ((m = re.exec(pnorm)) !== null) {
      if (m[0].length === 0) { re.lastIndex++; continue; }
      frag.appendChild(doc.createTextNode(piece.slice(last, m.index)));
      var mark = doc.createElement("mark");
      mark.textContent = piece.slice(m.index, m.index + m[0].length);
      frag.appendChild(mark);
      last = m.index + m[0].length;
    }
    frag.appendChild(doc.createTextNode(piece.slice(last)));
    return frag;
  }
  function renderHits(list, result, limit, idPrefix) {
    list.textContent = "";
    result.hits.slice(0, limit).forEach(function (h, i) {
      var d = h.doc;
      var li = doc.createElement("li");
      li.setAttribute("role", "presentation");
      var a = doc.createElement("a");
      a.className = "search-hit";
      a.href = base + d.u;
      a.id = idPrefix + i;
      a.setAttribute("role", "option");
      var top = doc.createElement("span");
      top.className = "sh-top";
      var title = doc.createElement("span");
      title.className = "sh-title";
      title.textContent = d.t;
      var id = doc.createElement("span");
      id.className = "sh-id";
      id.textContent = d.id;
      var cat = doc.createElement("span");
      cat.className = "badge";
      cat.textContent = d.c + (d.k === "lesson" ? " · 課程單元" : " · 概念頁");
      // Phase 4.2：課程單元顯示單元編號；概念頁的內部 ID（K-…）不顯示
      if (d.k === "lesson") top.appendChild(id);
      top.appendChild(title); top.appendChild(cat);
      var snip = doc.createElement("span");
      snip.className = "sh-snippet";
      var source = d.x || d.s;
      var nq = result.query;
      if (normalize(d.s).indexOf(nq) >= 0 && normalize(d.x).indexOf(nq) < 0) source = d.s;
      snip.appendChild(snippetNodes(source, nq, result.tokens));
      a.appendChild(top); a.appendChild(snip);
      li.appendChild(a);
      list.appendChild(li);
    });
  }
  function statusText(index, result, shown) {
    if (!index.docs.length) return index.mode === "production"
      ? "正式站目前沒有已發布的文章，因此沒有可搜尋的內容。文章經使用者審核發布後才會出現在這裡。"
      : "目前沒有可搜尋的文章。";
    if (result.blank) return "輸入關鍵字，例如：MVC、封裝、Model Binding、DbContext。";
    if (result.invalid) return "請輸入中文、英文或數字；只有符號無法搜尋。";
    if (!result.hits.length) return "找不到「" + result.query + "」。請改用其他關鍵字，或檢查拼字。";
    return "找到 " + result.hits.length + " 篇" + (shown < result.hits.length ? "，顯示前 " + shown + " 篇" : "") + "。";
  }

  /* ------------------------------------------------------------------ 搜尋對話框 */
  var dialog = doc.getElementById("search-dialog");
  var input = doc.getElementById("search-input");
  var results = doc.getElementById("search-results");
  var status = doc.getElementById("search-status");
  var fullLink = doc.getElementById("search-full");
  var lastTrigger = null, activeIndex = -1, debounce = null;
  function setActive(i) {
    var items = results ? results.querySelectorAll(".search-hit") : [];
    if (!items.length) { activeIndex = -1; input.removeAttribute("aria-activedescendant"); return; }
    activeIndex = (i + items.length) % items.length;
    Array.prototype.forEach.call(items, function (el, k) {
      el.classList.toggle("is-active", k === activeIndex);
      el.setAttribute("aria-selected", k === activeIndex ? "true" : "false");
    });
    input.setAttribute("aria-activedescendant", items[activeIndex].id);
    items[activeIndex].scrollIntoView({ block: "nearest" });
  }
  function doDialogSearch() {
    var q = input.value;
    if (fullLink) fullLink.href = base + "search.html" + (q.trim() ? "?q=" + encodeURIComponent(q.trim()) : "");
    loadIndex().then(function (index) {
      var r = runSearch(index, q);
      renderHits(results, r, 12, "sr-");
      status.textContent = statusText(index, r, Math.min(12, r.hits.length));
      activeIndex = -1;
      input.removeAttribute("aria-activedescendant");
      input.setAttribute("aria-expanded", r.hits.length ? "true" : "false");
    }, function () {
      results.textContent = "";
      status.textContent = "搜尋索引載入失敗。請重新整理頁面；若仍失敗，可從「學習路線」或「知識庫」頁瀏覽文章。";
    });
  }
  function openSearch(trigger) {
    if (!dialog) return;
    lastTrigger = trigger || doc.activeElement;
    dialog.hidden = false;
    doc.body.style.overflow = "hidden";
    input.focus();
    input.select();
    status.textContent = "載入搜尋索引中…";
    doDialogSearch();
  }
  function closeSearch() {
    if (!dialog || dialog.hidden) return;
    dialog.hidden = true;
    doc.body.style.overflow = "";
    if (lastTrigger && lastTrigger.focus) lastTrigger.focus();
  }
  doc.querySelectorAll('[data-action="search"]').forEach(function (btn) {
    btn.addEventListener("click", function (e) { e.preventDefault(); openSearch(btn); });
  });
  doc.querySelectorAll('[data-action="search-close"]').forEach(function (btn) { btn.addEventListener("click", closeSearch); });
  if (dialog) {
    dialog.addEventListener("click", function (e) { if (e.target === dialog) closeSearch(); });
    dialog.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { e.preventDefault(); closeSearch(); return; }
      if (e.target === input && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
        e.preventDefault();
        setActive(activeIndex + (e.key === "ArrowDown" ? 1 : -1));
        return;
      }
      if (e.target === input && e.key === "Enter") {
        var items = results.querySelectorAll(".search-hit");
        if (items.length) { e.preventDefault(); (items[activeIndex >= 0 ? activeIndex : 0]).click(); }
        return;
      }
      trapTab(e, dialog.querySelector(".search-panel"));
    });
    input.addEventListener("input", function () {
      window.clearTimeout(debounce);
      debounce = window.setTimeout(doDialogSearch, 90);
    });
  }
  var isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
  doc.querySelectorAll("[data-shortcut-label]").forEach(function (k) { k.textContent = isMac ? "⌘ K" : "Ctrl K"; });
  doc.addEventListener("keydown", function (e) {
    var t = e.target;
    var typing = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable);
    if ((e.key === "k" || e.key === "K") && (e.ctrlKey || e.metaKey)) { e.preventDefault(); openSearch(); return; }
    if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); openSearch(); }
  });

  /* ------------------------------------------------------------------ 搜尋頁 */
  var pageForm = doc.getElementById("search-page-form");
  if (pageForm) {
    var pageInput = doc.getElementById("search-page-input");
    var pageList = doc.getElementById("search-page-results");
    var pageStatus = doc.getElementById("search-page-status");
    var render = function (q) {
      pageStatus.textContent = "搜尋中…";
      loadIndex().then(function (index) {
        var r = runSearch(index, q);
        renderHits(pageList, r, 200, "sp-");
        pageStatus.textContent = statusText(index, r, r.hits.length);
      }, function () {
        pageList.textContent = "";
        pageStatus.textContent = "搜尋索引載入失敗。請重新整理頁面，或改由「學習路線」與「知識庫」瀏覽。";
      });
    };
    var params = new URLSearchParams(window.location.search);
    pageInput.value = params.get("q") || "";
    render(pageInput.value);
    pageForm.addEventListener("submit", function (e) {
      e.preventDefault();
      var q = pageInput.value.trim();
      var url = window.location.pathname + (q ? "?q=" + encodeURIComponent(q) : "");
      window.history.replaceState(null, "", url);
      render(q);
    });
  }

  /* ------------------------------------------------------------------ 知識庫篩選 */
  var kbInput = doc.getElementById("kb-filter");
  if (kbInput) {
    var cards = Array.prototype.slice.call(doc.querySelectorAll(".kb-card"));
    var kindBtns = Array.prototype.slice.call(doc.querySelectorAll(".filter-btn[data-kind]"));
    var kbCount = doc.getElementById("kb-count");
    var kbEmpty = doc.getElementById("kb-empty");
    var kind = "all";
    var apply = function () {
      var terms = normalize(kbInput.value).split(/\s+/).filter(Boolean);
      var shown = 0;
      cards.forEach(function (c) {
        var hay = normalize(c.getAttribute("data-search"));
        var ok = (kind === "all" || c.getAttribute("data-kind") === kind) &&
          terms.every(function (t) { return hay.indexOf(t) >= 0; });
        c.hidden = !ok;
        if (ok) shown++;
      });
      doc.querySelectorAll(".kb-section").forEach(function (sec) {
        sec.hidden = !sec.querySelector(".kb-card:not([hidden])");
      });
      if (kbEmpty) kbEmpty.hidden = shown !== 0;
      if (kbCount) kbCount.textContent = "顯示 " + shown + " / " + cards.length + " 篇";
    };
    kbInput.addEventListener("input", apply);
    kindBtns.forEach(function (b) {
      b.addEventListener("click", function () {
        kind = b.getAttribute("data-kind");
        kindBtns.forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); });
        apply();
      });
    });
    apply();
  }

  /* ------------------------------------------------------------------ 首頁書架：翻開書本（Design V3.0）
   * 一次只開一冊。滑鼠：移入（短暫延遲）攤開，離開整本書（含攤開的頁面）後延遲闔上，避免經過縫隙時閃爍。
   * 觸控與鍵盤：按 button.book-toggle 翻開／闔上；Esc 或「闔上」按鈕闔上並把焦點還給書本；
   * 焦點在書內時不會自動闔上。闔上的頁面設為 inert，不能聚焦也不能點擊。 */
  var shelf = doc.querySelector(".bookshelf");
  if (shelf) {
    var books = Array.prototype.slice.call(shelf.querySelectorAll(".book-item"));
    var openItem = null, openTimer = 0, closeTimer = 0;
    var OPEN_DELAY = 140, CLOSE_DELAY = 300, CLOSE_ANIM = reduceMotion ? 0 : 900;
    var stackedMq = window.matchMedia("(max-width: 639px)");
    var tg = function (li) { return li.querySelector(".book-toggle"); };
    var sp = function (li) { return li.querySelector(".book-spread"); };
    var place = function (li) {
      li.style.setProperty("--shift", "0px");
      if (stackedMq.matches) return;
      var w = sp(li).offsetWidth;
      var s = shelf.getBoundingClientRect(), b = tg(li).getBoundingClientRect();
      var left = b.left + b.width / 2 - w / 2;
      var min = s.left, max = Math.max(min, s.right - w);
      var target = Math.min(Math.max(left, min), max);
      li.style.setProperty("--shift", Math.round(target - left) + "px");
    };
    var closeBook = function (li, focusBack) {
      if (!li || !li.classList.contains("is-open")) return;
      var spread = sp(li);
      var hadFocus = spread.contains(doc.activeElement);
      li.classList.remove("is-open");
      li.classList.add("is-closing");
      li.removeAttribute("data-pin");
      spread.setAttribute("inert", "");
      tg(li).setAttribute("aria-expanded", "false");
      if (focusBack || hadFocus) tg(li).focus({ preventScroll: true });
      window.clearTimeout(li._closing);
      li._closing = window.setTimeout(function () { li.classList.remove("is-closing"); }, CLOSE_ANIM);
      if (openItem === li) openItem = null;
    };
    var openBook = function (li, how) {
      window.clearTimeout(closeTimer);
      window.clearTimeout(openTimer);
      if (openItem === li) { if (how !== "hover") li.setAttribute("data-pin", how); return; }
      if (openItem) closeBook(openItem, false);
      place(li);
      window.clearTimeout(li._closing);
      li.classList.remove("is-closing");
      li.classList.add("is-open");
      if (how !== "hover") li.setAttribute("data-pin", how);
      sp(li).removeAttribute("inert");
      tg(li).setAttribute("aria-expanded", "true");
      openItem = li;
    };
    books.forEach(function (li) {
      var hovering = function (e) { return e.pointerType === "mouse" && !stackedMq.matches; };
      li.addEventListener("pointerenter", function (e) {
        if (!hovering(e)) return;
        if (openItem === li) { window.clearTimeout(closeTimer); return; }
        if (li.hasAttribute("data-suppress")) return;
        window.clearTimeout(openTimer);
        openTimer = window.setTimeout(function () { openBook(li, "hover"); }, OPEN_DELAY);
      });
      li.addEventListener("pointerleave", function (e) {
        if (!hovering(e)) return;
        li.removeAttribute("data-suppress");
        window.clearTimeout(openTimer);
        if (openItem !== li || li.hasAttribute("data-pin")) return;
        window.clearTimeout(closeTimer);
        closeTimer = window.setTimeout(function () { closeBook(li, false); }, CLOSE_DELAY);
      });
      tg(li).addEventListener("click", function (e) {
        if (li.classList.contains("is-open")) {
          closeBook(li, true);
          li.setAttribute("data-suppress", "");   // 剛手動闔上：滑鼠離開前不再因移入而翻開
        } else {
          openBook(li, e.detail === 0 ? "key" : "click");
          if (stackedMq.matches) li.scrollIntoView({ block: "nearest", behavior: reduceMotion ? "auto" : "smooth" });
        }
      });
      li.querySelector(".book-close").addEventListener("click", function () {
        closeBook(li, true);
        li.setAttribute("data-suppress", "");
      });
      sp(li).addEventListener("focusin", function () { if (openItem === li) li.setAttribute("data-pin", "key"); });
      li.addEventListener("focusout", function () {
        window.setTimeout(function () {
          if (openItem === li && !li.contains(doc.activeElement) && !li.matches(":hover")) closeBook(li, false);
        }, 0);
      });
    });
    doc.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || !openItem) return;
      if (doc.querySelector("dialog[open]")) return;
      closeBook(openItem, true);
    });
    // 點書本以外的地方闔上。用 click（不是 pointerdown）：手機上先闔上會讓版面在手指放開前移動，點擊就落空。
    // 點另一冊書由該冊的 toggle 負責切換。
    doc.addEventListener("click", function (e) {
      if (openItem && !openItem.contains(e.target) && !(e.target.closest && e.target.closest(".book-toggle"))) closeBook(openItem, false);
    });
    window.addEventListener("resize", function () { if (openItem) place(openItem); });
  }
})();
