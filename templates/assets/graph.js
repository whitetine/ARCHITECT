/* ARCHITECT Knowledge Graph（Obsidian-inspired 改版）：SVG + Vanilla JavaScript + d3-force 3.0.0（本機檔案 assets/vendor/，ISC）。
 * 資料：assets/graph.json（schema v2，scripts/build.py 由 chapters.yaml、curriculum、front matter、backlinks 產生；不另外維護節點清單）。
 * 三種模式：
 *   全域圖譜（global，預設）：全部頁面的力導向知識網絡；滑過一頁標出它的直接關聯，點一下選取並顯示摘要，連按兩下進入局部圖譜。
 *   局部圖譜（local）：以一頁為中心、1～3 層內的關聯，同樣是力導向。
 *   學習路徑（path）：只用「建議先學」關聯，分欄顯示先備 → 目前 → 後續（方向性版面，不用力導向）。
 * 同一對頁面之間的多種關聯（先修、相關、內文連結）在畫面上合併成一條線，依「先修 → 相關 → 內文連結」取最強的一種畫出，
 * 其餘列為「原因」；graph.json 的語意資料不刪減。力導向使用 d3-force 的 link、many-body、center／x／y、collide；
 * 拖曳、平移、縮放以 Pointer Events 自行實作（一般滾輪捲動頁面，Ctrl／⌘＋滾輪或雙指縮放；最大化時滾輪直接縮放）。
 * 模擬冷卻後 d3 的計時器自動停止，不再耗用 CPU；prefers-reduced-motion 時一次算完再顯示，沒有自動的移動動畫。
 * 文字一律以 textContent 寫入；不執行字串程式碼，也不把字串當成 HTML 解析。
 */
