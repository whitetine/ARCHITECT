/* ARCHITECT Knowledge Graph（Phase 5.7）：SVG + Vanilla JavaScript，無第三方套件。
 * 資料：assets/graph.json（scripts/build.py 由 chapters.yaml、curriculum、front matter、backlinks 產生；版面已在建置時算好）。
 * 文字一律以 textContent 寫入；不執行字串程式碼，也不把字串當成 HTML 解析。
 */
(function () {
  "use strict";
  var root = document.getElementById("kg");
  if (!root) return;
  var NS = "http://www.w3.org/2000/svg";
  // 節點圖形與標籤以「螢幕像素」為單位（像地圖標記）：縮放只改變節點之間的距離，不會把文字縮到看不清楚。
  var LABEL_PX = 13;
  var MINOR_FACTOR = 1.7;       // 縮放到「全圖」的 1.7 倍以上，才顯示所有單元與概念的名稱
  var R = { chapter: 16, volume: 13, lesson: 7, concept: 8 };
  var HIT = 22;                 // 透明的點擊範圍半徑（44px 目標）
  var fitK = 1, tall = false;
  var TYPE_LABEL = { chapter: "章節", volume: "冊", lesson: "課程單元", concept: "概念頁" };
  var GROUPS = [["parent", "屬於"], ["prereq", "建議先學"], ["next", "學完可接著學"], ["related", "相關"],
                ["links", "內文提到"], ["linked_by", "被這些頁面提到"], ["children", "包含"]];
  var prefix = document.documentElement.getAttribute("data-root") || "";
  var svg = root.querySelector(".kg-svg"), view = svg.querySelector(".kg-view");
  var gEdges = view.querySelector(".kg-edges"), gNodes = view.querySelector(".kg-nodes");
  var detail = root.querySelector("[data-kg-detail]"), status = root.querySelector("[data-kg-status]");
  var search = root.querySelector("#kg-search"), results = root.querySelector("[data-kg-results]");
  var data, byId = {}, rel = {}, nodeEls = {}, edgeEls = [], T = { x: 0, y: 0, k: 1 };
  var selected = null, focusId = null, matches = {};

  function el(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function h(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
  function norm(s) { return String(s || "").normalize("NFKC").toLowerCase(); }
  function nameOf(n) { return n.type === "volume" ? n.label + "：" + n.title : (n.type === "chapter" && n.title !== n.label ? n.label + "：" + n.title : n.title); }

  // ------------------------------------------------------------------ 載入
  fetch(prefix + "assets/graph.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(init).catch(function () {
      root.classList.add("is-failed");
      status.textContent = "無法載入圖譜資料；請改用下方的關聯清單。";
    });

  function init(d) {
    var t0 = performance.now();
    data = d;
    // 記住建置時的位置，供「重設視角」還原被拖曳的節點
    // 直式畫面（手機）使用建置時另外算好的直式版面
    var r0 = rect();
    tall = r0.width < r0.height * 0.85;
    root.setAttribute("data-layout", tall ? "tall" : "wide");
    data.nodes.forEach(function (n) {
      byId[n.id] = n; rel[n.id] = {};
      if (tall && n.tx !== undefined) { n.x = n.tx; n.y = n.ty; }
      n._x0 = n.x; n._y0 = n.y;
    });
    function put(id, key, other) { var g = rel[id][key] = rel[id][key] || []; if (g.indexOf(other) < 0) g.push(other); }
    data.edges.forEach(function (e) {
      if (!byId[e.from] || !byId[e.to]) return;
      if (e.type === "prerequisite") { put(e.to, "prereq", e.from); put(e.from, "next", e.to); }
      else if (e.type === "related") { put(e.from, "related", e.to); put(e.to, "related", e.from); }
      else if (e.type === "backlink") { put(e.from, "links", e.to); put(e.to, "linked_by", e.from); }
      else if (e.type === "belongs-to") { put(e.from, "parent", e.to); put(e.to, "children", e.from); }
    });
    var fragE = document.createDocumentFragment(), fragN = document.createDocumentFragment();
    data.edges.forEach(function (e) {
      if (!byId[e.from] || !byId[e.to]) return;
      var line = el("line", { "class": "kg-edge kg-edge-" + e.type + (e.cross_chapter ? " is-cross" : "") });
      if (e.type === "prerequisite") line.setAttribute("marker-end", "url(#kg-arrow)");
      line._e = e;
      edgeEls.push(line);
      fragE.appendChild(line);
    });
    data.nodes.forEach(function (n, i) {
      var g = el("g", { "class": "kg-node kg-" + n.type + (n.color ? " t-" + n.color : ""), tabindex: "-1", role: "button",
                       "data-id": n.id, "aria-label": TYPE_LABEL[n.type] + "：" + nameOf(n) });
      var glyph = el("g", { "class": "kg-glyph" }), shape, rv = R.volume, rc = R.concept;
      if (n.type !== "chapter") glyph.appendChild(el("circle", { r: HIT, "class": "kg-hit" }));
      if (n.type === "chapter") shape = el("rect", { x: -60, y: -R.chapter, width: 120, height: R.chapter * 2, rx: 3, "class": "kg-shape" });
      else if (n.type === "volume") shape = el("rect", { x: -rv, y: -rv, width: rv * 2, height: rv * 2, rx: 2, "class": "kg-shape" });
      else if (n.type === "lesson") shape = el("circle", { r: R.lesson, "class": "kg-shape" });
      else shape = el("path", { d: "M0 " + (-rc) + " L" + rc + " 0 L0 " + rc + " L" + (-rc) + " 0 Z", "class": "kg-shape" });
      glyph.appendChild(shape);
      if (n.type === "volume") glyph.appendChild(el("rect", { x: -rv, y: -rv, width: 4, height: rv * 2, "class": "kg-spine" }));
      var label = el("text", { "class": "kg-label" + (n.type === "lesson" || n.type === "concept" ? " kg-label-minor" : ""),
                               "text-anchor": "middle", "font-size": LABEL_PX,
                               y: n.type === "chapter" ? 4.5 : R[n.type] + 15 },
                     n.type === "chapter" ? (n.title !== n.label ? n.label + "｜" + n.title : n.label) : n.title);
      glyph.appendChild(label);
      g.appendChild(glyph);
      g._n = n; g._label = label; g._glyph = glyph; g._shape = shape;
      nodeEls[n.id] = g;
      fragN.appendChild(g);
    });
    gEdges.appendChild(fragE);
    gNodes.appendChild(fragN);
    // 章節方塊依標題寬度調整
    data.nodes.forEach(function (n) {
      if (n.type !== "chapter") return;
      var g = nodeEls[n.id], w = 120;
      try { w = Math.max(120, g._label.getComputedTextLength() + 28); } catch (e) { /* 無法量測時用預設寬度 */ }
      g._shape.setAttribute("x", -w / 2); g._shape.setAttribute("width", w);
    });
    buildFilters();
    applyFilters();
    fit();
    var first = data.nodes.filter(function (n) { return n.type === "chapter"; })[0] || data.nodes[0];
    if (first) setFocusable(first.id);
    root.classList.add("is-ready");
    root.setAttribute("data-render-ms", String(Math.round(performance.now() - t0)));
  }

  // ------------------------------------------------------------------ 幾何
  function placeAll() { data.nodes.forEach(function (n) { place(n); }); edgeEls.forEach(placeEdge); }
  function place(n) { nodeEls[n.id].setAttribute("transform", "translate(" + n.x + " " + n.y + ")"); }
  function placeEdge(line) {
    var a = byId[line._e.from], b = byId[line._e.to];
    var dx = b.x - a.x, dy = b.y - a.y, d = Math.sqrt(dx * dx + dy * dy) || 1;
    var ra = (R[a.type] + 2) / T.k, rb = (R[b.type] + (line._e.type === "prerequisite" ? 3 : 2)) / T.k;
    line.setAttribute("x1", a.x + dx / d * ra); line.setAttribute("y1", a.y + dy / d * ra);
    line.setAttribute("x2", b.x - dx / d * rb); line.setAttribute("y2", b.y - dy / d * rb);
  }
  function applyTransform() {
    view.setAttribute("transform", "translate(" + T.x + " " + T.y + ") scale(" + T.k + ")");
    var inv = "scale(" + (1 / T.k).toFixed(5) + ")";
    data.nodes.forEach(function (n) { nodeEls[n.id]._glyph.setAttribute("transform", inv); });
    edgeEls.forEach(placeEdge);
    root.classList.toggle("is-zoomed", T.k >= fitK * MINOR_FACTOR);
    root.setAttribute("data-zoom", T.k.toFixed(3));
  }
  function rect() { return svg.getBoundingClientRect(); }
  function fit() {
    var vis = data.nodes.filter(function (n) { return !nodeEls[n.id].hasAttribute("data-hidden"); });
    if (!vis.length) vis = data.nodes;
    var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    vis.forEach(function (n) { x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y); x1 = Math.max(x1, n.x); y1 = Math.max(y1, n.y); });
    var r = rect(), padX = Math.min(90, r.width * 0.12), padY = 50;   // 螢幕像素：保留標籤的空間
    T.k = Math.max(0.05, Math.min(1.6, Math.min((r.width - 2 * padX) / Math.max(1, x1 - x0), (r.height - 2 * padY) / Math.max(1, y1 - y0))));
    if (tall) {   // 直式：以寬度為準、從上方開始，往下拖曳瀏覽其他冊
      T.k = Math.max(0.05, Math.min(1.6, (r.width - 2 * padX) / Math.max(1, x1 - x0)));
      fitK = T.k;
      T.x = r.width / 2 - (x0 + x1) / 2 * T.k;
      T.y = padY - y0 * T.k;
      placeAll(); applyTransform();
      return;
    }
    fitK = T.k;
    T.x = r.width / 2 - (x0 + x1) / 2 * T.k;
    T.y = r.height / 2 - (y0 + y1) / 2 * T.k;
    placeAll();
    applyTransform();
  }
  function zoomAt(f, cx, cy) {
    var k = Math.max(fitK * 0.5, Math.min(fitK * 12, T.k * f));
    T.x = cx - (cx - T.x) * (k / T.k); T.y = cy - (cy - T.y) * (k / T.k); T.k = k;
    applyTransform();
  }
  function ensureVisible(n) {
    var r = rect(), sx = n.x * T.k + T.x, sy = n.y * T.k + T.y, m = 60;
    if (sx < m || sy < m || sx > r.width - m || sy > r.height - m) { T.x = r.width / 2 - n.x * T.k; T.y = r.height / 2 - n.y * T.k; applyTransform(); }
  }

  // ------------------------------------------------------------------ 篩選
  function buildFilters() {
    var chBox = root.querySelector("[data-kg-filter=chapter]");
    (data.chapters || []).forEach(function (c) {
      var lab = h("label", "kg-check"), cb = h("input");
      cb.type = "checkbox"; cb.checked = true; cb.value = c.id; cb.setAttribute("data-kg-chapter", c.id);
      lab.appendChild(cb); lab.appendChild(h("span", null, c.title && c.title !== c.label ? c.label + "：" + c.title : c.label));
      chBox.appendChild(lab);
    });
    root.querySelectorAll(".kg-filters input").forEach(function (cb) { cb.addEventListener("change", function () { applyFilters(); }); });
  }
  function checked(sel) { return Array.prototype.map.call(root.querySelectorAll(sel + ":checked"), function (x) { return x.value; }); }
  function applyFilters() {
    var types = checked("[data-kg-type]"), rels = checked("[data-kg-rel]"), chs = checked("[data-kg-chapter]");
    var shown = 0, shownE = 0;
    data.nodes.forEach(function (n) {
      var on = types.indexOf(n.type) >= 0 && chs.indexOf(n.chapter) >= 0;
      var g = nodeEls[n.id];
      if (on) { g.removeAttribute("data-hidden"); shown++; } else g.setAttribute("data-hidden", "");
    });
    edgeEls.forEach(function (line) {
      var e = line._e;
      var on = rels.indexOf(e.type) >= 0 && !nodeEls[e.from].hasAttribute("data-hidden") && !nodeEls[e.to].hasAttribute("data-hidden");
      if (on) { line.removeAttribute("data-hidden"); shownE++; } else line.setAttribute("data-hidden", "");
    });
    if (selected && nodeEls[selected].hasAttribute("data-hidden")) select(null);
    else if (selected) select(selected, true);
    if (focusId && nodeEls[focusId].hasAttribute("data-hidden")) {
      var f = data.nodes.filter(function (n) { return !nodeEls[n.id].hasAttribute("data-hidden"); })[0];
      if (f) setFocusable(f.id);
    }
    status.textContent = "顯示 " + shown + " 個節點、" + shownE + " 條關聯";
    root.setAttribute("data-shown", shown + "/" + shownE);
  }

  // ------------------------------------------------------------------ 選取與詳細資訊
  function neighbors(id) {
    var out = {};
    edgeEls.forEach(function (line) {
      if (line.hasAttribute("data-hidden")) return;
      if (line._e.from === id) out[line._e.to] = 1;
      if (line._e.to === id) out[line._e.from] = 1;
    });
    return out;
  }
  function select(id, quiet) {
    selected = id;
    root.classList.toggle("has-selection", !!id);
    var nb = id ? neighbors(id) : {};
    data.nodes.forEach(function (n) {
      var g = nodeEls[n.id];
      g.classList.toggle("is-selected", n.id === id);
      g.classList.toggle("is-neighbor", !!nb[n.id]);
      g.setAttribute("aria-pressed", n.id === id ? "true" : "false");
    });
    edgeEls.forEach(function (line) { line.classList.toggle("is-active", !!id && (line._e.from === id || line._e.to === id)); });
    renderDetail(id);
    if (id && !quiet) { setFocusable(id); ensureVisible(byId[id]); }
  }
  function nodeButton(id) {
    var n = byId[id], b = h("button", "kg-chip", nameOf(n));
    b.type = "button"; b.setAttribute("data-kg-select", id);
    if (nodeEls[id].hasAttribute("data-hidden")) { b.classList.add("is-filtered"); b.title = "目前被篩選隱藏"; }
    return b;
  }
  function renderDetail(id) {
    detail.textContent = "";
    if (!id) {
      detail.appendChild(h("p", "kg-detail-empty", "選取一個節點，查看摘要與關聯。"));
      return;
    }
    var n = byId[id];
    detail.appendChild(h("p", "kg-detail-kind", TYPE_LABEL[n.type] + (n.type === "lesson" ? " " + n.label : "")));
    detail.appendChild(h("h2", "kg-detail-title", nameOf(n)));
    if (n.summary) detail.appendChild(h("p", "kg-detail-sum", n.summary));
    if (n.url) {
      var a = h("a", "text-link", n.type === "volume" ? "在學習路線查看這一冊 →" : (n.type === "chapter" ? "" : "前往文章 →"));
      a.href = prefix + n.url;
      if (a.textContent) detail.appendChild(a);
    }
    var dl = h("dl", "kg-detail-rel");
    GROUPS.forEach(function (g) {
      var ids = rel[id][g[0]];
      if (!ids || !ids.length) return;
      var row = h("div"); row.appendChild(h("dt", null, g[1] + "（" + ids.length + "）"));
      var dd = h("dd");
      ids.forEach(function (x) { dd.appendChild(nodeButton(x)); });
      row.appendChild(dd); dl.appendChild(row);
    });
    detail.appendChild(dl);
  }
  detail.addEventListener("click", function (e) {
    var b = e.target.closest("[data-kg-select]");
    if (!b) return;
    var id = b.getAttribute("data-kg-select");
    if (nodeEls[id].hasAttribute("data-hidden")) revealNode(id);
    select(id); nodeEls[id].focus();
  });
  function revealNode(id) {
    var n = byId[id];
    var t = root.querySelector('[data-kg-type][value="' + n.type + '"]'), c = root.querySelector('[data-kg-chapter="' + n.chapter + '"]');
    if (t) t.checked = true; if (c) c.checked = true;
    applyFilters();
  }

  // ------------------------------------------------------------------ 搜尋
  function runSearch() {
    var q = norm(search.value.trim());
    matches = {};
    results.textContent = "";
    data.nodes.forEach(function (n) { nodeEls[n.id].classList.remove("is-match"); });
    root.classList.toggle("has-search", !!q);
    if (!q) { status.textContent = status.textContent.replace(/；搜尋.*$/, ""); return; }
    var list = data.nodes.filter(function (n) { return norm(n.title + " " + n.label + " " + n.id + " " + n.summary).indexOf(q) >= 0; });
    list.sort(function (a, b) { return (norm(a.title).indexOf(q) === 0 ? 0 : 1) - (norm(b.title).indexOf(q) === 0 ? 0 : 1); });
    list.forEach(function (n) { matches[n.id] = 1; nodeEls[n.id].classList.add("is-match"); });
    list.slice(0, 8).forEach(function (n) {
      var li = h("li"); li.appendChild(nodeButton(n.id)); results.appendChild(li);
    });
    var msg = list.length ? "找到 " + list.length + " 個節點" + (list.length > 8 ? "（列出前 8 個）" : "") : "沒有符合「" + search.value.trim() + "」的節點";
    root.querySelector("[data-kg-search-status]").textContent = msg;
  }
  search.addEventListener("input", runSearch);
  search.addEventListener("keydown", function (e) {
    if (e.key === "Enter") {
      e.preventDefault();
      var first = results.querySelector("[data-kg-select]");
      if (first) first.click();
    } else if (e.key === "Escape") { search.value = ""; runSearch(); }
  });
  results.addEventListener("click", function (e) {
    var b = e.target.closest("[data-kg-select]");
    if (!b) return;
    var id = b.getAttribute("data-kg-select");
    if (nodeEls[id].hasAttribute("data-hidden")) revealNode(id);
    select(id); nodeEls[id].focus();
  });

  // ------------------------------------------------------------------ 指標：拖曳節點、平移、縮放（含雙指）
  var drag = null, pointers = {}, pinch = null;
  function local(e) { var r = rect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  svg.addEventListener("pointerdown", function (e) {
    pointers[e.pointerId] = local(e);
    var ids = Object.keys(pointers);
    if (ids.length === 2) {
      var a = pointers[ids[0]], b = pointers[ids[1]];
      pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), k: T.k }; drag = null; return;
    }
    var g = e.target.closest(".kg-node");
    var p = local(e);
    drag = g ? { node: g._n, sx: p.x, sy: p.y, ox: g._n.x, oy: g._n.y, moved: false }
             : { pan: true, sx: p.x, sy: p.y, ox: T.x, oy: T.y, moved: false };
    svg.setPointerCapture(e.pointerId);
    if (g) e.preventDefault();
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
    var p = local(e), dx = p.x - drag.sx, dy = p.y - drag.sy;
    if (!drag.moved && Math.abs(dx) + Math.abs(dy) < 4) return;
    drag.moved = true;
    root.classList.add("is-dragging");
    if (drag.node) {
      drag.node.x = drag.ox + dx / T.k; drag.node.y = drag.oy + dy / T.k;
      place(drag.node);
      edgeEls.forEach(function (line) { if (line._e.from === drag.node.id || line._e.to === drag.node.id) placeEdge(line); });
    } else { T.x = drag.ox + dx; T.y = drag.oy + dy; applyTransform(); }
  });
  function end(e) {
    delete pointers[e.pointerId];
    if (Object.keys(pointers).length < 2) pinch = null;
    if (!drag) return;
    root.classList.remove("is-dragging");
    if (!drag.moved) {
      if (drag.node) { select(drag.node.id === selected ? null : drag.node.id); if (selected) nodeEls[selected].focus(); }
      else select(null);
    }
    drag = null;
  }
  svg.addEventListener("pointerup", end);
  svg.addEventListener("pointercancel", end);
  svg.addEventListener("wheel", function (e) {
    e.preventDefault();
    var p = local(e);
    zoomAt(Math.exp(-e.deltaY * 0.0015), p.x, p.y);
  }, { passive: false });
  root.addEventListener("click", function (e) {
    var b = e.target.closest("[data-kg-act]");
    if (!b) return;
    var r = rect(), act = b.getAttribute("data-kg-act");
    if (act === "zoom-in") zoomAt(1.25, r.width / 2, r.height / 2);
    else if (act === "zoom-out") zoomAt(0.8, r.width / 2, r.height / 2);
    else if (act === "reset") { data.nodes.forEach(function (n) { if (n._x0 !== undefined) { n.x = n._x0; n.y = n._y0; } }); fit(); }
    else if (act === "clear") select(null);
  });

  // ------------------------------------------------------------------ 鍵盤
  function setFocusable(id) {
    if (focusId && nodeEls[focusId]) nodeEls[focusId].setAttribute("tabindex", "-1");
    focusId = id;
    nodeEls[id].setAttribute("tabindex", "0");
  }
  function nearest(from, dir) {
    var best = null, bestScore = Infinity;
    data.nodes.forEach(function (n) {
      if (n.id === from.id || nodeEls[n.id].hasAttribute("data-hidden")) return;
      var dx = n.x - from.x, dy = n.y - from.y;
      var main = dir === "ArrowRight" ? dx : dir === "ArrowLeft" ? -dx : dir === "ArrowDown" ? dy : -dy;
      var side = (dir === "ArrowRight" || dir === "ArrowLeft") ? Math.abs(dy) : Math.abs(dx);
      if (main <= 0 || side > main * 2) return;
      var score = main + side * 2;
      if (score < bestScore) { bestScore = score; best = n; }
    });
    return best;
  }
  gNodes.addEventListener("keydown", function (e) {
    var g = e.target.closest(".kg-node");
    if (!g) return;
    var n = g._n;
    if (/^Arrow/.test(e.key)) {
      e.preventDefault();
      var m = nearest(n, e.key);
      if (m) { setFocusable(m.id); nodeEls[m.id].focus(); ensureVisible(m); status.textContent = TYPE_LABEL[m.type] + "：" + nameOf(m); }
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      if (e.key === "Enter" && selected === n.id && n.url && n.type !== "chapter") { window.location.href = prefix + n.url; return; }
      select(n.id);
    } else if (e.key === "Escape") { select(null); }
  });
  gNodes.addEventListener("focusin", function (e) { var g = e.target.closest(".kg-node"); if (g) { setFocusable(g._n.id); ensureVisible(g._n); } });
  root.addEventListener("keydown", function (e) {
    if (e.target.closest("input, textarea, select")) return;
    var r = rect();
    if (e.key === "+" || e.key === "=") { e.preventDefault(); zoomAt(1.25, r.width / 2, r.height / 2); }
    else if (e.key === "-") { e.preventDefault(); zoomAt(0.8, r.width / 2, r.height / 2); }
    else if (e.key === "0") { e.preventDefault(); fit(); }
  });
  // 清單中的「在圖中顯示」
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("[data-kg-show]");
    if (!a || !data) return;
    e.preventDefault();
    var id = a.getAttribute("data-kg-show");
    if (nodeEls[id].hasAttribute("data-hidden")) revealNode(id);
    root.scrollIntoView({ block: "start" });
    select(id); nodeEls[id].focus();
  });
  window.addEventListener("resize", function () { if (data) applyTransform(); });
})();
