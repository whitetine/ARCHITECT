/* ARCHITECT Knowledge Graph（Phase 5.7；5.7R 改版）：SVG + Vanilla JavaScript，無第三方套件。
 * 資料：assets/graph.json（schema v2，scripts/build.py 由 chapters.yaml、curriculum、front matter、backlinks 產生）。
 * 三種檢視：
 *   焦點（focus，預設）：以一頁為中心，左＝建議先學、右＝學完可接著學、上下＝相關；可展開第二層。
 *   學習路徑（path）：只用「建議先學」關聯，分欄顯示先備 → 目前 → 後續。
 *   全覽（atlas）：章節 → 冊 → 頁面；關聯線只在滑過或選取時畫出。
 * 同一對頁面之間的多種關聯（先修、相關、內文連結）合併成一條線，依「先修 → 相關 → 內文連結」取最強的一種畫出，
 * 其餘列為「原因」；「屬於哪一冊」以分組表示，不畫線。graph.json 的語意資料不刪減。
 * 文字一律以 textContent 寫入；不執行字串程式碼，也不把字串當成 HTML 解析。
 */
(function () {
  "use strict";
  var root = document.getElementById("kg");
  if (!root) return;
  var NS = "http://www.w3.org/2000/svg";
  var TYPE_LABEL = { chapter: "章節", volume: "冊", lesson: "課程單元", concept: "概念頁" };
  var GROUP_LABEL = { prereq: "建議先學", next: "學完可接著學", related: "相關", links: "只有內文連結", children: "包含", second: "第二層" };
  var LABEL_PX = 14, CENTER_PX = 16, ZONE_PX = 14;
  var KMIN = 12 / 14 + 0.001;   // 縮放下限：名稱（14px）實際渲染不小於 12px（AGENTS §9 圖解文字原則）
  var R = { chapter: 13, volume: 11, lesson: 8, concept: 9 };
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
  var prefix = document.documentElement.getAttribute("data-root") || "";
  var svg = root.querySelector(".kg-svg"), view = svg.querySelector(".kg-view");
  var gZones = view.querySelector(".kg-zones"), gEdges = view.querySelector(".kg-edges"), gNodes = view.querySelector(".kg-nodes");
  var canvas = root.querySelector(".kg-canvas");
  var detail = root.querySelector("[data-kg-detail]"), status = root.querySelector("[data-kg-status]");
  var search = root.querySelector("#kg-search"), results = root.querySelector("[data-kg-results]");
  var searchStatus = root.querySelector("[data-kg-search-status]");
  var data, byId = {}, order = {}, pairs = {}, adj = {}, parentOf = {}, childrenOf = {};
  var T = { x: 0, y: 0, k: 1 }, fitK = 1, tall = false;
  var st = { view: "focus", center: null, back: [], expand: false, whole: false, allPrereq: false, collapsed: {}, selected: null, hover: null };
  var nodeEls = {}, focusId = null, atlasBuilt = false, measureEl = null;

  function el(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function h(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined && text !== null) e.textContent = text; return e; }
  function norm(s) { return String(s || "").normalize("NFKC").toLowerCase(); }
  function nameOf(n) { return n.type === "volume" ? n.label + "：" + n.title : (n.type === "chapter" && n.title !== n.label ? n.label + "：" + n.title : n.title); }
  function isPage(n) { return n.type === "lesson" || n.type === "concept"; }
  function key(a, b) { return a < b ? a + "|" + b : b + "|" + a; }
  function other(p, id) { return p.a === id ? p.b : p.a; }
  function checked(sel) { return Array.prototype.map.call(root.querySelectorAll(sel + ":checked"), function (x) { return x.value; }); }
  function relOn(t) { var box = root.querySelector('[data-kg-rel][value="' + t + '"]'); return box ? box.checked : t !== "backlink"; }
  function chapterOn(id) { var box = root.querySelector('[data-kg-chapter="' + id + '"]'); return box ? box.checked : true; }
  function visible(id) { var n = byId[id]; return !!n && chapterOn(n.chapter); }
  function animate() { return !(reduce && reduce.matches); }

  // ------------------------------------------------------------------ 載入與索引
  fetch(prefix + "assets/graph.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(init).catch(function () {
      root.classList.add("is-failed");
      status.textContent = "無法載入圖譜資料；請改用下方的關聯清單。";
    });

  function init(d) {
    var t0 = performance.now();
    data = d;
    data.nodes.forEach(function (n, i) { byId[n.id] = n; order[n.id] = i; adj[n.id] = []; });
    data.edges.forEach(function (e) {
      if (!byId[e.from] || !byId[e.to]) return;
      if (e.type === "belongs-to") { parentOf[e.from] = e.to; (childrenOf[e.to] = childrenOf[e.to] || []).push(e.from); return; }
      var k = key(e.from, e.to), p = pairs[k];
      if (!p) { p = pairs[k] = { a: e.from, b: e.to, prereq: null, related: false, mutual: false, links: [], cross: false }; adj[e.from].push(k); adj[e.to].push(k); }
      if (e.type === "prerequisite") p.prereq = { from: e.from, to: e.to };
      else if (e.type === "related") { p.related = true; p.mutual = p.mutual || !!e.mutual; }
      else if (e.type === "backlink") p.links.push({ from: e.from, to: e.to });
      if (e.cross_chapter) p.cross = true;
    });
    buildChapterFilter();
    root.querySelectorAll(".kg-filters input").forEach(function (cb) { cb.addEventListener("change", onFilter); });
    var first = data.nodes.filter(isPage)[0] || data.nodes[0];
    var hash = parseHash();
    st.center = hash.id && byId[hash.id] ? hash.id : (first && first.id);
    setView(hash.view || "focus", false);
    root.classList.add("is-ready");
    root.setAttribute("data-render-ms", String(Math.round(performance.now() - t0)));
  }
  function parseHash() {
    var m = /^#(focus|path|atlas)(?:=(.+))?$/.exec(location.hash || "");
    return m ? { view: m[1], id: m[2] ? decodeURIComponent(m[2]) : null } : {};
  }
  function writeHash() {
    var hsh = "#" + st.view + (st.view !== "atlas" && st.center ? "=" + encodeURIComponent(st.center) : "");
    if (history.replaceState) history.replaceState(null, "", hsh);
  }
  function buildChapterFilter() {
    var box = root.querySelector("[data-kg-filter=chapter]");
    if (!box) return;
    (data.chapters || []).forEach(function (c) {
      var lab = h("label", "kg-check"), cb = h("input");
      cb.type = "checkbox"; cb.checked = true; cb.value = c.id; cb.setAttribute("data-kg-chapter", c.id);
      lab.appendChild(cb); lab.appendChild(h("span", null, c.title && c.title !== c.label ? c.label + "：" + c.title : c.label));
      box.appendChild(lab);
    });
  }
  function onFilter() {
    if (!visible(st.center)) { var f = data.nodes.filter(function (n) { return isPage(n) && visible(n.id); })[0]; if (f) st.center = f.id; }
    atlasBuilt = false;
    render();
  }

  // ------------------------------------------------------------------ 關聯（以節點對合併）
  function pairKind(p) {
    if (p.prereq && relOn("prerequisite")) return "prerequisite";
    if (p.related && relOn("related")) return "related";
    if (p.links.length && relOn("backlink")) return "backlink";
    return null;
  }
  function groupOf(p, id, ignoreFilter) {
    var k = ignoreFilter ? (p.prereq ? "prerequisite" : p.related ? "related" : p.links.length ? "backlink" : null) : pairKind(p);
    if (!k) return null;
    if (k === "prerequisite") return p.prereq.to === id ? "prereq" : "next";
    return k === "related" ? "related" : "links";
  }
  function reasons(p, id) {    // 相對於 id，這一對頁面為什麼相連
    var out = [], o = other(p, id), on = byId[o];
    if (p.prereq) out.push(p.prereq.to === id ? "建議先學它" : "它建議先學這一頁");
    if (p.related) out.push(p.mutual ? "互相列為相關" : "列為相關");
    p.links.forEach(function (l) { out.push(l.from === id ? "這一頁的內文提到它" : "它的內文提到這一頁"); });
    if (p.cross && on) out.push("跨章節");
    return out;
  }
  function groupsFor(id, ignoreFilter) {
    var g = { prereq: [], next: [], related: [], links: [], children: [] };
    (adj[id] || []).forEach(function (k) {
      var p = pairs[k], o = other(p, id);
      if (!ignoreFilter && !visible(o)) return;
      var grp = groupOf(p, id, ignoreFilter);
      if (grp) g[grp].push(o);
    });
    (childrenOf[id] || []).forEach(function (c) { if (ignoreFilter || visible(c)) g.children.push(c); });
    Object.keys(g).forEach(function (k) {
      g[k].sort(function (a, b) {
        var ta = byId[a].type === "lesson" ? 0 : 1, tb = byId[b].type === "lesson" ? 0 : 1;
        return ta - tb || order[a] - order[b];
      });
    });
    return g;
  }

  // ------------------------------------------------------------------ 檢視切換
  function setView(v, announce) {
    st.view = v;
    root.setAttribute("data-view", v);
    root.querySelectorAll("[data-kg-view]").forEach(function (t) {
      var on = t.getAttribute("data-kg-view") === v;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
    });
    root.querySelector("#kg-stage").setAttribute("aria-labelledby", "kg-tab-" + v);
    root.querySelectorAll("[data-kg-pane]").forEach(function (p) { p.hidden = p.getAttribute("data-kg-pane") !== v; });
    root.querySelectorAll("[data-kg-desc]").forEach(function (p) { p.hidden = p.getAttribute("data-kg-desc") !== v; });
    render();
    if (announce) status.textContent = status.textContent;
  }
  function render() {
    if (st.view === "focus") renderFocus(true);
    else if (st.view === "path") renderPath();
    else renderAtlas();
    renderDetail(st.view === "atlas" ? st.selected : st.center);
    writeHash();
  }
  function setCenter(id, opts) {
    if (!byId[id]) return;
    if (st.center && st.center !== id && !(opts && opts.noHistory)) st.back.push(st.center);
    st.center = id;
    if (st.view === "atlas") { st.selected = id; highlightAtlas(); renderDetail(id); writeHash(); return; }
    render();
  }

  // ------------------------------------------------------------------ 焦點檢視：版面（建置後才量文字寬度，避免名稱重疊）
  function measure(text, px, bold) {
    if (!measureEl) { measureEl = el("text", { "class": "kg-measure", x: -9999, y: -9999 }); svg.appendChild(measureEl); }
    measureEl.setAttribute("font-size", px); measureEl.setAttribute("font-weight", bold ? 700 : 500);
    measureEl.textContent = text;
    try { return measureEl.getComputedTextLength(); } catch (e) { return text.length * px; }
  }
  function focusLayout(center) {
    var g = groupsFor(center), items = [], zones = [], edges = [];
    var cw = canvas.clientWidth || 800;
    tall = cw < 640;
    root.setAttribute("data-layout", tall ? "tall" : "wide");
    var shown = {}; shown[center] = 1;
    function add(id, x, y, ring, side, parent) { items.push({ id: id, x: x, y: y, ring: ring, side: side, parent: parent }); shown[id] = 1; }
    function lw(id, px) { return Math.min(260, measure(byId[id].title, px || LABEL_PX)) + 8; }
    // 第二層：一階頁面的先修／相關鄰居（不含已顯示的）
    var second = [];
    if (st.expand) {
      ["prereq", "next", "related", "links", "children"].forEach(function (grp) {
        g[grp].forEach(function (id) {
          var gg = groupsFor(id);
          ["prereq", "next", "related"].forEach(function (k2) {
            gg[k2].forEach(function (o) {
              if (o === center || g.prereq.concat(g.next, g.related, g.links, g.children).indexOf(o) >= 0) return;
              if (second.some(function (s) { return s.id === o; })) return;
              if (second.length < 30) second.push({ id: o, parent: id });
            });
          });
        });
      });
    }
    if (tall) {
      // 手機：一欄由上而下；名稱在圓點右側，畫布高度隨內容增加，不需要平移
      var y = 0, X = 34, maxW = cw - X - 40;
      var section = function (grp, list, ring) {
        if (!list.length) return;
        y += 18;
        zones.push({ text: GROUP_LABEL[grp] + "（" + list.length + "）", x: 6, y: y, anchor: "start" });
        y += 26;
        list.forEach(function (id) { add(id, X, y, ring, "right", null); y += 40; });
      };
      section("prereq", g.prereq, 1);
      y += 24; add(center, X, y, 0, "right", null); var cy = y; y += 46;
      section("next", g.next, 1); section("related", g.related, 1); section("links", g.links, 1); section("children", g.children, 1);
      if (second.length) section("second", second.map(function (s) { return s.id; }), 2);
      second.forEach(function (s) { var it = items.filter(function (i) { return i.id === s.id; })[0]; if (it) it.parent = s.parent; });
      return { items: items, zones: zones, center: center, groups: g, second: second, maxLabel: maxW, bounds: { x0: 0, y0: 0, x1: cw - 20, y1: y + 10 }, cy: cy };
    }
    // 桌面：中心在 (0,0)；左欄＝建議先學、右欄＝學完可接著學、上下列＝相關與其他
    var maxSide = 0;
    g.prereq.concat(g.next).forEach(function (id) { maxSide = Math.max(maxSide, lw(id)); });
    var COL = Math.max(200, Math.min(320, cw / 2 - Math.min(maxSide, 220) - 40));
    var ROW = 44;
    var stack = function (list, x, side) {
      var h0 = -(list.length - 1) * ROW / 2;
      list.forEach(function (id, i) { add(id, x, h0 + i * ROW, 1, side, null); });
      if (list.length) zones.push({ text: GROUP_LABEL[side === "left" ? "prereq" : "next"], x: x, y: h0 - 34, anchor: side === "left" ? "end" : "start", dx: side === "left" ? 10 : -10 });
    };
    stack(g.prereq, -COL, "left");
    stack(g.next, COL, "right");
    add(center, 0, 0, 0, "center", null);
    // 上下列：寬度不超過兩欄之間，超過就換列
    var maxRow = Math.max(2 * COL - 70, cw - 120);
    var rowStart = Math.max(120, Math.max(g.prereq.length, g.next.length) * ROW / 2 + 70);
    var rows = function (list, dir, startY, ring, title) {
      if (!list.length) return startY;
      var lines = [[]], wsum = [0];
      list.forEach(function (id) {
        var w = lw(id) + 22, L = lines.length - 1;
        if (wsum[L] + w > maxRow && lines[L].length) { lines.push([]); wsum.push(0); L++; }
        lines[L].push({ id: id, w: w }); wsum[L] += w;
      });
      var yy = startY;
      lines.forEach(function (line, li) {
        var x = -wsum[li] / 2;
        line.forEach(function (it) { add(it.id, x + it.w / 2, yy, ring, dir < 0 ? "top" : "bottom", null); x += it.w; });
        if (li === 0 && title) zones.push({ text: title, x: -maxRow / 2 - 14, y: yy + 4, anchor: "end" });
        yy += dir * 66;
      });
      return yy;
    };
    var rel = g.related, half = Math.ceil(rel.length / 2);
    var topList = rel.slice(0, half), botList = rel.slice(half).concat(g.children);
    var yTop = rows(topList, -1, -rowStart, 1, topList.length ? "相關" : "");
    var yBot = rows(botList, 1, rowStart, 1, botList.length ? (rel.length > half ? "相關" : GROUP_LABEL.children) : "");
    yBot = rows(g.links, 1, yBot + (g.links.length ? 10 : 0), 1, g.links.length ? GROUP_LABEL.links : "");
    if (second.length) {
      var top2 = second.filter(function (s, i) { return i % 2 === 0; }), bot2 = second.filter(function (s, i) { return i % 2 === 1; });
      rows(top2.map(function (s) { return s.id; }), -1, yTop - 24, 2, "第二層");
      rows(bot2.map(function (s) { return s.id; }), 1, yBot + 24, 2, "第二層");
      second.forEach(function (s) { var it = items.filter(function (i) { return i.id === s.id; })[0]; if (it) it.parent = s.parent; });
    }
    var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    items.forEach(function (it) {
      var w = lw(it.id) + 20;
      var l = it.side === "left" ? it.x - w : it.side === "right" ? it.x - 14 : it.x - w / 2;
      var r = it.side === "left" ? it.x + 14 : it.side === "right" ? it.x + w : it.x + w / 2;
      x0 = Math.min(x0, l); x1 = Math.max(x1, r); y0 = Math.min(y0, it.y - 34); y1 = Math.max(y1, it.y + 34);
    });
    zones.forEach(function (z) {
      y0 = Math.min(y0, z.y - 18);
      var zw = measure(z.text, ZONE_PX, true) + 12, zx = z.x + (z.dx || 0);
      if (z.anchor === "end") x0 = Math.min(x0, zx - zw); else x1 = Math.max(x1, zx + zw);
    });
    var hw = Math.max(-x0, x1); x0 = -hw; x1 = hw;     // 中心頁固定在畫面正中
    return { items: items, zones: zones, center: center, groups: g, second: second, bounds: { x0: x0, y0: y0, x1: x1, y1: y1 } };
  }

  // ------------------------------------------------------------------ 焦點檢視：繪製
  function renderFocus(refit) {
    var t0 = performance.now();
    var L = focusLayout(st.center);
    var old = {};
    Object.keys(nodeEls).forEach(function (id) { old[id] = nodeEls[id]; });
    gZones.textContent = ""; gEdges.textContent = "";
    var keep = {};
    L.items.forEach(function (it) {
      var n = byId[it.id], g = old[it.id];
      if (!g) g = makeNode(n);
      keep[it.id] = 1;
      g._it = it;
      var isC = it.id === L.center;
      g.classList.toggle("is-center", isC);
      g.classList.toggle("is-second", it.ring === 2);
      var label = g._label;
      label.setAttribute("font-size", isC ? CENTER_PX : LABEL_PX);
      label.setAttribute("font-weight", isC ? 700 : 500);
      var txt = n.title;
      var max = tall ? (L.maxLabel || 260) : 260;
      if (measure(txt, isC ? CENTER_PX : LABEL_PX, isC) > max) {
        while (txt.length > 4 && measure(txt + "…", isC ? CENTER_PX : LABEL_PX, isC) > max) txt = txt.slice(0, -1);
        txt += "…";
      }
      label.textContent = txt;
      var side = tall ? "right" : it.side, r = (isC ? 13 : R[n.type]);
      if (side === "left") { label.setAttribute("text-anchor", "end"); label.setAttribute("x", -r - 8); label.setAttribute("y", 5); }
      else if (side === "right") { label.setAttribute("text-anchor", "start"); label.setAttribute("x", r + 8); label.setAttribute("y", 5); }
      else if (side === "top") { label.setAttribute("text-anchor", "middle"); label.setAttribute("x", 0); label.setAttribute("y", -r - 9); }
      else { label.setAttribute("text-anchor", "middle"); label.setAttribute("x", 0); label.setAttribute("y", r + 19); }
      g._shape.setAttribute("transform", isC ? "scale(1.6)" : "");
      if (g._pad) { g._pad.remove(); g._pad = null; }
      if (!tall) {      // 名稱加底色，讓經過的關聯線不穿過文字
        var px = isC ? CENTER_PX : LABEL_PX, w = measure(txt, px, isC) + (isC ? 16 : 8), hh = px + (isC ? 10 : 6);
        var lx = +label.getAttribute("x"), ly = +label.getAttribute("y"), anc = label.getAttribute("text-anchor");
        var rx0 = anc === "end" ? lx - w + 4 : anc === "start" ? lx - 4 : lx - w / 2;
        g._pad = el("rect", { "class": "kg-label-pad" + (isC ? " is-center" : ""), x: rx0, y: ly - px - (isC ? 1 : 0), width: w, height: hh, rx: 3 });
        g._glyph.insertBefore(g._pad, label);
      }
      g.setAttribute("aria-label", TYPE_LABEL[n.type] + "：" + nameOf(n) + (isC ? "（目前的中心）" : ""));
      if (!g.parentNode) gNodes.appendChild(g);
    });
    Object.keys(old).forEach(function (id) { if (!keep[id]) { old[id].remove(); delete nodeEls[id]; } });
    L.zones.forEach(function (z) {
      gZones.appendChild(el("text", { "class": "kg-zone", x: z.x + (z.dx || 0), y: z.y, "text-anchor": z.anchor, "font-size": ZONE_PX }, z.text));
    });
    // 線：中心 ↔ 一階；一階 ↔ 第二層
    var edges = [];
    L.items.forEach(function (it) {
      if (it.id === L.center) return;
      var from = it.ring === 2 ? it.parent : L.center;
      if (!from) return;
      var p = pairs[key(from, it.id)];
      if (!p) return;
      var kind = pairKind(p) || (p.prereq ? "prerequisite" : p.related ? "related" : "backlink");
      edges.push({ p: p, kind: kind, ring: it.ring, a: from, b: it.id });
    });
    edges.forEach(function (e) {
      var a = e.a, b = e.b;
      if (e.kind === "prerequisite") { a = e.p.prereq.from; b = e.p.prereq.to; }
      var path = el("path", { "class": "kg-edge kg-edge-" + e.kind + (e.ring === 2 ? " is-second" : "") + (e.p.cross ? " is-cross" : "") });
      if (e.kind === "prerequisite") path.setAttribute("marker-end", "url(#kg-arrow)");
      path._a = a; path._b = b; path._kind = e.kind;
      gEdges.appendChild(path);
    });
    root.setAttribute("data-shown", L.items.length + "/" + edges.length);
    root.setAttribute("data-center", L.center);
    var c = byId[L.center], g = L.groups;
    status.textContent = "焦點：" + nameOf(c) + "。建議先學 " + g.prereq.length + "、學完可接著學 " + g.next.length + "、相關 " + g.related.length +
      (g.links.length ? "、只有內文連結 " + g.links.length : "") + (L.second.length ? "；第二層 " + L.second.length : "");
    // 畫布高度隨內容（不需要在畫布中捲動，避免滾輪陷阱）
    var b = L.bounds, ch = tall ? (b.y1 - b.y0 + 20) : Math.max(460, Math.min(980, b.y1 - b.y0 + 60));
    canvas.style.height = Math.round(ch) + "px";
    if (refit) fit(L);
    tween(L);
    if (!focusId || !nodeEls[focusId]) setFocusable(L.center);
    root.setAttribute("data-render-ms", String(Math.round(performance.now() - t0)));
  }
  function makeNode(n) {
    var g = el("g", { "class": "kg-node kg-" + n.type + (n.color ? " t-" + n.color : ""), tabindex: "-1", role: "button", "data-id": n.id });
    var glyph = el("g", { "class": "kg-glyph" }), shape, r = R[n.type];
    glyph.appendChild(el("circle", { r: 22, "class": "kg-hit" }));
    if (n.type === "lesson") shape = el("circle", { r: r, "class": "kg-shape" });
    else if (n.type === "concept") shape = el("path", { d: "M0 " + (-r) + " L" + r + " 0 L0 " + r + " L" + (-r) + " 0 Z", "class": "kg-shape" });
    else if (n.type === "volume") shape = el("rect", { x: -r, y: -r, width: r * 2, height: r * 2, rx: 2, "class": "kg-shape" });
    else shape = el("rect", { x: -r * 1.6, y: -r, width: r * 3.2, height: r * 2, rx: 3, "class": "kg-shape" });
    var label = el("text", { "class": "kg-label" });
    glyph.appendChild(shape); glyph.appendChild(label);
    g.appendChild(glyph);
    g._n = n; g._label = label; g._shape = shape; g._glyph = glyph;
    g._x = null; g._y = null;
    nodeEls[n.id] = g;
    return g;
  }
  var anim = null;
  function tween(L) {
    var targets = {};
    L.items.forEach(function (it) { targets[it.id] = it; });
    var start = performance.now(), dur = animate() ? 320 : 0, from = {};
    var c0 = nodeEls[L.center];
    Object.keys(targets).forEach(function (id) {
      var g = nodeEls[id];
      from[id] = g._x === null ? { x: c0 && c0._x !== null ? c0._x : targets[id].x, y: c0 && c0._y !== null ? c0._y : targets[id].y } : { x: g._x, y: g._y };
    });
    if (anim) cancelAnimationFrame(anim);
    function frame(now) {
      var t = dur ? Math.min(1, (now - start) / dur) : 1, e = 1 - Math.pow(1 - t, 3);
      Object.keys(targets).forEach(function (id) {
        var g = nodeEls[id], f = from[id], to = targets[id];
        g._x = f.x + (to.x - f.x) * e; g._y = f.y + (to.y - f.y) * e;
        g.setAttribute("transform", "translate(" + g._x.toFixed(1) + " " + g._y.toFixed(1) + ")");
      });
      placeEdges();
      if (t < 1) anim = requestAnimationFrame(frame); else anim = null;
    }
    if (dur) anim = requestAnimationFrame(frame); else frame(start);
  }
  function placeEdges() {
    gEdges.querySelectorAll(".kg-edge").forEach(function (p) {
      var A = nodeEls[p._a], B = nodeEls[p._b];
      if (!A || !B || A._x === null || B._x === null) return;
      var ax = A._x, ay = A._y, bx = B._x, by = B._y;
      var dx = bx - ax, dy = by - ay, d = Math.sqrt(dx * dx + dy * dy) || 1;
      var ra = (A.classList.contains("is-center") ? 22 : R[A._n.type] + 3), rb = (B.classList.contains("is-center") ? 24 : R[B._n.type] + 5);
      var sx = ax + dx / d * ra, sy = ay + dy / d * ra, ex = bx - dx / d * rb, ey = by - dy / d * rb;
      var mx = (sx + ex) / 2, my = (sy + ey) / 2, bend = tall ? -Math.min(60, d * 0.25) : 0.12;
      var cx = tall ? Math.min(sx, ex) + bend : mx - dy * bend, cyy = tall ? my : my + dx * bend;
      p.setAttribute("d", "M" + sx.toFixed(1) + " " + sy.toFixed(1) + " Q" + cx.toFixed(1) + " " + cyy.toFixed(1) + " " + ex.toFixed(1) + " " + ey.toFixed(1));
    });
  }

  // ------------------------------------------------------------------ 焦點檢視：視角（滾輪不攔截；Ctrl＋滾輪、雙指、按鈕縮放）
  function rect() { return svg.getBoundingClientRect(); }
  function applyTransform() {
    view.setAttribute("transform", "translate(" + T.x.toFixed(1) + " " + T.y.toFixed(1) + ") scale(" + T.k.toFixed(4) + ")");
    root.setAttribute("data-zoom", T.k.toFixed(3));
    root.classList.toggle("is-zoomed-out", T.k < 0.8);
  }
  function fit(L) {
    var r = rect(), b = L.bounds;
    if (tall) { T.k = 1; fitK = 1; T.x = 0; T.y = -b.y0 + 4; applyTransform(); return; }
    var k = Math.min(1.15, (r.width - 24) / Math.max(1, b.x1 - b.x0), (r.height - 24) / Math.max(1, b.y1 - b.y0));
    T.k = fitK = Math.max(KMIN, k);
    T.x = r.width / 2 - (b.x0 + b.x1) / 2 * T.k;
    T.y = r.height / 2 - (b.y0 + b.y1) / 2 * T.k;
    applyTransform();
  }
  function zoomAt(f, cx, cy) {
    var k = Math.max(KMIN, Math.min(Math.max(fitK, 1) * 3, T.k * f));
    T.x = cx - (cx - T.x) * (k / T.k); T.y = cy - (cy - T.y) * (k / T.k); T.k = k;
    applyTransform();
  }
  function local(e) { var r = rect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  var drag = null, pointers = {}, pinch = null, hintTimer = null;
  svg.addEventListener("pointerdown", function (e) {
    pointers[e.pointerId] = local(e);
    var ids = Object.keys(pointers);
    if (ids.length === 2) { var a = pointers[ids[0]], b = pointers[ids[1]]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), k: T.k }; drag = null; return; }
    if (e.pointerType === "touch") { drag = { tap: e.target.closest(".kg-node"), sx: e.clientX, sy: e.clientY, moved: false }; return; }   // 單指：讓瀏覽器捲動頁面
    var g = e.target.closest(".kg-node"), p = local(e);
    drag = { node: g, sx: p.x, sy: p.y, ox: T.x, oy: T.y, moved: false };
    if (!g) { svg.setPointerCapture(e.pointerId); }
  });
  svg.addEventListener("pointermove", function (e) {
    if (!(e.pointerId in pointers)) return;
    pointers[e.pointerId] = local(e);
    var ids = Object.keys(pointers);
    if (pinch && ids.length === 2) {
      var a = pointers[ids[0]], b = pointers[ids[1]], d = Math.hypot(a.x - b.x, a.y - b.y);
      zoomAt(pinch.k * d / pinch.d / T.k, (a.x + b.x) / 2, (a.y + b.y) / 2);
      return;
    }
    if (!drag) return;
    if (drag.tap !== undefined) { if (Math.abs(e.clientX - drag.sx) + Math.abs(e.clientY - drag.sy) > 8) drag.moved = true; return; }
    var p = local(e), dx = p.x - drag.sx, dy = p.y - drag.sy;
    if (!drag.moved && Math.abs(dx) + Math.abs(dy) < 5) return;
    drag.moved = true;
    if (!drag.node) { root.classList.add("is-dragging"); T.x = drag.ox + dx; T.y = drag.oy + dy; applyTransform(); }
  });
  function end(e) {
    delete pointers[e.pointerId];
    if (Object.keys(pointers).length < 2) pinch = null;
    if (!drag) return;
    root.classList.remove("is-dragging");
    var g = drag.tap !== undefined ? drag.tap : drag.node;
    if (!drag.moved && g && e.type === "pointerup") activateNode(g._n.id, true);
    drag = null;
  }
  svg.addEventListener("pointerup", end);
  svg.addEventListener("pointercancel", end);
  svg.addEventListener("wheel", function (e) {
    if (e.ctrlKey || e.metaKey) {           // 觸控板雙指縮放也會送出 ctrlKey
      e.preventDefault();
      var p = local(e);
      zoomAt(Math.exp(-e.deltaY * 0.004), p.x, p.y);
      return;
    }
    var hint = root.querySelector("[data-kg-wheel-hint]");      // 一般滾輪：捲動頁面，只顯示提示
    hint.hidden = false;
    clearTimeout(hintTimer);
    hintTimer = setTimeout(function () { hint.hidden = true; }, 1400);
  }, { passive: false });
  function activateNode(id, viaPointer) {
    if (id === st.center) { renderDetail(id); if (viaPointer) nodeEls[id].focus(); return; }
    setCenter(id);
    setFocusable(id);
    if (nodeEls[id]) nodeEls[id].focus({ preventScroll: true });
  }

  // ------------------------------------------------------------------ 焦點檢視：鍵盤
  function setFocusable(id) {
    if (focusId && nodeEls[focusId]) nodeEls[focusId].setAttribute("tabindex", "-1");
    focusId = id;
    if (nodeEls[id]) nodeEls[id].setAttribute("tabindex", "0");
  }
  function nearest(from, dir) {
    var best = null, bestScore = Infinity;
    Object.keys(nodeEls).forEach(function (id) {
      var g = nodeEls[id];
      if (g === from) return;
      var dx = g._x - from._x, dy = g._y - from._y;
      var main = dir === "ArrowRight" ? dx : dir === "ArrowLeft" ? -dx : dir === "ArrowDown" ? dy : -dy;
      var side = (dir === "ArrowRight" || dir === "ArrowLeft") ? Math.abs(dy) : Math.abs(dx);
      if (main <= 0 || side > main * 2.5) return;
      var score = main + side * 2;
      if (score < bestScore) { bestScore = score; best = g; }
    });
    return best;
  }
  gNodes.addEventListener("keydown", function (e) {
    var g = e.target.closest(".kg-node");
    if (!g) return;
    var n = g._n;
    if (/^Arrow/.test(e.key)) {
      e.preventDefault();
      var m = nearest(g, e.key);
      if (m) { setFocusable(m._n.id); m.focus(); status.textContent = TYPE_LABEL[m._n.type] + "：" + nameOf(m._n) + "（Enter 以它為中心）"; }
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      if (n.id === st.center) { if (e.key === "Enter" && n.url && isPage(n)) window.location.href = prefix + n.url; return; }
      activateNode(n.id);
    } else if (e.key === "Escape") {
      e.preventDefault();
      var prev = st.back.pop();
      if (prev) { setCenter(prev, { noHistory: true }); setFocusable(prev); if (nodeEls[prev]) nodeEls[prev].focus(); }
    }
  });
  gNodes.addEventListener("focusin", function (e) { var g = e.target.closest(".kg-node"); if (g) { setFocusable(g._n.id); hoverNode(g._n.id, true); } });
  gNodes.addEventListener("focusout", function (e) { var g = e.target.closest(".kg-node"); if (g) hoverNode(g._n.id, false); });
  gNodes.addEventListener("mouseover", function (e) { var g = e.target.closest(".kg-node"); if (g) hoverNode(g._n.id, true); });
  gNodes.addEventListener("mouseout", function (e) { var g = e.target.closest(".kg-node"); if (g) hoverNode(g._n.id, false); });
  function hoverNode(id, on) {
    nodeEls[id] && nodeEls[id].classList.toggle("is-hover", on);
    gEdges.querySelectorAll(".kg-edge").forEach(function (p) { if (p._a === id || p._b === id) p.classList.toggle("is-active", on); });
  }

  // ------------------------------------------------------------------ 學習路徑（只用先修）
  function prereqOf(id) { return (adj[id] || []).map(function (k) { return pairs[k]; }).filter(function (p) { return p.prereq && p.prereq.to === id && visible(p.prereq.from); }).map(function (p) { return p.prereq.from; }); }
  function nextOf(id) { return (adj[id] || []).map(function (k) { return pairs[k]; }).filter(function (p) { return p.prereq && p.prereq.from === id && visible(p.prereq.to); }).map(function (p) { return p.prereq.to; }); }
  function bfs(id, step) {
    var dist = {}, q = [id]; dist[id] = 0;
    while (q.length) { var x = q.shift(); step(x).forEach(function (y) { if (!(y in dist)) { dist[y] = dist[x] + 1; q.push(y); } }); }
    delete dist[id];
    return dist;
  }
  function renderPath() {
    var box = root.querySelector("[data-kg-cols]"), note = root.querySelector("[data-kg-path-note]");
    box.textContent = ""; note.textContent = "";
    var c = byId[st.center], cols = {}, colOf = {}, dist = {};
    if (!isPage(c)) {   // 冊或章節：改用它的第一個單元
      var firstChild = (childrenOf[c.id] || []).filter(function (x) { return isPage(byId[x]); })[0];
      if (firstChild) { st.center = firstChild; c = byId[firstChild]; }
    }
    if (st.whole) {
      // 整章：依「最長先修鏈」分層（拓撲排序）
      var members = data.nodes.filter(function (n) { return isPage(n) && n.chapter === c.chapter && visible(n.id); });
      var layer = {}, changed = true, guard = 0;
      members.forEach(function (n) { layer[n.id] = 0; });
      while (changed && guard++ < 100) {
        changed = false;
        members.forEach(function (n) { prereqOf(n.id).forEach(function (p) { if (p in layer && layer[n.id] < layer[p] + 1) { layer[n.id] = layer[p] + 1; changed = true; } }); });
      }
      members.forEach(function (n) { (cols[layer[n.id]] = cols[layer[n.id]] || []).push(n.id); colOf[n.id] = layer[n.id]; });
    } else {
      // 五欄：更早的先修（2 步以上）→ 建議先學 → 目前 → 學完可接著學 → 再之後（2 步以上）
      var anc = bfs(c.id, prereqOf), desc = bfs(c.id, nextOf);
      Object.keys(anc).forEach(function (id) { var k = -Math.min(2, anc[id]); (cols[k] = cols[k] || []).push(id); colOf[id] = k; dist[id] = anc[id]; });
      Object.keys(desc).forEach(function (id) { if (id in colOf) return; var k = Math.min(2, desc[id]); (cols[k] = cols[k] || []).push(id); colOf[id] = k; dist[id] = desc[id]; });
      cols[0] = [c.id]; colOf[c.id] = 0;
    }
    var keys = Object.keys(cols).map(Number).sort(function (a, b) { return a - b; });
    keys.forEach(function (k) {
      var col = h("section", "kg-col" + (!st.whole && k === 0 ? " is-center-col" : ""));
      var title = st.whole ? "第 " + (k + 1) + " 階段" : k === 0 ? "目前這一頁" : k === -1 ? "建議先學" : k < -1 ? "更早的先修" : k === 1 ? "學完可接著學" : "再之後";
      col.appendChild(h("h3", "kg-col-title", title));
      var ul = h("ul", "kg-col-items");
      cols[k].sort(function (a, b) { return (k < 0 ? (dist[b] || 0) - (dist[a] || 0) : (dist[a] || 0) - (dist[b] || 0)) || order[a] - order[b]; }).forEach(function (id) { var li = h("li"); li.appendChild(pill(id, id === c.id)); ul.appendChild(li); });
      col.appendChild(ul);
      box.appendChild(col);
    });
    var ids = Object.keys(colOf), arrows = [];
    ids.forEach(function (id) { nextOf(id).forEach(function (t) { if (t in colOf && colOf[t] > colOf[id]) arrows.push([id, t]); }); });
    box._arrows = arrows;
    var anyLinks = keys.length > 1;
    var relN = groupsFor(c.id, true).related.length;
    if (!anyLinks) note.textContent = "「" + c.title + "」沒有設定「建議先學」的關聯，所以畫不出學習路徑。可以改看「焦點」檢視中的相關頁面" + (relN ? "（" + relN + " 頁）" : "") + "。";
    else note.textContent = "學習路徑只使用「建議先學」關聯（來自課程路線與文章設定）；「相關」不代表先後順序，" + (relN ? "「" + c.title + "」的 " + relN + " 個相關頁面請看「焦點」檢視。" : "所以不畫在這裡。");
    root.querySelector("[data-kg-cols]").classList.toggle("is-whole", st.whole);
    if (st.whole) {
      var none = data.nodes.filter(function (n) { return isPage(n) && n.chapter === c.chapter && visible(n.id) && !prereqOf(n.id).length && !nextOf(n.id).length; });
      if (none.length) note.textContent += " 沒有任何先修關聯的頁面：" + none.map(function (n) { return n.title; }).join("、") + "。";
    }
    root.setAttribute("data-shown", ids.length + "/" + arrows.length);
    root.setAttribute("data-center", c.id);
    status.textContent = st.whole ? "整章路線：" + ids.length + " 頁、" + arrows.length + " 條先修關係，分成 " + keys.length + " 個階段。"
      : "學習路徑：" + c.title + "。先備知識 " + keys.filter(function (k) { return k < 0; }).reduce(function (s, k) { return s + cols[k].length; }, 0) +
        " 頁、後續 " + keys.filter(function (k) { return k > 0; }).reduce(function (s, k) { return s + cols[k].length; }, 0) + " 頁。";
    queueOverlay();
  }
  function pill(id, current) {
    var n = byId[id], b = h("button", "kg-pill kg-" + n.type + (n.color ? " t-" + n.color : "") + (current ? " is-center" : ""));
    b.type = "button"; b.setAttribute("data-kg-pill", id); b.setAttribute("data-id", id);
    var glyph = h("span", "kg-pill-glyph"); glyph.setAttribute("aria-hidden", "true");
    b.appendChild(glyph);
    b.appendChild(h("span", "kg-pill-text", n.title));
    if (current) b.setAttribute("aria-current", "true");
    b.setAttribute("aria-label", TYPE_LABEL[n.type] + "：" + n.title + (current ? "（目前）" : ""));
    return b;
  }

  // ------------------------------------------------------------------ 全覽（章節 → 冊 → 頁面）
  function renderAtlas() {
    var box = root.querySelector("[data-kg-atlas]");
    if (!atlasBuilt) {
      box.textContent = "";
      (data.chapters || []).filter(function (c) { return chapterOn(c.id) && byId[c.id]; }).forEach(function (c) {
        var sec = h("section", "kg-atlas-ch");
        sec.appendChild(h("h3", "kg-atlas-title", c.title && c.title !== c.label ? c.label + "：" + c.title : c.label));
        if (c.title_note) sec.appendChild(h("p", "kg-atlas-note", c.title_note));
        var grid = h("div", "kg-vols");
        (childrenOf[c.id] || []).filter(function (v) { return byId[v].type === "volume"; }).sort(function (a, b) { return order[a] - order[b]; }).forEach(function (vid) {
          var v = byId[vid], kids = (childrenOf[vid] || []).filter(function (x) { return isPage(byId[x]); });
          var vs = h("section", "kg-vol" + (v.color ? " t-" + v.color : "") + (st.collapsed[vid] ? " is-collapsed" : ""));
          vs.setAttribute("data-vol", vid);
          var head = h("button", "kg-vol-head");
          head.type = "button"; head.setAttribute("data-kg-toggle", vid); head.setAttribute("aria-expanded", st.collapsed[vid] ? "false" : "true");
          var sq = h("span", "kg-vol-glyph"); sq.setAttribute("aria-hidden", "true"); head.appendChild(sq);
          head.appendChild(h("span", "kg-vol-name", v.label + "：" + v.title));
          var nl = kids.filter(function (x) { return byId[x].type === "lesson"; }).length;
          head.appendChild(h("span", "kg-vol-count", nl + " 個單元・" + (kids.length - nl) + " 個概念"));
          vs.appendChild(head);
          var ul = h("ul", "kg-vol-items");
          ul.id = "kg-vol-" + vid;
          head.setAttribute("aria-controls", ul.id);
          kids.sort(function (a, b) { var ta = byId[a].type === "lesson" ? 0 : 1, tb = byId[b].type === "lesson" ? 0 : 1; return ta - tb || order[a] - order[b]; })
            .forEach(function (id) { var li = h("li"); li.appendChild(pill(id, false)); ul.appendChild(li); });
          ul.hidden = !!st.collapsed[vid];
          vs.appendChild(ul);
          grid.appendChild(vs);
        });
        sec.appendChild(grid);
        box.appendChild(sec);
      });
      atlasBuilt = true;
    }
    highlightAtlas();
    var pages = data.nodes.filter(function (n) { return isPage(n) && visible(n.id); }).length;
    root.setAttribute("data-shown", pages + "/0");
    status.textContent = "全覽：" + (data.chapters || []).filter(function (c) { return chapterOn(c.id); }).length + " 個章節、" +
      data.nodes.filter(function (n) { return n.type === "volume" && visible(n.id); }).length + " 冊、" + pages + " 頁。滑過或選取一頁，畫出它的關聯。";
  }
  function highlightAtlas() {
    root.querySelectorAll(".kg-atlas .kg-pill").forEach(function (b) {
      var on = b.getAttribute("data-id") === st.selected;
      b.classList.toggle("is-center", on);
      if (on) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
    });
    queueOverlay();
  }
  function atlasArrows(box) {
    var list = [], seen = {};
    function target(id) {     // 收合的冊：關聯畫到冊的標題（聚合）
      var v = parentOf[id];
      if (v && st.collapsed[v]) return box.querySelector('[data-kg-toggle="' + v + '"]');
      return box.querySelector('.kg-pill[data-id="' + id + '"]');
    }
    function addPair(p, focusOn) {
      var kind = focusOn ? pairKind(p) : (p.prereq ? "prerequisite" : null);
      if (!kind) return;
      var a = kind === "prerequisite" ? p.prereq.from : p.a, b = kind === "prerequisite" ? p.prereq.to : p.b;
      var ea = target(a), eb = target(b);
      if (!ea || !eb || ea === eb) return;
      var k = (ea.getAttribute("data-id") || ea.getAttribute("data-kg-toggle")) + ">" + (eb.getAttribute("data-id") || eb.getAttribute("data-kg-toggle")) + kind;
      if (seen[k]) return; seen[k] = 1;
      list.push({ a: ea, b: eb, kind: kind, active: !!focusOn });
    }
    if (st.allPrereq) Object.keys(pairs).forEach(function (k) { if (pairs[k].prereq) addPair(pairs[k], false); });
    var f = st.hover || st.selected;
    if (f) (adj[f] || []).forEach(function (k) { if (visible(other(pairs[k], f))) addPair(pairs[k], true); });
    return list;
  }

  // ------------------------------------------------------------------ HTML 上的 SVG 箭頭（學習路徑、全覽）
  var overlayQueued = false;
  function queueOverlay() { if (overlayQueued) return; overlayQueued = true; requestAnimationFrame(function () { overlayQueued = false; drawOverlay(); }); }
  function drawOverlay() {
    var box = st.view === "path" ? root.querySelector("[data-kg-cols]") : st.view === "atlas" ? root.querySelector("[data-kg-atlas]") : null;
    root.querySelectorAll(".kg-overlay").forEach(function (s) { s.textContent = ""; });
    if (!box || !box.offsetParent) return;
    var svgO = box.querySelector(".kg-overlay");
    if (!svgO) {
      svgO = el("svg", { "class": "kg-overlay", "aria-hidden": "true", focusable: "false" });
      var defs = el("defs", {});
      ["pre", "rel", "act"].forEach(function (k) {
        var m = el("marker", { id: "kg-ov-" + k, viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "7", markerHeight: "7", orient: "auto-start-reverse" });
        m.appendChild(el("path", { d: "M0 0 10 5 0 10Z", "class": "kg-ov-mk kg-ov-mk-" + k }));
        defs.appendChild(m);
      });
      svgO._defs = defs;
      box.appendChild(svgO);
    }
    svgO.textContent = "";
    svgO.appendChild(svgO._defs);
    var br = box.getBoundingClientRect();
    svgO.setAttribute("width", String(Math.ceil(box.scrollWidth)));
    svgO.setAttribute("height", String(Math.ceil(box.scrollHeight)));
    var list = st.view === "path" ? (box._arrows || []).map(function (x) {
      return { a: box.querySelector('.kg-pill[data-id="' + x[0] + '"]'), b: box.querySelector('.kg-pill[data-id="' + x[1] + '"]'), kind: "prerequisite",
               active: x[0] === st.center || x[1] === st.center || x[0] === st.hover || x[1] === st.hover };
    }) : atlasArrows(box);
    list.forEach(function (p) {
      if (!p.a || !p.b) return;
      var a = p.a.getBoundingClientRect(), b = p.b.getBoundingClientRect();
      var ax = a.left - br.left + box.scrollLeft, ay = a.top - br.top, bx = b.left - br.left + box.scrollLeft, by = b.top - br.top, d;
      if (bx > ax + a.width - 2) {
        var sx = ax + a.width, sy = ay + a.height / 2, ex = bx, ey = by + b.height / 2, dx = Math.max(20, (ex - sx) / 2);
        d = "M" + sx + " " + sy + " C" + (sx + dx) + " " + sy + " " + (ex - dx) + " " + ey + " " + ex + " " + ey;
      } else if (bx + b.width < ax + 2) {
        var sx2 = ax, sy2 = ay + a.height / 2, ex2 = bx + b.width, ey2 = by + b.height / 2, dx2 = Math.max(20, (sx2 - ex2) / 2);
        d = "M" + sx2 + " " + sy2 + " C" + (sx2 - dx2) + " " + sy2 + " " + (ex2 + dx2) + " " + ey2 + " " + ex2 + " " + ey2;
      } else if (Math.abs(bx - ax) < 8) {      // 同一欄：從右側繞出去，不穿過中間的頁面
        var rx1 = ax + a.width, sy4 = ay + a.height / 2, ey4 = by + b.height / 2, bulge = Math.min(60, 16 + Math.abs(ey4 - sy4) / 6);
        d = "M" + rx1 + " " + sy4 + " C" + (rx1 + bulge) + " " + sy4 + " " + (rx1 + bulge) + " " + ey4 + " " + (bx + b.width) + " " + ey4;
      } else {
        var down = by > ay, s3 = { x: ax + a.width / 2, y: down ? ay + a.height : ay }, e3 = { x: bx + b.width / 2, y: down ? by : by + b.height };
        var off = Math.max(18, Math.abs(e3.y - s3.y) / 2) * (down ? 1 : -1);
        d = "M" + s3.x + " " + s3.y + " C" + s3.x + " " + (s3.y + off) + " " + e3.x + " " + (e3.y - off) + " " + e3.x + " " + e3.y;
      }
      var mk = p.active ? "act" : p.kind === "prerequisite" ? "pre" : "rel";
      var path = el("path", { d: d, "class": "kg-ov kg-ov-" + p.kind + (p.active ? " is-active" : "") });
      if (p.kind === "prerequisite") path.setAttribute("marker-end", "url(#kg-ov-" + mk + ")");
      svgO.appendChild(path);
    });
  }

  // ------------------------------------------------------------------ 詳細資訊（目前的頁面）
  function chip(id, tags) {
    var n = byId[id], b = h("button", "kg-chip");
    b.type = "button"; b.setAttribute("data-kg-select", id);
    b.appendChild(h("span", "kg-chip-name", nameOf(n)));
    if (tags && tags.length) b.appendChild(h("span", "kg-chip-why", tags.join("・")));
    if (!visible(id)) { b.classList.add("is-filtered"); b.title = "目前被篩選隱藏"; }
    return b;
  }
  function renderDetail(id) {
    detail.textContent = "";
    if (!id || !byId[id]) {
      detail.appendChild(h("p", "kg-detail-empty", st.view === "atlas" ? "選取一頁，查看摘要與它的關聯。" : ""));
      return;
    }
    var n = byId[id];
    var kind = TYPE_LABEL[n.type];
    var par = parentOf[id] && byId[parentOf[id]];
    detail.appendChild(h("p", "kg-detail-kind", kind + (par ? "・" + nameOf(par) : "")));
    detail.appendChild(h("h2", "kg-detail-title", nameOf(n)));
    if (n.summary) detail.appendChild(h("p", "kg-detail-sum", n.summary));
    var acts = h("div", "kg-detail-actions");
    if (n.url && isPage(n)) { var a = h("a", "btn btn-sm", "前往文章"); a.href = prefix + n.url; acts.appendChild(a); }
    else if (n.url) { var a2 = h("a", "text-link", "在學習路線查看"); a2.href = prefix + n.url; acts.appendChild(a2); }
    if (st.view !== "focus" || st.center !== id) { var b1 = h("button", "kg-btn kg-btn-text", "以它為中心"); b1.type = "button"; b1.setAttribute("data-kg-goto", "focus:" + id); acts.appendChild(b1); }
    if (isPage(n) && st.view !== "path") { var b2 = h("button", "kg-btn kg-btn-text", "看學習路徑"); b2.type = "button"; b2.setAttribute("data-kg-goto", "path:" + id); acts.appendChild(b2); }
    detail.appendChild(acts);
    var g = groupsFor(id, true);
    var dl = h("dl", "kg-detail-rel");
    ["prereq", "next", "related", "links", "children"].forEach(function (grp) {
      var ids = g[grp];
      if (!ids.length) return;
      var row = h("div"); row.appendChild(h("dt", null, GROUP_LABEL[grp] + "（" + ids.length + "）"));
      var dd = h("dd");
      ids.forEach(function (x) {
        var p = pairs[key(id, x)];
        var tags = p ? reasons(p, id).filter(function (t) { return (grp === "prereq" || grp === "next") ? !/先學/.test(t) : grp === "related" ? !/相關/.test(t) : !/內文/.test(t); }) : [];
        dd.appendChild(chip(x, tags));
      });
      row.appendChild(dd); dl.appendChild(row);
    });
    if (dl.childNodes.length) {
      detail.appendChild(h("p", "kg-detail-hint", "同一對頁面的其他關聯，列在名稱下方。"));
      detail.appendChild(dl);
    }
  }
  detail.addEventListener("click", function (e) {
    var g = e.target.closest("[data-kg-goto]");
    if (g) {
      var parts = g.getAttribute("data-kg-goto").split(":");
      st.center = parts[1]; st.selected = parts[1];
      setView(parts[0]);
      focusFirst();
      return;
    }
    var b = e.target.closest("[data-kg-select]");
    if (!b) return;
    goTo(b.getAttribute("data-kg-select"));
  });
  function focusFirst() {
    if (st.view === "focus" && nodeEls[st.center]) { setFocusable(st.center); nodeEls[st.center].focus({ preventScroll: true }); }
    else { var p = root.querySelector('.kg-pill[data-id="' + (st.view === "atlas" ? st.selected : st.center) + '"]'); if (p) p.focus({ preventScroll: true }); }
  }
  function goTo(id) {
    if (!visible(id)) { var c = root.querySelector('[data-kg-chapter="' + byId[id].chapter + '"]'); if (c) { c.checked = true; atlasBuilt = false; } }
    if (st.view === "atlas") {
      var v = parentOf[id];
      if (v && st.collapsed[v]) { st.collapsed[v] = false; atlasBuilt = false; renderAtlas(); }
      st.selected = id;
      highlightAtlas();
      renderDetail(id);
      var p = root.querySelector('.kg-atlas .kg-pill[data-id="' + id + '"]');
      if (p) { p.scrollIntoView({ block: "nearest", behavior: animate() ? "smooth" : "auto" }); p.focus({ preventScroll: true }); }
      return;
    }
    setCenter(id);
    focusFirst();
  }

  // ------------------------------------------------------------------ 搜尋：結果直接定位
  function runSearch() {
    var q = norm(search.value.trim());
    results.textContent = "";
    if (!q) { results.hidden = true; searchStatus.textContent = ""; return; }
    var list = data.nodes.filter(function (n) { return norm(n.title + " " + n.label + " " + n.id + " " + n.summary).indexOf(q) >= 0; });
    list.sort(function (a, b) { return (norm(a.title).indexOf(q) === 0 ? 0 : 1) - (norm(b.title).indexOf(q) === 0 ? 0 : 1) || (isPage(a) ? 0 : 1) - (isPage(b) ? 0 : 1); });
    list.slice(0, 8).forEach(function (n) {
      var li = h("li"), b = h("button", "kg-result");
      b.type = "button"; b.setAttribute("data-kg-select", n.id);
      b.appendChild(h("span", "kg-result-name", nameOf(n)));
      b.appendChild(h("span", "kg-result-kind", TYPE_LABEL[n.type]));
      li.appendChild(b); results.appendChild(li);
    });
    results.hidden = !list.length;
    searchStatus.textContent = list.length ? "找到 " + list.length + " 頁" + (list.length > 8 ? "（列出前 8 個）" : "") + "，按 Enter 前往第一個" : "沒有符合「" + search.value.trim() + "」的頁面";
    root.classList.toggle("has-no-result", !list.length);
  }
  search.addEventListener("input", runSearch);
  search.addEventListener("keydown", function (e) {
    if (e.key === "Enter") { e.preventDefault(); var first = results.querySelector("[data-kg-select]"); if (first) first.click(); }
    else if (e.key === "Escape") { search.value = ""; runSearch(); }
    else if (e.key === "ArrowDown") { var f = results.querySelector("[data-kg-select]"); if (f) { e.preventDefault(); f.focus(); } }
  });
  results.addEventListener("keydown", function (e) {
    var items = Array.prototype.slice.call(results.querySelectorAll("[data-kg-select]")), i = items.indexOf(document.activeElement);
    if (e.key === "ArrowDown" && i < items.length - 1) { e.preventDefault(); items[i + 1].focus(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); if (i > 0) items[i - 1].focus(); else search.focus(); }
    else if (e.key === "Escape") { results.hidden = true; search.focus(); }
  });
  results.addEventListener("click", function (e) {
    var b = e.target.closest("[data-kg-select]");
    if (!b) return;
    var id = b.getAttribute("data-kg-select");
    results.hidden = true;
    searchStatus.textContent = "已前往：" + nameOf(byId[id]);
    goTo(id);
  });
  document.addEventListener("click", function (e) { if (!e.target.closest(".kg-search")) results.hidden = true; });

  // ------------------------------------------------------------------ 其他控制項
  root.addEventListener("click", function (e) {
    var t = e.target.closest("[data-kg-view]");
    if (t) { setView(t.getAttribute("data-kg-view"), true); return; }
    var p = e.target.closest(".kg-pill");
    if (p && root.contains(p)) {
      var id = p.getAttribute("data-id");
      if (st.view === "atlas") { st.selected = id; highlightAtlas(); renderDetail(id); writeHash(); }
      else setCenter(id);
      var again = root.querySelector('.kg-pill[data-id="' + id + '"]');
      if (again) again.focus({ preventScroll: true });
      return;
    }
    var tg = e.target.closest("[data-kg-toggle]");
    if (tg) {
      var vid = tg.getAttribute("data-kg-toggle");
      st.collapsed[vid] = !st.collapsed[vid];
      tg.setAttribute("aria-expanded", st.collapsed[vid] ? "false" : "true");
      tg.closest(".kg-vol").classList.toggle("is-collapsed", !!st.collapsed[vid]);
      root.querySelector("#kg-vol-" + vid).hidden = !!st.collapsed[vid];
      queueOverlay();
      return;
    }
    var b = e.target.closest("[data-kg-act]");
    if (!b) return;
    var r = rect(), act = b.getAttribute("data-kg-act");
    if (act === "zoom-in") zoomAt(1.25, r.width / 2, r.height / 2);
    else if (act === "zoom-out") zoomAt(0.8, r.width / 2, r.height / 2);
    else if (act === "reset") renderFocus(true);
    else if (act === "expand") { st.expand = !st.expand; b.setAttribute("aria-pressed", st.expand ? "true" : "false"); renderFocus(true); }
    else if (act === "whole") { st.whole = !st.whole; b.setAttribute("aria-pressed", st.whole ? "true" : "false"); renderPath(); }
    else if (act === "all-prereq") { st.allPrereq = !st.allPrereq; b.setAttribute("aria-pressed", st.allPrereq ? "true" : "false"); queueOverlay(); }
    else if (act === "collapse-all" || act === "expand-all") {
      data.nodes.forEach(function (n) { if (n.type === "volume") st.collapsed[n.id] = act === "collapse-all"; });
      atlasBuilt = false; renderAtlas();
    }
  });
  // 全覽與學習路徑：滑過或聚焦一頁時，畫出它的關聯
  function pillHover(e, on) {
    var p = e.target.closest && e.target.closest(".kg-pill");
    if (!p || st.view === "focus") return;
    st.hover = on ? p.getAttribute("data-id") : null;
    queueOverlay();
  }
  root.addEventListener("mouseover", function (e) { pillHover(e, true); });
  root.addEventListener("mouseout", function (e) { pillHover(e, false); });
  root.addEventListener("focusin", function (e) { pillHover(e, true); });
  root.addEventListener("focusout", function (e) { pillHover(e, false); });
  // 檢視分頁：左右鍵切換（WAI-ARIA Tabs）
  root.querySelector(".kg-tabs").addEventListener("keydown", function (e) {
    var tabs = Array.prototype.slice.call(root.querySelectorAll("[data-kg-view]")), i = tabs.indexOf(document.activeElement);
    if (i < 0 || (e.key !== "ArrowRight" && e.key !== "ArrowLeft")) return;
    e.preventDefault();
    var t = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
    setView(t.getAttribute("data-kg-view"), true); t.focus();
  });
  root.addEventListener("keydown", function (e) {
    if (st.view !== "focus" || e.target.closest("input, textarea, select, [role=tab]")) return;
    var r = rect();
    if (e.key === "+" || e.key === "=") { e.preventDefault(); zoomAt(1.25, r.width / 2, r.height / 2); }
    else if (e.key === "-") { e.preventDefault(); zoomAt(0.8, r.width / 2, r.height / 2); }
    else if (e.key === "0") { e.preventDefault(); renderFocus(true); }
  });
  var lastW = 0;
  window.addEventListener("resize", function () {
    if (!data) return;
    var w = canvas.clientWidth;
    if (st.view === "focus" && Math.abs(w - lastW) > 40) { lastW = w; renderFocus(true); }
    queueOverlay();
  });
  if (window.ResizeObserver) new ResizeObserver(queueOverlay).observe(root);
})();