(function () {
  "use strict";
  var root = document.getElementById("kg");
  if (!root) return;
  var d3 = window.d3;
  var NS = "http://www.w3.org/2000/svg";
  var TYPE_LABEL = { chapter: "章節", volume: "冊", lesson: "課程單元", concept: "概念頁" };
  var GROUP_LABEL = { prereq: "建議先學", next: "學完可接著學", related: "相關", links: "只有內文連結", parent: "屬於", children: "包含" };
  var LABEL_PX = 14, LABEL_MAX = 210, KMIN = 0.12, KMAX = 4;
  var BASE_R = { chapter: 7, volume: 7.5, lesson: 5, concept: 5.5 };
  var DEFAULTS = { size: 1, line: 1, labels: "auto", arrows: true, repel: 220, distance: 80, depth: 1 };
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
  var coarse = window.matchMedia && window.matchMedia("(pointer: coarse)");
  var prefix = document.documentElement.getAttribute("data-root") || "";
  var svg = root.querySelector(".kg-svg"), view = svg.querySelector(".kg-view");
  var gEdges = view.querySelector(".kg-edges"), gNodes = view.querySelector(".kg-nodes");
  var canvas = root.querySelector(".kg-canvas");
  var detail = root.querySelector("[data-kg-detail]"), status = root.querySelector("[data-kg-status]");
  var settingsEl = root.querySelector("[data-kg-settings]");
  var search = root.querySelector("#kg-search"), results = root.querySelector("[data-kg-results]");
  var searchStatus = root.querySelector("[data-kg-search-status]");
  var data, byId = {}, order = {}, pairs = {}, adj = {}, parentOf = {}, childrenOf = {};
  var S = {};                       // 設定（由設定面板的控制項讀取）
  var st = { view: "global", center: null, selected: null, hover: null, back: [], whole: false, max: false, camTouched: false };
  var T = { x: 0, y: 0, k: 1 };
  var P = {};                       // 模擬中的節點物件（id → {id, n, x, y, vx, vy, r}），切換模式時保留位置
  var net = { ids: [], links: [], deg: {} }, nodeEls = {}, edgeEls = [];
  var sim = null, ticks = 0, focusId = null, measureEl = null, widthCache = {}, textCache = {};
  var t0Init = 0;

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
  function animate() { return !(reduce && reduce.matches); }
  function q(sel) { return root.querySelector(sel); }
  function qa(sel) { return Array.prototype.slice.call(root.querySelectorAll(sel)); }

  // ------------------------------------------------------------------ 載入與索引
  if (!d3 || !d3.forceSimulation) {
    root.classList.add("is-failed");
    status.textContent = "圖譜程式庫沒有載入；請改用下方的關聯清單。";
    return;
  }
  fetch(prefix + "assets/graph.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(init).catch(function () {
      root.classList.add("is-failed");
      status.textContent = "無法載入圖譜資料；請改用下方的關聯清單。";
    });

  function init(d) {
    t0Init = performance.now();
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
    readSettings();
    var hash = parseHash();
    if (hash.id && byId[hash.id]) { st.center = hash.id; st.selected = hash.id; }
    setLayout();
    setView(hash.view || "global");
    root.classList.add("is-ready");
  }
  function parseHash() {
    var m = /^#(global|local|path|focus|atlas)(?:=(.+))?$/.exec(location.hash || "");
    if (!m) return {};
    var v = m[1] === "focus" ? "local" : m[1] === "atlas" ? "global" : m[1];      // 舊網址（Phase 5.7R）相容
    return { view: v, id: m[2] ? decodeURIComponent(m[2]) : null };
  }
  function writeHash() {
    var id = st.view === "global" ? st.selected : st.center;
    var hsh = "#" + st.view + (id ? "=" + encodeURIComponent(id) : "");
    if (history.replaceState && location.hash !== hsh) history.replaceState(null, "", hsh);
  }
  function buildChapterFilter() {
    var box = q("[data-kg-filter=chapter]");
    if (!box) return;
    (data.chapters || []).forEach(function (c) {
      var lab = h("label", "kg-check"), cb = h("input");
      cb.type = "checkbox"; cb.checked = true; cb.value = c.id; cb.setAttribute("data-kg-chapter", c.id);
      lab.appendChild(cb); lab.appendChild(h("span", null, c.title && c.title !== c.label ? c.label + "：" + c.title : c.label));
      box.appendChild(lab);
    });
  }

  // ------------------------------------------------------------------ 設定
  function readSettings() {
    S.rel = {}; qa("[data-kg-rel]").forEach(function (b) { S.rel[b.value] = b.checked; });
    S.types = {}; qa("[data-kg-type]").forEach(function (b) { S.types[b.value] = b.checked; });
    S.chapters = {}; qa("[data-kg-chapter]").forEach(function (b) { S.chapters[b.value] = b.checked; });
    var dep = q("[data-kg-depth]:checked"); S.depth = dep ? +dep.value : 1;
    qa("[data-kg-set]").forEach(function (c) {
      var k = c.getAttribute("data-kg-set");
      S[k] = c.type === "checkbox" ? c.checked : c.type === "range" ? +c.value : c.value;
      var out = q('[data-kg-out="' + k + '"]'); if (out) out.textContent = c.value;
    });
    root.style.setProperty("--kg-line", String(S.line));
  }
  function relOn(t) { return S.rel[t] !== false; }
  function visible(id) {
    var n = byId[id];
    return !!n && S.types[n.type] !== false && S.chapters[n.chapter] !== false;
  }

  // ------------------------------------------------------------------ 關聯（以節點對合併）
  function pairKind(p) {
    if (p.prereq && relOn("prerequisite")) return "prerequisite";
    if (p.related && relOn("related")) return "related";
    if (p.links.length && relOn("backlink")) return "backlink";
    return null;
  }
  function anyKind(p) { return p.prereq ? "prerequisite" : p.related ? "related" : p.links.length ? "backlink" : null; }
  function reasons(p, id) {
    var out = [], on = byId[other(p, id)];
    if (p.prereq) out.push(p.prereq.to === id ? "建議先學它" : "它建議先學這一頁");
    if (p.related) out.push(p.mutual ? "互相列為相關" : "列為相關");
    p.links.forEach(function (l) { out.push(l.from === id ? "這一頁的內文提到它" : "它的內文提到這一頁"); });
    if (p.cross && on) out.push("跨章節");
    return out;
  }
  function groupsFor(id) {
    var g = { parent: [], prereq: [], next: [], related: [], links: [], children: [] };
    (adj[id] || []).forEach(function (k) {
      var p = pairs[k], o = other(p, id), kind = anyKind(p);
      if (kind === "prerequisite") g[p.prereq.to === id ? "prereq" : "next"].push(o);
      else if (kind === "related") g.related.push(o);
      else if (kind) g.links.push(o);
    });
    if (parentOf[id]) g.parent.push(parentOf[id]);
    (childrenOf[id] || []).forEach(function (c) { g.children.push(c); });
    Object.keys(g).forEach(function (k) {
      g[k].sort(function (a, b) { var ta = byId[a].type === "lesson" ? 0 : 1, tb = byId[b].type === "lesson" ? 0 : 1; return ta - tb || order[a] - order[b]; });
    });
    return g;
  }

  // ------------------------------------------------------------------ 模式切換
  function setView(v) {
    st.view = v;
    root.setAttribute("data-view", v);
    qa("[data-kg-view]").forEach(function (t) {
      var on = t.getAttribute("data-kg-view") === v;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
    });
    q("#kg-stage").setAttribute("aria-labelledby", "kg-tab-" + v);
    q("[data-kg-pane=net]").hidden = v === "path";
    q("[data-kg-pane=path]").hidden = v !== "path";
    qa("[data-kg-net-only]").forEach(function (x) { x.hidden = v === "path"; });
    qa("[data-kg-desc]").forEach(function (p) { p.hidden = p.getAttribute("data-kg-desc") !== v; });
    if (v !== "global" && (!st.center || !byId[st.center])) st.center = st.selected || defaultCenter();
    if (v === "path" && !isPage(byId[st.center])) st.center = defaultCenter();
    if (v === "local") st.selected = st.center;
    st.hover = null;
    render(true);
  }
  function defaultCenter() {
    var best = null, bd = -1;
    data.nodes.forEach(function (n) { if (isPage(n) && visible(n.id) && adj[n.id].length > bd) { bd = adj[n.id].length; best = n.id; } });
    return best;
  }
  function render(refit) {
    if (st.view === "path") { stopSim(); renderPath(); renderDetail(st.center); }
    else { renderDetail(st.selected); renderNet(refit); }        // 先顯示詳細資訊，符合畫面時才能避開它
    writeHash();
  }

  // ------------------------------------------------------------------ 網絡：要畫哪些節點與線
  function computeNet() {
    var ids = [], inSet = {}, links = [], seen = {};
    if (st.view === "local") {
      var dist = {}, queue = [st.center];
      dist[st.center] = 0;
      while (queue.length) {
        var x = queue.shift();
        if (dist[x] >= S.depth) continue;
        (adj[x] || []).forEach(function (k) {
          var p = pairs[k], o = other(p, x);
          if (!pairKind(p) || !visible(o) || o in dist) return;
          dist[o] = dist[x] + 1; queue.push(o);
        });
      }
      Object.keys(dist).forEach(function (id) { ids.push(id); inSet[id] = dist[id]; });
    } else {
      data.nodes.forEach(function (n) { if (visible(n.id)) { ids.push(n.id); inSet[n.id] = 0; } });
    }
    ids.forEach(function (id) {
      (adj[id] || []).forEach(function (k) {
        if (seen[k]) return;
        var p = pairs[k], kind = pairKind(p);
        if (!kind || !(p.a in inSet) || !(p.b in inSet)) return;
        seen[k] = 1;
        var s = kind === "prerequisite" ? p.prereq.from : p.a, t = kind === "prerequisite" ? p.prereq.to : p.b;
        links.push({ source: s, target: t, kind: kind, p: p, key: k });
      });
      var par = parentOf[id];
      if (relOn("belongs-to") && par && par in inSet) links.push({ source: id, target: par, kind: "belongs-to", key: id + ">" + par });
    });
    var deg = {};
    ids.forEach(function (id) { deg[id] = 0; });
    links.forEach(function (l) { deg[l.source]++; deg[l.target]++; });
    return { ids: ids, links: links, deg: deg, dist: inSet };
  }
  function radius(id) {
    var n = byId[id], dg = net.deg[id] || 0;
    return BASE_R[n.type] * S.size * (1 + Math.min(0.9, Math.sqrt(dg) * 0.18));     // 依關聯數有限度地放大
  }

  // ------------------------------------------------------------------ 網絡：DOM
  function measure(text) {
    if (!measureEl) { measureEl = el("text", { "class": "kg-measure", x: -9999, y: -9999, "font-size": LABEL_PX, "font-weight": 500 }); svg.appendChild(measureEl); }
    measureEl.textContent = text;
    try { return measureEl.getComputedTextLength(); } catch (e) { return text.length * LABEL_PX; }
  }
  function labelText(id) {
    if (textCache[id]) return textCache[id];
    var n = byId[id], t = n.type === "volume" ? n.title : n.type === "chapter" ? n.label : n.title;   // 圖上用短名稱；全名在 aria-label 與詳細資訊
    if (measure(t) > LABEL_MAX) {
      while (t.length > 4 && measure(t + "…") > LABEL_MAX) t = t.slice(0, -1);
      t += "…";
    }
    textCache[id] = t; widthCache[id] = measure(t);
    return t;
  }
  function makeNode(n) {
    var g = el("g", { "class": "kg-node kg-" + n.type + (n.color ? " t-" + n.color : ""), tabindex: "-1", role: "button", "data-id": n.id });
    var hit = el("circle", { "class": "kg-hit" });
    var shape;
    if (n.type === "lesson") shape = el("circle", { "class": "kg-shape" });
    else if (n.type === "concept") shape = el("path", { "class": "kg-shape" });
    else shape = el("rect", { "class": "kg-shape" });
    var label = el("text", { "class": "kg-label", "text-anchor": "middle", dy: "1.05em" }, labelText(n.id));
    g.appendChild(hit); g.appendChild(shape); g.appendChild(label);
    g._n = n; g._shape = shape; g._label = label; g._hit = hit;
    g.setAttribute("aria-label", TYPE_LABEL[n.type] + "：" + nameOf(n));
    nodeEls[n.id] = g;
    return g;
  }
  function sizeNode(id) {
    var g = nodeEls[id], n = byId[id], r = radius(id);
    P[id].r = r;
    var s = g._shape;
    if (n.type === "lesson") s.setAttribute("r", r.toFixed(2));
    else if (n.type === "concept") { var c = r * 1.25; s.setAttribute("d", "M0 " + (-c) + "L" + c + " 0L0 " + c + "L" + (-c) + " 0Z"); }
    else if (n.type === "volume") { s.setAttribute("x", -r); s.setAttribute("y", -r); s.setAttribute("width", 2 * r); s.setAttribute("height", 2 * r); s.setAttribute("rx", 1.5); }
    else { s.setAttribute("x", -r * 1.6); s.setAttribute("y", -r); s.setAttribute("width", 3.2 * r); s.setAttribute("height", 2 * r); s.setAttribute("rx", 2); }
    g._hit.setAttribute("r", (r + 4).toFixed(2));
    g._hit.style.setProperty("--nr", r.toFixed(2));
    g._label.setAttribute("y", (n.type === "concept" ? r * 1.25 : r).toFixed(2));
    g._place = "b0"; g._label.setAttribute("x", 0); g._label.setAttribute("text-anchor", "middle"); g._label.setAttribute("dy", "1.05em"); g._label.style.removeProperty("transform");
  }
  function renderNet(refit) {
    var t0 = performance.now();
    if (st.view === "local") clearFixed();
    net = computeNet();
    var keep = {};
    net.ids.forEach(function (id, i) {
      keep[id] = 1;
      if (!P[id]) {
        var n = byId[id], c = st.view === "local" && P[st.center] ? P[st.center] : null;
        var a = i * 2.39996, rr = 20 + 9 * Math.sqrt(i);
        P[id] = { id: id, n: n, x: c ? c.x + rr * Math.cos(a) : (n.x || 0) * 0.3, y: c ? c.y + rr * Math.sin(a) : (n.y || 0) * 0.3 };
      }
      if (!nodeEls[id]) makeNode(byId[id]);
      var g = nodeEls[id];
      if (g.parentNode !== gNodes) gNodes.appendChild(g);
      g.classList.toggle("is-center", st.view === "local" && id === st.center);
      g.classList.toggle("is-far", st.view === "local" && net.dist[id] > 1);
      sizeNode(id);
    });
    Object.keys(nodeEls).forEach(function (id) { if (!keep[id] && nodeEls[id].parentNode) nodeEls[id].remove(); });
    gEdges.textContent = "";
    edgeEls = net.links.map(function (l) {
      var e = el("line", { "class": "kg-edge kg-edge-" + l.kind + (l.p && l.p.cross ? " is-cross" : ""), "data-a": l.source, "data-b": l.target });
      e._l = l;
      gEdges.appendChild(e);
      return e;
    });
    setArrows();
    if (st.view === "local") { var c = P[st.center]; if (c) { c.fx = c.x; c.fy = c.y; } }
    startSim(refit);
    var ns = net.ids.length;
    root.setAttribute("data-shown", ns + "/" + net.links.length);
    root.setAttribute("data-center", st.view === "local" ? st.center : "");
    var nb = q("[data-kg-local-bar]");
    nb.hidden = st.view !== "local";
    if (st.view === "local") {
      q("[data-kg-local-name]").textContent = nameOf(byId[st.center]);
      q("[data-kg-local-depth]").textContent = "・深度 " + S.depth + " 層・" + (ns - 1) + " 個相關頁面";
      status.textContent = "局部圖譜：" + nameOf(byId[st.center]) + "，深度 " + S.depth + " 層：" + ns + " 個節點、" + net.links.length + " 條線。";
    } else {
      status.textContent = "全域圖譜：" + ns + " 個節點、" + net.links.length + " 條線（資料共 " + data.edges.length + " 條關聯，同一對頁面合併成一條線）。";
    }
    if (!focusId || !nodeEls[focusId] || !nodeEls[focusId].parentNode) setFocusable(st.selected && nodeEls[st.selected] && keep[st.selected] ? st.selected : (st.view === "local" ? st.center : defaultCenter()));
    lightUp();
    root.setAttribute("data-render-ms", String(Math.round(performance.now() - t0)));
  }
  function setArrows() {
    edgeEls.forEach(function (e) {
      if (e._l.kind === "prerequisite" && S.arrows) e.setAttribute("marker-end", e.classList.contains("is-lit") ? "url(#kg-arrow-lit)" : "url(#kg-arrow)");
      else e.removeAttribute("marker-end");
    });
  }
  function clearFixed() { Object.keys(P).forEach(function (id) { P[id].fx = null; P[id].fy = null; }); }

  // ------------------------------------------------------------------ 力導向模擬（d3-force）
  function stopSim() { if (sim) { sim.stop(); sim.on("tick", null).on("end", null); } root.setAttribute("data-sim", "idle"); }
  function startSim(refit) {
    stopSim();
    var nodes = net.ids.map(function (id) { return P[id]; });
    var links = net.links.map(function (l) { return { source: l.source, target: l.target, kind: l.kind }; });
    // 依畫布長寬比調整往中心的拉力：寬畫布左右較鬆、上下較緊，圖形自然展開成與畫布相近的比例
    var aspect = Math.max(0.5, Math.min(2.4, (canvas.clientWidth || 800) / (canvas.clientHeight || 500)));
    var pull = st.view === "local" ? 0.02 : 0.05;
    // 局部圖譜的中心頁固定在原位，其他頁面往它聚集（而不是往原點），中心頁才會在畫面中央
    var oc = st.view === "local" && P[st.center] ? P[st.center] : null, ox = oc ? oc.x : 0, oy = oc ? oc.y : 0;
    var heavy = function (d) { return d.n.type === "volume" || d.n.type === "chapter" ? 1.8 : 1; };
    sim = d3.forceSimulation(nodes)
      .force("link", d3.forceLink(links).id(function (d) { return d.id; })
        .distance(function (l) { return l.kind === "belongs-to" ? S.distance * 0.75 : S.distance; })
        .strength(function (l) { return l.kind === "belongs-to" ? 0.35 : l.kind === "prerequisite" ? 0.5 : l.kind === "related" ? 0.3 : 0.15; }))
      .force("charge", d3.forceManyBody().strength(function (d) { return -S.repel * heavy(d); }).distanceMax(Math.max(400, S.distance * 8)))
      .force("x", d3.forceX(ox).strength(pull / Math.sqrt(aspect)))
      .force("y", d3.forceY(oy).strength(pull * Math.sqrt(aspect)))
      .force("collide", d3.forceCollide(function (d) { return d.r + 7; }).iterations(2))
      .alphaDecay(0.03)
      .stop();
    if (st.view === "global") sim.force("center", d3.forceCenter(0, 0).strength(0.3));
    root.setAttribute("data-sim", "running");
    var settleStart = performance.now();
    var fresh = refit || !st.camTouched;
    if (!animate()) {                                     // 減少動態：一次算完，直接顯示最後的位置
      var n = Math.ceil(Math.log(sim.alphaMin()) / Math.log(1 - sim.alphaDecay()));
      for (var i = 0; i < n; i++) sim.tick();
      ticks += n;
      draw(); if (fresh) fit(false);
      onEnd(settleStart);
      return;
    }
    // 先在畫面外算一小段（≤ 120 ms），再讓剩下的冷卻過程在畫面上進行：鏡頭穩定，不會從一團亂開始
    var pre = performance.now();
    while (performance.now() - pre < 120 && sim.alpha() > 0.3) { sim.tick(); ticks++; }
    draw(); if (fresh) fit(false);
    sim.on("tick", function () { ticks++; draw(); }).on("end", function () { onEnd(settleStart, fresh); }).restart();
  }
  function onEnd(settleStart, refit) {
    root.setAttribute("data-sim", "idle");
    root.setAttribute("data-ticks", String(ticks));
    root.setAttribute("data-settle-ms", String(Math.round(performance.now() - settleStart)));
    if (refit && !st.camTouched) fit(true);
    labelPass();
  }
  function reheat(a) {
    if (!sim) return;
    if (!animate()) {
      sim.alpha(a);
      while (sim.alpha() > sim.alphaMin()) { sim.tick(); ticks++; }
      draw(); labelPass(); return;
    }
    root.setAttribute("data-sim", "running");
    var s0 = performance.now();
    sim.on("end", function () { onEnd(s0, false); });
    sim.alpha(Math.max(sim.alpha(), a)).restart();
  }
  var labelQueued = false, lastLabel = 0;
  function draw() {
    net.ids.forEach(function (id) {
      var d = P[id], g = nodeEls[id];
      g.setAttribute("transform", "translate(" + d.x.toFixed(1) + " " + d.y.toFixed(1) + ")");
    });
    edgeEls.forEach(function (e) {
      var l = e._l, a = P[l.source], b = P[l.target];
      var dx = b.x - a.x, dy = b.y - a.y, dd = Math.sqrt(dx * dx + dy * dy) || 1;
      var ra = a.r + 1, rb = b.r + (l.kind === "prerequisite" && S.arrows ? 3 : 1);
      if (dd < ra + rb) { ra = 0; rb = 0; }
      e.setAttribute("x1", (a.x + dx / dd * ra).toFixed(1)); e.setAttribute("y1", (a.y + dy / dd * ra).toFixed(1));
      e.setAttribute("x2", (b.x - dx / dd * rb).toFixed(1)); e.setAttribute("y2", (b.y - dy / dd * rb).toFixed(1));
    });
    root.setAttribute("data-ticks", String(ticks));
    var now = performance.now();
    if (now - lastLabel > 120) { lastLabel = now; labelPass(); }
  }

  // ------------------------------------------------------------------ 標籤：依縮放、選取狀態與碰撞漸進顯示（實際字級固定 14px，不隨縮放變小）
  function queueLabels() { if (labelQueued) return; labelQueued = true; requestAnimationFrame(function () { labelQueued = false; labelPass(); }); }
  function labelPass() {
    if (st.view === "path" || !net.ids.length) return;
    var k = T.k, W = canvas.clientWidth, H = canvas.clientHeight, cell = 80, grid = {}, active = st.hover || st.selected;
    var lit = active ? litSet(active) : null;
    function cellsOf(b) {
      var out = [];
      for (var x = Math.floor(b[0] / cell); x <= Math.floor(b[2] / cell); x++) for (var y = Math.floor(b[1] / cell); y <= Math.floor(b[3] / cell); y++) out.push(x + "," + y);
      return out;
    }
    function hits(b, owner, soft) {
      var cs = cellsOf(b);
      for (var i = 0; i < cs.length; i++) {
        var list = grid[cs[i]];
        if (!list) continue;
        for (var j = 0; j < list.length; j++) {
          var o = list[j];
          if (soft && o.faded) continue;                                  // 中心頁的名稱可以蓋在淡化的背景節點上（名稱有底色描邊）
          if (o.id !== owner && b[0] < o.b[2] && o.b[0] < b[2] && b[1] < o.b[3] && o.b[1] < b[3]) return true;
        }
      }
      return false;
    }
    function put(b, id, faded) { cellsOf(b).forEach(function (c) { (grid[c] = grid[c] || []).push({ b: b, id: id, faded: !!faded }); }); }
    panelRects().forEach(function (b) { put(b, "__panel"); });              // 展開的詳細資訊與設定面板蓋住的區域不放名稱
    // 節點圖形本身也是障礙物：名稱不得壓在其他節點上
    net.ids.forEach(function (id) {
      var d = P[id], sx = T.x + d.x * k, sy = T.y + d.y * k, rr = Math.max(3, d.r * k * (byId[id].type === "chapter" ? 1.6 : 1.25));
      put([sx - rr, sy - rr, sx + rr, sy + rr], id, lit && !lit[id]);
    });
    var prio = function (id) {
      if (id === active) return 1e6;
      if (st.view === "local" && id === st.center) return 9e5;
      var n = byId[id], base = n.type === "chapter" ? 400 : n.type === "volume" ? 300 : 0;
      return (lit && lit[id] ? 5e5 : 0) + base + (net.deg[id] || 0);
    };
    var cand = net.ids.slice().sort(function (a, b) { return prio(b) - prio(a) || order[a] - order[b]; });
    var shown = 0;
    cand.forEach(function (id) {
      var g = nodeEls[id], d = P[id], n = byId[id];
      var want;
      if (lit && !lit[id]) want = false;                                   // 滑過或選取時：只留下相關的名稱
      else if (S.labels === "active") want = !!(lit && lit[id]) || (st.view === "local" && id === st.center);
      else if (S.labels === "more" || (lit && lit[id])) want = true;
      else want = n.type === "chapter" || n.type === "volume" || k >= Math.max(0.55, 1.15 - (net.deg[id] || 0) * 0.05) || (st.view === "local" && net.dist[id] <= 1);
      var b = null, place = null;
      if (want) {
        labelText(id);
        // 依序嘗試：下方 → 上方 → 右側 → 左側；名稱要完整落在畫布內（不顯示被裁切的名稱），也不壓在其他名稱或節點上
        var w = widthCache[id] + 4, lh = LABEL_PX * 1.4, sx = T.x + d.x * k, sy = T.y + d.y * k;
        var ey = (n.type === "concept" ? d.r * 1.25 : d.r) * k, ex = (n.type === "concept" ? d.r * 1.25 : n.type === "chapter" ? d.r * 1.6 : d.r) * k;
        // 中心頁與目前滑過／選取的頁面一定要有名稱：四個方向都被擋住時，再往外試兩圈
        var rings = (id === active || (st.view === "local" && id === st.center)) ? [0, 10, 20, 32, 46, 0, 10, 20] : [0];   // 後三圈允許蓋在淡化節點上
        for (var ri = 0; ri < rings.length && !b; ri++) {
          var o = rings[ri];
          var opts = [["b", [sx - w / 2, sy + ey + 1 + o, sx + w / 2, sy + ey + 1 + o + lh]], ["t", [sx - w / 2, sy - ey - 2 - o - lh, sx + w / 2, sy - ey - 2 - o]],
                      ["r", [sx + ex + 3 + o, sy - lh / 2, sx + ex + 3 + o + w, sy + lh / 2]], ["l", [sx - ex - 3 - o - w, sy - lh / 2, sx - ex - 3 - o, sy + lh / 2]]];
          for (var oi = 0; oi < opts.length; oi++) {
            var c = opts[oi][1], dx = 0;
            if (rings.length > 1 && oi < 2 && w < W - 6) {               // 中心頁：上下方的名稱可左右挪動，留在畫布內
              dx = c[0] < 3 ? 3 - c[0] : c[2] > W - 3 ? W - 3 - c[2] : 0;
              c = [c[0] + dx, c[1], c[2] + dx, c[3]];
            }
            c = [c[0] - 1.5, c[1] - 2, c[2] + 1.5, c[3] + 1.5];         // 估計的字框四周留一點餘裕（字型的上緣可能比估計高 1～2px）
            if (c[0] < 3 || c[2] > W - 3 || c[1] < 3 || c[3] > H - 3 || hits(c, id, ri >= 5)) continue;
            b = c; place = opts[oi][0] + o + (dx ? "," + Math.round(dx) : ""); break;
          }
        }
      }
      if (b) { put(b, id); shown++; placeLabel(g, id, place); }
      g.classList.toggle("is-label-off", !b);
    });
    root.setAttribute("data-labels", shown + "/" + net.ids.length);
  }

  function placeLabel(g, id, place) {
    if (g._place === place) return;
    g._place = place;
    var n = byId[id], r = P[id].r, ey = n.type === "concept" ? r * 1.25 : r, ex = n.type === "concept" ? r * 1.25 : n.type === "chapter" ? r * 1.6 : r;
    var L = g._label, side = place.charAt(0), parts = place.slice(1).split(","), off = +parts[0] || 0, dx = +parts[1] || 0;
    // 位移以螢幕像素表示（隨縮放除以 k），名稱與節點的距離不因縮放改變
    if (side === "b") { L.setAttribute("text-anchor", "middle"); L.setAttribute("x", 0); L.setAttribute("y", ey.toFixed(2)); L.setAttribute("dy", "1.05em");
      L.style.transform = off || dx ? "translate(calc(" + dx + "px / var(--k, 1)), calc(" + off + "px / var(--k, 1)))" : ""; }
    else if (side === "t") { L.setAttribute("text-anchor", "middle"); L.setAttribute("x", 0); L.setAttribute("y", (-ey).toFixed(2)); L.setAttribute("dy", "-0.5em");
      L.style.transform = off || dx ? "translate(calc(" + dx + "px / var(--k, 1)), calc(" + (-off) + "px / var(--k, 1)))" : ""; }
    else { L.setAttribute("text-anchor", side === "r" ? "start" : "end"); L.setAttribute("y", 0); L.setAttribute("dy", "0.32em");
      L.setAttribute("x", ((side === "r" ? 1 : -1) * ex).toFixed(2)); L.style.transform = "translateX(calc(" + (side === "r" ? 3 + off : -3 - off) + "px / var(--k, 1)))"; }
  }

  // ------------------------------------------------------------------ 高亮：滑過或選取時，只突顯直接相關的節點與線
  function litSet(id) {
    var s = {}; s[id] = 1;
    net.links.forEach(function (l) { if (l.source === id) s[l.target] = 1; else if (l.target === id) s[l.source] = 1; });
    return s;
  }
  function lightUp() {
    var active = st.hover || st.selected;
    if (active && !nodeEls[active]) active = null;
    var lit = active && net.ids.indexOf(active) >= 0 ? litSet(active) : null;
    root.classList.toggle("has-active", !!lit);
    net.ids.forEach(function (id) {
      var g = nodeEls[id];
      g.classList.toggle("is-lit", !!(lit && lit[id]));
      g.classList.toggle("is-active", id === active);
      g.classList.toggle("is-selected", id === st.selected);
    });
    edgeEls.forEach(function (e) { e.classList.toggle("is-lit", !!(lit && (e._l.source === active || e._l.target === active))); });
    setArrows();
    root.setAttribute("data-hover", st.hover || "");
    root.setAttribute("data-selected", st.selected || "");
    queueLabels();
  }

  // ------------------------------------------------------------------ 鏡頭：平移與縮放（一般滾輪不攔截）
  function rect() { return svg.getBoundingClientRect(); }
  function applyTransform() {
    view.setAttribute("transform", "translate(" + T.x.toFixed(1) + " " + T.y.toFixed(1) + ") scale(" + T.k.toFixed(4) + ")");
    svg.style.setProperty("--k", T.k.toFixed(4));
    root.setAttribute("data-zoom", T.k.toFixed(3));
    queueLabels();
  }
  var camAnim = null;
  function camTo(x, y, k, smooth) {
    if (camAnim) cancelAnimationFrame(camAnim);
    if (!smooth || !animate()) { T.x = x; T.y = y; T.k = k; applyTransform(); return; }
    var f = { x: T.x, y: T.y, k: T.k }, s = performance.now(), dur = 380;
    (function step(now) {
      var t = Math.min(1, (now - s) / dur), e = 1 - Math.pow(1 - t, 3);
      T.x = f.x + (x - f.x) * e; T.y = f.y + (y - f.y) * e; T.k = f.k + (k - f.k) * e;
      applyTransform();
      camAnim = t < 1 ? requestAnimationFrame(step) : null;
    })(s);
  }
  function bounds() {
    var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    net.ids.forEach(function (id) { var d = P[id]; x0 = Math.min(x0, d.x - d.r); x1 = Math.max(x1, d.x + d.r); y0 = Math.min(y0, d.y - d.r); y1 = Math.max(y1, d.y + d.r + 12); });
    return x0 === Infinity ? { x0: -50, y0: -50, x1: 50, y1: 50 } : { x0: x0, y0: y0, x1: x1, y1: y1 };
  }
  // 浮在畫布上的面板（桌面版的詳細資訊、設定）在畫布座標中的範圍
  function panelRects() {
    var out = [], cr = canvas.getBoundingClientRect();
    [detail, settingsEl].forEach(function (p) {
      if (!p || p.hidden || getComputedStyle(p).position !== "absolute") return;
      var pr = p.getBoundingClientRect();
      var b = [pr.left - cr.left - 4, pr.top - cr.top - 4, pr.right - cr.left + 4, pr.bottom - cr.top + 4];
      if (b[2] > 0 && b[0] < cr.width && b[3] > 0 && b[1] < cr.height) out.push(b);
    });
    return out;
  }
  function rightInset() {
    var w = canvas.clientWidth, inset = 0;
    panelRects().forEach(function (b) { if (b[0] > w / 2) inset = Math.max(inset, w - b[0]); });
    return inset;
  }
  function fit(smooth) {
    var r = rect(), b = bounds(), pad = Math.max(12, Math.min(48, r.width * 0.04)), w = r.width - rightInset();
    var k = Math.max(KMIN, Math.min(1.8, (w - pad * 2) / Math.max(1, b.x1 - b.x0), (r.height - pad * 2) / Math.max(1, b.y1 - b.y0)));
    camTo(w / 2 - (b.x0 + b.x1) / 2 * k, r.height / 2 - (b.y0 + b.y1) / 2 * k, k, smooth);
  }
  function centerOn(id, smooth) {
    var d = P[id];
    if (!d) return;
    var r = rect(), k = Math.max(T.k, 1), w = r.width - rightInset();
    camTo(w / 2 - d.x * k, r.height / 2 - d.y * k, k, smooth);
  }
  function zoomAt(f, cx, cy) {
    var k = Math.max(KMIN, Math.min(KMAX, T.k * f));
    T.x = cx - (cx - T.x) * (k / T.k); T.y = cy - (cy - T.y) * (k / T.k); T.k = k;
    st.camTouched = true;
    applyTransform();
  }
  function toGraph(p) { return { x: (p.x - T.x) / T.k, y: (p.y - T.y) / T.k }; }
  function local(e) { var r = rect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }

  // ------------------------------------------------------------------ 指標：拖曳節點（相鄰節點隨模擬移動）、拖曳背景平移、雙指縮放、點選、連按兩下
  var pointerFocus = false, drag = null, pointers = {}, pinch = null, hintTimer = null, lastTap = { id: null, t: 0 };
  svg.addEventListener("pointerdown", function (e) {
    if (e.button && e.button !== 0) return;
    pointers[e.pointerId] = local(e);
    var ids = Object.keys(pointers);
    if (ids.length === 2) {
      if (drag && drag.node) releaseNode(drag);
      var a = pointers[ids[0]], b = pointers[ids[1]];
      pinch = { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, k: T.k, mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, tx: T.x, ty: T.y };
      drag = null;
      return;
    }
    var g = e.target.closest(".kg-node"), p = local(e);
    if (g) { drag = { node: g._n.id, sx: p.x, sy: p.y, moved: false, pid: e.pointerId }; svg.setPointerCapture(e.pointerId); return; }
    if (e.pointerType === "touch" && !st.max) { drag = { blankTouch: true, sx: e.clientX, sy: e.clientY, moved: false }; return; }   // 單指在空白處：捲動頁面
    drag = { pan: true, sx: p.x, sy: p.y, ox: T.x, oy: T.y, moved: false };
    svg.setPointerCapture(e.pointerId);
  });
  svg.addEventListener("pointermove", function (e) {
    if (!(e.pointerId in pointers)) { hoverFromEvent(e); return; }
    pointers[e.pointerId] = local(e);
    var ids = Object.keys(pointers);
    if (pinch && ids.length === 2) {
      var a = pointers[ids[0]], b = pointers[ids[1]], d = Math.hypot(a.x - b.x, a.y - b.y);
      var k = Math.max(KMIN, Math.min(KMAX, pinch.k * d / pinch.d)), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      T.x = mx - (pinch.mx - pinch.tx) * (k / pinch.k); T.y = my - (pinch.my - pinch.ty) * (k / pinch.k); T.k = k;
      st.camTouched = true; applyTransform();
      return;
    }
    if (!drag) return;
    if (drag.blankTouch) { if (Math.abs(e.clientX - drag.sx) + Math.abs(e.clientY - drag.sy) > 8) drag.moved = true; return; }
    var p = local(e), dx = p.x - drag.sx, dy = p.y - drag.sy;
    if (!drag.moved && Math.abs(dx) + Math.abs(dy) < 4) return;
    if (drag.node) {
      var d = P[drag.node];
      if (!drag.moved) {
        drag.moved = true;
        root.classList.add("is-dragging-node");
        st.hover = drag.node; lightUp();
        if (sim) { root.setAttribute("data-sim", "running"); if (animate()) sim.alphaTarget(0.3).restart(); }
      }
      var gp = toGraph(p);
      d.fx = gp.x; d.fy = gp.y;
      if (!animate() && sim) { sim.alpha(0.3); sim.tick(); ticks++; draw(); }   // 減少動態：只隨手指移動，不自行動畫
      return;
    }
    drag.moved = true;
    root.classList.add("is-dragging");
    T.x = drag.ox + dx; T.y = drag.oy + dy; st.camTouched = true;
    applyTransform();
  });
  function releaseNode(dr) {
    var d = P[dr.node];
    root.classList.remove("is-dragging-node");
    if (!d) return;
    if (!(st.view === "local" && dr.node === st.center)) { d.fx = null; d.fy = null; }
    if (sim) { sim.alphaTarget(0); reheat(0.1); }
    st.hover = null; lightUp();
  }
  function end(e) {
    delete pointers[e.pointerId];
    if (Object.keys(pointers).length < 2) pinch = null;
    if (!drag) return;
    var dr = drag; drag = null;
    root.classList.remove("is-dragging");
    if (e.type !== "pointerup") { if (dr.node && dr.moved) releaseNode(dr); return; }
    if (dr.node) {
      if (dr.moved) { releaseNode(dr); return; }
      var now = performance.now();
      if (lastTap.id === dr.node && now - lastTap.t < 380) { lastTap.id = null; enterLocal(dr.node); return; }
      lastTap = { id: dr.node, t: now };
      select(dr.node, { viaPointer: true });
      return;
    }
    if (!dr.moved) deselect();
  }
  svg.addEventListener("pointerup", end);
  svg.addEventListener("pointercancel", end);
  svg.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse" && !drag && st.hover) { st.hover = null; lightUp(); } });
  function hoverFromEvent(e) {
    if (e.pointerType !== "mouse" || drag) return;
    var g = e.target.closest && e.target.closest(".kg-node"), id = g ? g._n.id : null;
    if (id !== st.hover) { st.hover = id; lightUp(); }
  }
  svg.addEventListener("wheel", function (e) {
    if (e.ctrlKey || e.metaKey || st.max) {             // 觸控板雙指縮放也會送出 ctrlKey；最大化時沒有頁面可捲動
      e.preventDefault();
      var p = local(e);
      zoomAt(Math.exp(-e.deltaY * 0.0035), p.x, p.y);
      return;
    }
    var hint = q("[data-kg-wheel-hint]");                 // 一般滾輪：捲動頁面，只顯示提示
    hint.hidden = false;
    clearTimeout(hintTimer);
    hintTimer = setTimeout(function () { hint.hidden = true; }, 1400);
  }, { passive: false });

  // ------------------------------------------------------------------ 選取、局部圖譜
  function select(id, opts) {
    if (!byId[id]) return;
    st.selected = id;
    setFocusable(id);
    if (opts && opts.viaPointer && nodeEls[id]) { pointerFocus = true; nodeEls[id].focus({ preventScroll: true }); pointerFocus = false; }
    renderDetail(id);
    lightUp();
    if (opts && opts.center) centerOn(id, true);
    writeHash();
    status.textContent = "已選取：" + nameOf(byId[id]) + "（連按兩下或按 L 進入局部圖譜）";
  }
  function deselect() {
    if (st.view === "local") return;                       // 局部圖譜一定有中心
    if (!st.selected) return;
    st.selected = null;
    renderDetail(null);
    lightUp();
    writeHash();
  }
  function enterLocal(id) {
    if (!byId[id] || !isPage(byId[id]) && byId[id].type !== "volume") { select(id); return; }
    if (st.view === "local" && st.center && st.center !== id) st.back.push(st.center);
    st.center = id; st.selected = id;
    st.camTouched = false;
    if (st.view === "local") render(true); else setView("local");
    setFocusable(id);
    if (nodeEls[id]) nodeEls[id].focus({ preventScroll: true });
  }

  // ------------------------------------------------------------------ 鍵盤
  function setFocusable(id) {
    if (focusId && nodeEls[focusId]) nodeEls[focusId].setAttribute("tabindex", "-1");
    focusId = id;
    if (id && nodeEls[id]) nodeEls[id].setAttribute("tabindex", "0");
  }
  function nearest(fromId, dir) {
    var best = null, bestScore = Infinity, f = P[fromId];
    net.ids.forEach(function (id) {
      if (id === fromId) return;
      var d = P[id], dx = d.x - f.x, dy = d.y - f.y;
      var main = dir === "ArrowRight" ? dx : dir === "ArrowLeft" ? -dx : dir === "ArrowDown" ? dy : -dy;
      var side = (dir === "ArrowRight" || dir === "ArrowLeft") ? Math.abs(dy) : Math.abs(dx);
      if (main <= 0 || side > main * 2.5) return;
      var score = main + side * 2;
      if (score < bestScore) { bestScore = score; best = id; }
    });
    return best;
  }
  gNodes.addEventListener("keydown", function (e) {
    var g = e.target.closest(".kg-node");
    if (!g) return;
    var n = g._n;
    if (/^Arrow/.test(e.key)) {
      e.preventDefault();
      var m = nearest(n.id, e.key);
      if (m) {
        setFocusable(m); nodeEls[m].focus({ preventScroll: true });
        var r = rect(), d = P[m], sx = T.x + d.x * T.k, sy = T.y + d.y * T.k;
        if (sx < 30 || sy < 30 || sx > r.width - 30 || sy > r.height - 30) centerOn(m, true);
        status.textContent = TYPE_LABEL[byId[m].type] + "：" + nameOf(byId[m]) + "（Enter 選取）";
      }
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      if (e.key === "Enter" && st.selected === n.id && n.url && isPage(n)) { window.location.href = prefix + n.url; return; }
      select(n.id);
    } else if (e.key === "l" || e.key === "L") {
      e.preventDefault(); enterLocal(n.id);
    } else if (e.key === "Escape") {
      if (st.max) return;
      e.preventDefault();
      if (st.view === "local" && st.back.length) { var prev = st.back.pop(); st.center = prev; st.selected = prev; render(true); setFocusable(prev); if (nodeEls[prev]) nodeEls[prev].focus(); }
      else deselect();
    }
  });
  // 只有鍵盤焦點才當成「滑過」高亮；以滑鼠點選時焦點也會移到節點，但不應在點空白取消選取後仍留著高亮
  gNodes.addEventListener("focusin", function (e) { var g = e.target.closest(".kg-node"); if (g) { setFocusable(g._n.id); if (!pointerFocus) { st.hover = g._n.id; lightUp(); } } });
  gNodes.addEventListener("focusout", function () { if (st.hover) { st.hover = null; lightUp(); } });

  // ------------------------------------------------------------------ 學習路徑（只用先修；方向性版面）
  function prereqOf(id) { return (adj[id] || []).map(function (k) { return pairs[k]; }).filter(function (p) { return p.prereq && p.prereq.to === id && visible(p.prereq.from); }).map(function (p) { return p.prereq.from; }); }
  function nextOf(id) { return (adj[id] || []).map(function (k) { return pairs[k]; }).filter(function (p) { return p.prereq && p.prereq.from === id && visible(p.prereq.to); }).map(function (p) { return p.prereq.to; }); }
  function bfs(id, step) {
    var dist = {}, qq = [id]; dist[id] = 0;
    while (qq.length) { var x = qq.shift(); step(x).forEach(function (y) { if (!(y in dist)) { dist[y] = dist[x] + 1; qq.push(y); } }); }
    delete dist[id];
    return dist;
  }
  function renderPath() {
    var box = q("[data-kg-cols]"), note = q("[data-kg-path-note]");
    box.textContent = ""; note.textContent = "";
    var c = byId[st.center], cols = {}, colOf = {}, dist = {};
    if (!isPage(c)) {
      var firstChild = (childrenOf[c.id] || []).filter(function (x) { return isPage(byId[x]); })[0];
      if (firstChild) { st.center = firstChild; c = byId[firstChild]; }
    }
    if (st.whole) {
      var members = data.nodes.filter(function (n) { return isPage(n) && n.chapter === c.chapter && visible(n.id); });
      var layer = {}, changed = true, guard = 0;
      members.forEach(function (n) { layer[n.id] = 0; });
      while (changed && guard++ < 100) {
        changed = false;
        members.forEach(function (n) { prereqOf(n.id).forEach(function (p) { if (p in layer && layer[n.id] < layer[p] + 1) { layer[n.id] = layer[p] + 1; changed = true; } }); });
      }
      members.forEach(function (n) { (cols[layer[n.id]] = cols[layer[n.id]] || []).push(n.id); colOf[n.id] = layer[n.id]; });
    } else {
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
    var relN = groupsFor(c.id).related.length;
    if (keys.length <= 1) note.textContent = "「" + c.title + "」沒有設定「建議先學」的關聯，所以畫不出學習路徑。可以改看「局部圖譜」中的相關頁面" + (relN ? "（" + relN + " 頁）" : "") + "。";
    else note.textContent = "學習路徑只使用「建議先學」關聯（來自課程路線與文章設定）；「相關」不代表先後順序，" + (relN ? "「" + c.title + "」的 " + relN + " 個相關頁面請看「局部圖譜」。" : "所以不畫在這裡。");
    box.classList.toggle("is-whole", st.whole);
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
  var overlayQueued = false, pathHover = null;
  function queueOverlay() { if (overlayQueued) return; overlayQueued = true; requestAnimationFrame(function () { overlayQueued = false; drawOverlay(); }); }
  function drawOverlay() {
    var box = q("[data-kg-cols]");
    if (st.view !== "path" || !box || !box.offsetParent) return;
    var svgO = box.querySelector(".kg-overlay");
    if (!svgO) {
      svgO = el("svg", { "class": "kg-overlay", "aria-hidden": "true", focusable: "false" });
      var defs = el("defs", {});
      ["pre", "act"].forEach(function (k) {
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
    (box._arrows || []).forEach(function (x) {
      var pa = box.querySelector('.kg-pill[data-id="' + x[0] + '"]'), pb = box.querySelector('.kg-pill[data-id="' + x[1] + '"]');
      if (!pa || !pb) return;
      var active = x[0] === st.center || x[1] === st.center || x[0] === pathHover || x[1] === pathHover;
      var a = pa.getBoundingClientRect(), b = pb.getBoundingClientRect();
      var ax = a.left - br.left + box.scrollLeft, ay = a.top - br.top, bx = b.left - br.left + box.scrollLeft, by = b.top - br.top, d;
      if (bx > ax + a.width - 2) {
        var sx = ax + a.width, sy = ay + a.height / 2, ex = bx, ey = by + b.height / 2, dx = Math.max(20, (ex - sx) / 2);
        d = "M" + sx + " " + sy + " C" + (sx + dx) + " " + sy + " " + (ex - dx) + " " + ey + " " + ex + " " + ey;
      } else if (Math.abs(bx - ax) < 8) {
        var rx1 = ax + a.width, sy4 = ay + a.height / 2, ey4 = by + b.height / 2, bulge = Math.min(60, 16 + Math.abs(ey4 - sy4) / 6);
        d = "M" + rx1 + " " + sy4 + " C" + (rx1 + bulge) + " " + sy4 + " " + (rx1 + bulge) + " " + ey4 + " " + (bx + b.width) + " " + ey4;
      } else {
        var down = by > ay, s3 = { x: ax + a.width / 2, y: down ? ay + a.height : ay }, e3 = { x: bx + b.width / 2, y: down ? by : by + b.height };
        var off = Math.max(18, Math.abs(e3.y - s3.y) / 2) * (down ? 1 : -1);
        d = "M" + s3.x + " " + s3.y + " C" + s3.x + " " + (s3.y + off) + " " + e3.x + " " + (e3.y - off) + " " + e3.x + " " + e3.y;
      }
      var path = el("path", { d: d, "class": "kg-ov kg-ov-prerequisite" + (active ? " is-active" : "") });
      path.setAttribute("marker-end", "url(#kg-ov-" + (active ? "act" : "pre") + ")");
      svgO.appendChild(path);
    });
  }

  // ------------------------------------------------------------------ 詳細資訊（只在選取時顯示）
  function chip(id, tags) {
    var n = byId[id], b = h("button", "kg-chip");
    b.type = "button"; b.setAttribute("data-kg-select", id);
    b.appendChild(h("span", "kg-chip-name", nameOf(n)));
    if (tags && tags.length) b.appendChild(h("span", "kg-chip-why", tags.join("・")));
    if (!visible(id)) { b.classList.add("is-filtered"); b.title = "目前被篩選隱藏"; }
    return b;
  }
  function goBtn(label, target) { var b = h("button", "kg-btn kg-btn-text", label); b.type = "button"; b.setAttribute("data-kg-goto", target); return b; }
  function renderDetail(id) {
    detail.textContent = "";
    if (!id || !byId[id]) { detail.hidden = true; root.classList.remove("has-detail"); queueLabels(); return; }
    detail.hidden = false; root.classList.add("has-detail");
    var n = byId[id], par = parentOf[id] && byId[parentOf[id]];
    var head = h("div", "kg-detail-head");
    head.appendChild(h("p", "kg-detail-kind", TYPE_LABEL[n.type] + (n.type === "lesson" ? " " + n.label : "") + (par ? "・" + nameOf(par) : "")));
    if (st.view === "global") {
      var x = h("button", "kg-detail-close"); x.type = "button"; x.setAttribute("data-kg-act", "deselect"); x.setAttribute("aria-label", "取消選取");
      x.textContent = "×"; head.appendChild(x);
    }
    detail.appendChild(head);
    detail.appendChild(h("h2", "kg-detail-title", nameOf(n)));
    if (n.summary) detail.appendChild(h("p", "kg-detail-sum", n.summary));
    var acts = h("div", "kg-detail-actions");
    if (n.url && isPage(n)) { var a = h("a", "btn btn-sm", "前往文章"); a.href = prefix + n.url; acts.appendChild(a); }
    else if (n.url) { var a2 = h("a", "text-link", "在學習路線查看"); a2.href = prefix + n.url; acts.appendChild(a2); }
    if (isPage(n) && !(st.view === "local" && st.center === id)) acts.appendChild(goBtn("局部圖譜", "local:" + id));
    if (isPage(n) && st.view !== "path") acts.appendChild(goBtn("學習路徑", "path:" + id));
    detail.appendChild(acts);
    var g = groupsFor(id), dl = h("dl", "kg-detail-rel"), total = 0;
    ["prereq", "next", "related", "links", "parent", "children"].forEach(function (grp) {
      var ids = g[grp];
      if (!ids.length) return;
      total += ids.length;
      var row = h("div"); row.appendChild(h("dt", null, GROUP_LABEL[grp] + "（" + ids.length + "）"));
      var dd = h("dd");
      ids.forEach(function (o) {
        var p = pairs[key(id, o)];
        var tags = p ? reasons(p, id).filter(function (t) { return (grp === "prereq" || grp === "next") ? !/先學/.test(t) : grp === "related" ? !/相關/.test(t) : !/內文/.test(t); }) : [];
        dd.appendChild(chip(o, tags));
      });
      row.appendChild(dd); dl.appendChild(row);
    });
    queueLabels();
    if (total) {
      var more = h("details", "kg-detail-more"); more.open = true;
      more.appendChild(h("summary", null, "關聯（" + total + "）"));
      more.appendChild(dl);
      detail.appendChild(more);
    }
  }
  detail.addEventListener("click", function (e) {
    var g = e.target.closest("[data-kg-goto]");
    if (g) { goto(g.getAttribute("data-kg-goto")); return; }
    var b = e.target.closest("[data-kg-select]");
    if (b) goTo(b.getAttribute("data-kg-select"));
  });
  function goto(spec) {
    var parts = spec.split(":"), v = parts[0], id = parts[1];
    if (v === "global") { st.back = []; clearFixed(); st.camTouched = false; setView("global"); if (st.selected && nodeEls[st.selected]) nodeEls[st.selected].focus({ preventScroll: true }); return; }
    if (v === "local") { enterLocal(id); return; }
    st.center = id; st.selected = id;
    setView(v);
    var p = root.querySelector('.kg-pill[data-id="' + id + '"]'); if (p) p.focus({ preventScroll: true });
  }
  function revealFiltered(id) {
    var n = byId[id], changed = false;
    var tb = q('[data-kg-type][value="' + n.type + '"]'); if (tb && !tb.checked) { tb.checked = true; changed = true; }
    var cb = q('[data-kg-chapter="' + n.chapter + '"]'); if (cb && !cb.checked) { cb.checked = true; changed = true; }
    if (changed) readSettings();
    return changed;
  }
  function goTo(id) {
    if (!byId[id]) return;
    var changed = revealFiltered(id);
    if (st.view === "path") { st.center = isPage(byId[id]) ? id : st.center; st.selected = st.center; renderPath(); renderDetail(st.center); writeHash(); var p = root.querySelector('.kg-pill[data-id="' + st.center + '"]'); if (p) p.focus({ preventScroll: true }); return; }
    if (st.view === "local") {
      if (net.ids.indexOf(id) >= 0 && !changed) { select(id, { center: true }); if (nodeEls[id]) nodeEls[id].focus({ preventScroll: true }); return; }
      enterLocal(id); return;
    }
    if (changed) renderNet(false);
    select(id, { center: true });
    if (nodeEls[id]) nodeEls[id].focus({ preventScroll: true });
  }

  // ------------------------------------------------------------------ 搜尋：選取結果後在圖上定位
  function runSearch() {
    var qv = norm(search.value.trim());
    results.textContent = "";
    if (!qv) { results.hidden = true; searchStatus.textContent = ""; root.classList.remove("has-no-result"); return; }
    var list = data.nodes.filter(function (n) { return norm(n.title + " " + n.label + " " + n.id + " " + n.summary).indexOf(qv) >= 0; });
    list.sort(function (a, b) { return (norm(a.title).indexOf(qv) === 0 ? 0 : 1) - (norm(b.title).indexOf(qv) === 0 ? 0 : 1) || (isPage(a) ? 0 : 1) - (isPage(b) ? 0 : 1); });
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
    searchStatus.textContent = "已在圖上定位：" + nameOf(byId[id]);
    goTo(id);
  });
  document.addEventListener("click", function (e) { if (!e.target.closest(".kg-search")) results.hidden = true; });

  // ------------------------------------------------------------------ 工具列、設定面板、最大化
  function setMax(on) {
    st.max = on;
    root.classList.toggle("is-max", on);
    document.documentElement.classList.toggle("kg-max-open", on);
    var b = q("[data-kg-act=max]");
    b.setAttribute("aria-pressed", on ? "true" : "false");
    b.setAttribute("aria-label", on ? "還原圖譜大小（Esc）" : "最大化圖譜（Esc 還原）");
    requestAnimationFrame(function () { if (st.view !== "path") fit(false); else queueOverlay(); });
  }
  function toggleSettings(open) {
    var b = q("[data-kg-act=settings]");
    var on = open === undefined ? settingsEl.hidden : open;
    settingsEl.hidden = !on;
    b.setAttribute("aria-expanded", on ? "true" : "false");
    queueLabels();
  }
  root.addEventListener("click", function (e) {
    var t = e.target.closest("[data-kg-view]");
    if (t) { if (t.getAttribute("data-kg-view") === "global") { st.back = []; clearFixed(); st.camTouched = false; } setView(t.getAttribute("data-kg-view")); return; }
    var gt = e.target.closest(".kg-local-bar [data-kg-goto]");
    if (gt) { goto(gt.getAttribute("data-kg-goto")); return; }
    var p = e.target.closest(".kg-pill");
    if (p && root.contains(p)) {
      var id = p.getAttribute("data-id");
      st.center = id; st.selected = id; renderPath(); renderDetail(id); writeHash();
      var again = root.querySelector('.kg-pill[data-id="' + id + '"]'); if (again) again.focus({ preventScroll: true });
      return;
    }
    var b = e.target.closest("[data-kg-act]");
    if (!b) return;
    var r = rect(), act = b.getAttribute("data-kg-act");
    if (act === "zoom-in") zoomAt(1.25, r.width / 2, r.height / 2);
    else if (act === "zoom-out") zoomAt(0.8, r.width / 2, r.height / 2);
    else if (act === "fit") { st.camTouched = false; fit(true); }
    else if (act === "reset") { Object.keys(P).forEach(function (k) { delete P[k]; }); st.camTouched = false; renderNet(true); }
    else if (act === "max") setMax(!st.max);
    else if (act === "settings") toggleSettings();
    else if (act === "deselect") { deselect(); var f = focusId && nodeEls[focusId]; if (f) { pointerFocus = e.detail > 0; f.focus({ preventScroll: true }); pointerFocus = false; } }
    else if (act === "whole") { st.whole = !st.whole; b.setAttribute("aria-pressed", st.whole ? "true" : "false"); renderPath(); }
    else if (act === "defaults") resetSettings();
  });
  function resetSettings() {
    qa("[data-kg-rel], [data-kg-type], [data-kg-chapter]").forEach(function (c) { c.checked = true; });
    qa("[data-kg-depth]").forEach(function (c) { c.checked = +c.value === DEFAULTS.depth; });
    qa("[data-kg-set]").forEach(function (c) {
      var k = c.getAttribute("data-kg-set");
      if (c.type === "checkbox") c.checked = DEFAULTS[k]; else c.value = DEFAULTS[k];
    });
    readSettings();
    textCache = {}; widthCache = {};
    render(false);
  }
  settingsEl.addEventListener("input", function (e) {
    var c = e.target, k = c.getAttribute("data-kg-set");
    readSettings();
    if (k === "line") return;
    if (k === "labels") { labelPass(); return; }
    if (k === "arrows") { setArrows(); draw(); return; }
    if (k === "size") { net.ids.forEach(sizeNode); if (sim) { sim.force("collide").radius(function (d) { return d.r + 7; }); reheat(0.3); } draw(); return; }
    if (k === "repel" || k === "distance") {
      if (!sim) return;
      sim.force("charge").strength(function (d) { return -S.repel * (d.n.type === "volume" || d.n.type === "chapter" ? 1.8 : 1); }).distanceMax(Math.max(400, S.distance * 8));
      sim.force("link").distance(function (l) { return l.kind === "belongs-to" ? S.distance * 0.75 : S.distance; });
      reheat(0.5);
    }
  });
  settingsEl.addEventListener("change", function (e) {
    var c = e.target;
    if (c.hasAttribute("data-kg-set")) return;
    readSettings();
    if (c.hasAttribute("data-kg-depth") && st.view !== "local") return;
    if (st.view !== "path") {
      if (st.view === "local" && !visible(st.center)) st.center = defaultCenter();
      if (st.selected && !visible(st.selected)) { st.selected = st.view === "local" ? st.center : null; }
      renderNet(false); renderDetail(st.selected); writeHash();
    } else { renderPath(); }
  });
  // 學習路徑：滑過或聚焦一頁時，加深它的箭頭
  function pillHover(e, on) {
    var p = e.target.closest && e.target.closest(".kg-pill");
    if (!p || st.view !== "path") return;
    pathHover = on ? p.getAttribute("data-id") : null;
    queueOverlay();
  }
  root.addEventListener("mouseover", function (e) { pillHover(e, true); });
  root.addEventListener("mouseout", function (e) { pillHover(e, false); });
  root.addEventListener("focusin", function (e) { pillHover(e, true); });
  root.addEventListener("focusout", function (e) { pillHover(e, false); });
  // 模式分頁：左右鍵切換（WAI-ARIA Tabs）
  q(".kg-tabs").addEventListener("keydown", function (e) {
    var tabs = qa("[data-kg-view]"), i = tabs.indexOf(document.activeElement);
    if (i < 0 || (e.key !== "ArrowRight" && e.key !== "ArrowLeft")) return;
    e.preventDefault();
    var t = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
    setView(t.getAttribute("data-kg-view")); t.focus();
  });
  root.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && st.max) { e.preventDefault(); setMax(false); return; }
    if (e.key === "Escape" && !settingsEl.hidden && settingsEl.contains(e.target)) { toggleSettings(false); q("[data-kg-act=settings]").focus(); return; }
    if (st.view === "path" || e.target.closest("input, textarea, select, [role=tab], .kg-settings")) return;
    var r = rect();
    if (e.key === "+" || e.key === "=") { e.preventDefault(); zoomAt(1.25, r.width / 2, r.height / 2); }
    else if (e.key === "-") { e.preventDefault(); zoomAt(0.8, r.width / 2, r.height / 2); }
    else if (e.key === "0") { e.preventDefault(); st.camTouched = false; fit(true); }
  });
  var lastW = 0, lastH = 0;
  function setLayout() { root.setAttribute("data-layout", canvas.clientWidth >= canvas.clientHeight ? "wide" : "tall"); }
  function onResize() {
    if (!data) return;
    setLayout();
    var w = canvas.clientWidth, hh = canvas.clientHeight;
    if (st.view !== "path" && (Math.abs(w - lastW) > 40 || Math.abs(hh - lastH) > 40)) { lastW = w; lastH = hh; if (!st.camTouched) fit(false); }
    queueLabels(); queueOverlay();
  }
  if (window.ResizeObserver) new ResizeObserver(onResize).observe(canvas); else window.addEventListener("resize", onResize);
  if (coarse && coarse.addEventListener) coarse.addEventListener("change", queueLabels);
})();
