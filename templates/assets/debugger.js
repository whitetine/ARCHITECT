/* ARCHITECT Visual Debugger（Phase 5.5，5.5R 改版）
 * 只「顯示」建置時算好的第 n 步狀態（scripts/experiments.py）；不計算程式的結果、不執行任何程式碼、不使用 eval、不連線。
 * 所有文字以 textContent 寫入，資料中的字元不會被當成 HTML。
 * 每個實驗依類型（data-view）使用不同的主要視覺化：memory（變數與物件，SVG 箭頭表示參考）、
 * flow（MVC 元件之間的資料流向）、binding（請求資料 → Action 參數）、ef（Entity State 與資料庫）。
 */
(function () {
  "use strict";
  var root = document.getElementById("vd");
  var dataEl = document.getElementById("vd-data");
  if (!root || !dataEl) return;
  var data;
  try { data = JSON.parse(dataEl.textContent); } catch (e) { return; }

  var NS = "http://www.w3.org/2000/svg";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
  var PLAY_MS = 2400;
  var MAX_DIFF = 4;
  var STATES = ["Detached", "Added", "Unchanged", "Modified", "Deleted"];
  var SRC_LABEL = { form: "表單（Form）", route: "路由（Route）", query: "查詢字串（Query String）" };
  var state = { sc: 0, i: 0, timer: null };
  var $ = function (sel, el) { return (el || root).querySelector(sel); };
  var $$ = function (sel, el) { return Array.prototype.slice.call((el || root).querySelectorAll(sel)); };

  function h(tag, cls, text) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text !== undefined && text !== null) el.textContent = text;
    return el;
  }
  function svgEl(tag, attrs) {
    var el = document.createElementNS(NS, tag);
    for (var k in attrs) el.setAttribute(k, attrs[k]);
    return el;
  }
  function display(v) { return String(v).replace(/<DATE>/g, "yyyy-MM-dd"); }
  function steps() { return data.scenarios[state.sc].steps; }
  function step() { return steps()[state.i]; }
  function objLabel(objects, id) { var o = objects.filter(function (x) { return x.id === id; })[0]; return o ? o.label : id; }

  // ---------------------------------------------------------------- 程式碼：目前的行與上一步的行
  function selectCode(id, focus) {
    $$(".vd-tabs [role=tab]").forEach(function (t) {
      var on = t.getAttribute("data-code") === id;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      if (on && focus) t.focus();
    });
    if ($(".vd-tabs")) $$(".vd-code").forEach(function (f) { f.hidden = f.getAttribute("data-code") !== id; });
  }
  function markLine(s, prev) {
    $$(".vd-code .line.is-current").forEach(function (l) { l.classList.remove("is-current"); l.removeAttribute("aria-current"); });
    $$(".vd-code .line.is-prev").forEach(function (l) { l.classList.remove("is-prev"); });
    selectCode(s.code, false);
    var fig = $('.vd-code[data-code="' + s.code + '"]');
    if (!fig) return;
    if (prev && prev.code === s.code && prev.line !== s.line) {
      var pl = fig.querySelector('.line[data-line="' + prev.line + '"]');
      if (pl) pl.classList.add("is-prev");
    }
    var line = fig.querySelector('.line[data-line="' + s.line + '"]');
    if (!line) return;
    line.classList.add("is-current");
    line.setAttribute("aria-current", "step");
    var pre = fig.querySelector("pre");
    var top = line.offsetTop, bottom = top + line.offsetHeight;
    if (top < pre.scrollTop + 8 || bottom > pre.scrollTop + pre.clientHeight - 8) {
      pre.scrollTop = Math.max(0, top - pre.clientHeight / 3);   // 只捲動程式碼框，不捲動整頁
    }
  }

  // ---------------------------------------------------------------- 共用元件
  function empty(text) { return h("p", "vd-empty", text); }
  function refChip(id, objects) {
    var wrap = h("span", "vd-ref-wrap");
    var chip = h("span", "vd-ref", "→ " + objLabel(objects, id));
    chip.setAttribute("data-ref", id);
    chip.tabIndex = 0;
    wrap.appendChild(chip);
    var dot = h("span", "vd-ref-dot");
    dot.setAttribute("aria-hidden", "true");
    dot.setAttribute("data-arrow-from", id);
    wrap.appendChild(dot);
    return wrap;
  }
  function valueNode(v, objects) { return v.ref ? refChip(v.ref, objects) : h("span", "vd-val", display(v.value)); }
  function prevNote(prev) {   // 被改變的值：文字標示（不只靠顏色），並附原本的值
    var s = h("span", "vd-chg");
    s.appendChild(h("span", "vd-chg-mark", "✎"));
    s.appendChild(h("span", null, prev === null || prev === undefined ? "新" : "原本 " + display(prev)));
    return s;
  }
  function varRows(rows, objects, tbody) {
    rows.forEach(function (v) {
      var tr = h("tr", v.changed ? "is-changed" : "");
      var th = h("th", "vd-name"); th.scope = "row";
      th.appendChild(h("span", null, v.name));
      th.appendChild(h("span", "vd-type", v.type));
      tr.appendChild(th);
      var td = h("td");
      td.appendChild(valueNode(v, objects));
      if (v.changed) td.appendChild(prevNote(v.prev));
      tr.appendChild(td);
      tbody.appendChild(tr);
    });
  }
  function varTable(rows, objects, caption) {
    var t = h("table", "vd-table vd-vars");
    if (caption) t.appendChild(h("caption", null, caption));
    var head = h("tr");
    ["名稱與型別", "值"].forEach(function (x) { var th = h("th", null, x); th.scope = "col"; head.appendChild(th); });
    var thead = h("thead"); thead.appendChild(head); t.appendChild(thead);
    var tb = h("tbody"); varRows(rows, objects, tb); t.appendChild(tb);
    return t;
  }

  // ---------------------------------------------------------------- 面板
  var render = {
    locals: function (s, body) {
      if (data.view === "memory") {   // 每一層呼叫各自的變數（最上面是目前執行的方法）
        if (!s.frames.length) body.appendChild(empty("目前沒有執行中的方法。"));
        for (var k = s.frames.length - 1; k >= 0; k--) {
          var fr = s.frames[k], top = k === s.frames.length - 1;
          var box = h("div", "vd-frame" + (top ? " is-current" : " is-caller"));
          var head = h("p", "vd-frame-head");
          head.appendChild(h("span", "vd-frame-name", (top ? "" : "呼叫端：") + fr.name));
          if (top) head.appendChild(h("span", "vd-tag", "目前"));
          box.appendChild(head);
          if (fr.locals.length) box.appendChild(varTable(fr.locals, s.objects));
          else box.appendChild(empty("還沒有變數"));
          body.appendChild(box);
        }
        if (s.statics.length) {
          var st = h("div", "vd-frame vd-statics");
          st.appendChild(h("p", "vd-frame-head", "靜態欄位（屬於類別，所有物件共用）"));
          st.appendChild(varTable(s.statics, s.objects));
          body.appendChild(st);
        }
        return;
      }
      var cur = s.frames[s.frames.length - 1];
      if (cur && cur.locals.length) body.appendChild(varTable(cur.locals, s.objects, cur.name));
      else body.appendChild(empty(cur ? cur.name + " 還沒有區域變數。" : "目前沒有執行中的方法。"));
    },
    stack: function (s, body) {
      if (!s.frames.length) { body.appendChild(empty("呼叫堆疊是空的：目前沒有執行中的方法。")); return; }
      var ol = h("ol", "vd-stack");
      s.frames.forEach(function (f, k) {
        var li = h("li", k === s.frames.length - 1 ? "is-top" : "");
        li.appendChild(h("span", "vd-frame", f.name));
        if (k === s.frames.length - 1) li.appendChild(h("span", "vd-tag", "目前"));
        ol.appendChild(li);
      });
      body.appendChild(ol);
    },
    heap: function (s, body) {
      if (!s.objects.length) { body.appendChild(empty("還沒有建立任何物件。")); return; }
      var wrap = h("div", "vd-objects");
      s.objects.forEach(function (o) {
        var card = h("div", "vd-obj" + (o.changed.length ? " is-changed" : ""));
        card.setAttribute("data-obj", o.id);
        var head = h("p", "vd-obj-head");
        head.appendChild(h("span", "vd-obj-label", o.label));
        if (o.changed.indexOf("*new") >= 0) head.appendChild(h("span", "vd-tag", "新建立"));
        card.appendChild(head);
        if (o.fields.length) {
          var dl = h("dl", "vd-fields");
          o.fields.forEach(function (f) {
            var ch = o.changed.indexOf(f.name) >= 0;
            var row = h("div", ch ? "is-changed" : "");
            row.appendChild(h("dt", null, f.name));
            var dd = h("dd");
            dd.appendChild(valueNode(f, s.objects));
            if (ch) dd.appendChild(prevNote(o.prev ? o.prev[f.name] : null));
            row.appendChild(dd);
            dl.appendChild(row);
          });
          card.appendChild(dl);
        } else {
          card.appendChild(h("p", "vd-hint", "沒有欄位"));
        }
        card.appendChild(h("p", "vd-obj-refs", o.referrers.length ? "參考它的：" + o.referrers.join("、")
          : "沒有任何變數參考它（之後可被記憶體回收）"));
        wrap.appendChild(card);
      });
      body.appendChild(wrap);
    },
    console: function (s, body) {
      if (!s.console.length) { body.appendChild(empty("（尚無輸出）")); return; }
      var pre = h("pre", "vd-console");
      pre.textContent = s.console.map(display).join("\n");
      body.appendChild(pre);
    },
    http: function (s, body) {
      if (!s.http.length) { body.appendChild(empty("還沒有 HTTP 請求。")); return; }
      var ol = h("ol", "vd-http");
      s.http.forEach(function (m, k) {
        var latest = k === s.http.length - 1;
        var li = h("li", "vd-msg is-" + m.dir + (latest ? " is-latest" : ""));
        var head = h("p", "vd-msg-dir", m.dir === "request" ? "Request：瀏覽器 → 伺服器" : "Response：伺服器 → 瀏覽器");
        if (latest) head.appendChild(h("span", "vd-tag", "最新"));
        li.appendChild(head);
        li.appendChild(h("p", "vd-msg-line", m.line));
        if (latest && (m.headers.length || m.body.length)) {
          var pre = h("pre", "vd-msg-body");
          pre.textContent = m.headers.concat(m.body.length && m.headers.length ? [""] : [], m.body).join("\n");
          li.appendChild(pre);
        }
        ol.appendChild(li);
      });
      body.appendChild(ol);
    },
    modelstate: function (s, body) {
      var ms = s.modelstate;
      if (!ms) { body.appendChild(empty("Model Binding 尚未開始。")); return; }
      var p = h("p", "vd-ms-valid " + (ms.valid ? "is-ok" : "is-bad"));
      p.appendChild(h("span", null, "IsValid = "));
      p.appendChild(h("strong", null, ms.valid ? "true（沒有錯誤）" : "false（有錯誤）"));
      body.appendChild(p);
      if (!ms.entries.length) { body.appendChild(empty("還沒有繫結任何欄位。")); return; }
      var t = h("table", "vd-table");
      var tr = h("tr");
      ["鍵", "嘗試的值", "錯誤"].forEach(function (x) { var th = h("th", null, x); th.scope = "col"; tr.appendChild(th); });
      var thead = h("thead"); thead.appendChild(tr); t.appendChild(thead);
      var tb = h("tbody");
      ms.entries.forEach(function (e) {
        var r = h("tr", e.errors.length ? "is-bad" : "");
        var th = h("th", "vd-name", e.key); th.scope = "row"; r.appendChild(th);
        r.appendChild(h("td", "vd-val", e.value === "" ? "（空字串）" : e.value));
        r.appendChild(h("td", null, e.errors.length ? "✖ " + e.errors.join("；") : "—"));
        tb.appendChild(r);
      });
      t.appendChild(tb);
      body.appendChild(t);
    },
    db: function (s, body) {
      var grid = h("div", "vd-ef");
      var mem = h("div", "vd-ef-mem");
      mem.appendChild(h("h4", "vd-sub", "DbContext 追蹤的實體（記憶體）"));
      if (!s.entities.length) mem.appendChild(empty("沒有被追蹤的實體。"));
      s.entities.forEach(function (e) { mem.appendChild(entityCard(e)); });
      grid.appendChild(mem);
      var wall = h("div", "vd-ef-wall");
      wall.appendChild(h("span", null, "SaveChanges() 才會寫入"));
      grid.appendChild(wall);
      var dbs = h("div", "vd-ef-db");
      dbs.appendChild(h("h4", "vd-sub", "送到資料庫的 SQL"));
      if (!s.sql.length) dbs.appendChild(empty("還沒有送出任何 SQL。"));
      else {
        var ol = h("ol", "vd-sql");
        s.sql.forEach(function (q, k) {
          var li = h("li", k === s.sql.length - 1 ? "is-latest" : "");
          if (k === s.sql.length - 1) li.appendChild(h("span", "vd-tag", "最新"));
          var pre = h("pre"); pre.textContent = q; li.appendChild(pre);
          ol.appendChild(li);
        });
        dbs.appendChild(ol);
      }
      grid.appendChild(dbs);
      body.appendChild(grid);
    }
  };

  function entityCard(e) {
    var card = h("article", "vd-ent" + (e.changed_now ? " is-changed" : ""));
    var head = h("p", "vd-ent-head");
    head.appendChild(h("strong", null, e.key));
    if (e.type) head.appendChild(h("span", "vd-type", e.type));
    card.appendChild(head);
    var ol = h("ol", "vd-states");
    ol.setAttribute("aria-label", "Entity State");
    STATES.forEach(function (st) {
      var li = h("li", "is-" + st.toLowerCase() + (st === e.state ? " is-current" : "") + (st === e.prev_state ? " is-was" : ""), st);
      if (st === e.state) li.setAttribute("aria-current", "true");
      ol.appendChild(li);
    });
    card.appendChild(ol);
    var line = h("p", "vd-ent-state");
    line.appendChild(h("span", null, "目前："));
    line.appendChild(h("strong", "vd-state is-" + e.state.toLowerCase(), e.state));
    if (e.prev_state) line.appendChild(h("span", "vd-chg", "✎ 原本 " + e.prev_state));
    card.appendChild(line);
    var keys = Object.keys(e.values);
    e.modified.forEach(function (k) { if (keys.indexOf(k) < 0) keys.push(k); });
    var t = h("table", "vd-table vd-ent-values");
    var tr = h("tr");
    ["欄位", "記憶體中", "資料庫中"].forEach(function (x) { var th = h("th", null, x); th.scope = "col"; tr.appendChild(th); });
    var thead = h("thead"); thead.appendChild(tr); t.appendChild(thead);
    var tb = h("tbody");
    keys.forEach(function (k) {
      var memV = e.values[k], dbV = e.db ? e.db[k] : undefined;
      var differs = e.db && memV !== undefined && dbV !== memV;
      var r = h("tr", (differs ? "is-diff" : "") + (e.prev_values && k in e.prev_values ? " is-changed" : ""));
      var th = h("th", "vd-name", k); th.scope = "row"; r.appendChild(th);
      var td = h("td", "vd-val", memV === undefined ? "—" : display(memV));
      if (e.modified.indexOf(k) >= 0) td.appendChild(h("span", "vd-tag", "已修改"));
      r.appendChild(td);
      var tdb = h("td", "vd-val");
      if (!e.db) tdb.textContent = "（還沒有這一列）";
      else if (dbV === undefined) tdb.textContent = "（未列出）";
      else tdb.textContent = display(dbV);
      if (differs && dbV !== undefined) tdb.appendChild(h("span", "vd-neq", "≠ 尚未寫入"));
      r.appendChild(tdb);
      tb.appendChild(r);
    });
    t.appendChild(tb);
    card.appendChild(t);
    return card;
  }

  // ---------------------------------------------------------------- 主要視覺化：MVC 資料流
  function renderFlow(s, list) {
    var lanes = $$(".vd-lane");
    if (!lanes.length) return;
    var idx = function (st) { for (var k = 0; k < lanes.length; k++) if (lanes[k].getAttribute("data-stage") === st) return k; return 0; };
    // 這個請求（從最近一次 Request 開始）走過的元件
    var start = 0;
    for (var k = state.i; k >= 0; k--) {
      var hk = list[k].http, hp = k ? list[k - 1].http : [];
      if (hk.length > hp.length && hk[hk.length - 1].dir === "request") { start = k; break; }
    }
    var seen = {};
    for (k = start; k <= state.i; k++) { seen[list[k].stage] = 1; seen[list[k].from] = 1; }
    lanes.forEach(function (li) {
      var st = li.getAttribute("data-stage");
      li.classList.toggle("is-current", st === s.stage);
      li.classList.toggle("is-visited", !!seen[st] && st !== s.stage);
      if (st === s.stage) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
      li.querySelector("[data-lane-tag]").textContent = st === s.stage ? "目前" : "";
    });
    var a = idx(s.from), b = idx(s.stage);
    var packet = $("[data-packet]");
    packet.style.setProperty("--a", String(Math.min(a, b) + 1));
    packet.style.setProperty("--b", String(Math.max(a, b) + 2));
    packet.style.setProperty("--span", String(Math.abs(a - b) + 1));
    packet.className = "vd-packet " + (a === b ? "is-stay" : (b > a ? "is-right" : "is-left")) + " is-" + s.phase;
    var text = s.carry || "";
    $("[data-packet-text]").textContent = text;
    packet.hidden = !text && a === b;
    var phase = $("[data-phase]");
    phase.className = "vd-phase is-" + s.phase;
    phase.textContent = (s.phase === "request" ? "Request（往伺服器）" : "Response（回到瀏覽器）") + "：這一步在 " +
      (data.stages && data.stages[s.stage] ? data.stages[s.stage] : s.stage);
  }

  // ---------------------------------------------------------------- 主要視覺化：Model Binding 對應
  var STATUS_TEXT = {
    bound: function (x) { return "→ " + x.target; },
    pending: function (x) { return x.target ? "對應 " + x.target + "（尚未繫結）" : "等待繫結"; },
    ignored: function () { return "沒有同名的參數或屬性：忽略"; },
    shadowed: function (x) { return "同名，但較早查到的值優先：未採用"; },
    token: function () { return "防偽 token：由 [ValidateAntiForgeryToken] 檢查"; },
    select: function () { return "用來選擇 Controller 與 Action"; }
  };
  function renderBinding(s) {
    var src = $("[data-bind-sources]"), dst = $("[data-bind-params]");
    if (!src || !s.bind) return;
    src.textContent = ""; dst.textContent = "";
    ["form", "route", "query"].forEach(function (kind) {
      var items = s.bind.sources.filter(function (x) { return x.src === kind; });
      if (!items.length) return;
      var g = h("div", "vd-src-group");
      g.appendChild(h("p", "vd-src-title", (data.sources && data.sources[kind]) || SRC_LABEL[kind]));
      items.forEach(function (x) {
        var row = h("div", "vd-src is-" + x.status);
        if (x.target && (x.status === "bound" || x.status === "shadowed")) row.setAttribute("data-bind-from", x.target);
        var kv = h("p", "vd-src-kv");
        kv.appendChild(h("code", null, x.key));
        kv.appendChild(h("span", "vd-src-eq", " = "));
        kv.appendChild(h("span", "vd-val", x.value === "" ? "（空）" : x.value));
        row.appendChild(kv);
        var stt = h("p", "vd-src-status");
        stt.appendChild(h("span", "vd-src-mark", { bound: "✔", pending: "…", ignored: "✕", shadowed: "＝", token: "◇", select: "⇢" }[x.status] || ""));
        stt.appendChild(h("span", null, STATUS_TEXT[x.status](x)));
        row.appendChild(stt);
        g.appendChild(row);
      });
      src.appendChild(g);
    });
    s.bind.params.forEach(function (p) {
      var box = h("div", "vd-param" + (p.props ? " is-complex" : ""));
      var sig = h("p", "vd-param-sig");
      sig.appendChild(h("code", null, p.type + " " + p.name));
      if (!p.props) {
        box.setAttribute("data-bind-target", p.name);
        sig.appendChild(h("span", "vd-src-eq", " = "));
        sig.appendChild(h(p.bound ? "strong" : "span", p.bound ? "vd-val" : "vd-pending", p.bound ? p.value : "（尚未繫結）"));
        box.classList.toggle("is-bound", !!p.bound);
        box.appendChild(sig);
      } else {
        sig.appendChild(h("span", "vd-tag", p.created ? "物件已建立" : "尚未建立"));
        box.appendChild(sig);
        var dl = h("dl", "vd-props");
        p.props.forEach(function (q) {
          var row = h("div", "vd-prop" + (q.bound ? " is-bound" : "") + (q.errors.length ? " is-bad" : ""));
          row.setAttribute("data-bind-target", p.name + "." + q.name);
          row.appendChild(h("dt", null, q.name));
          var dd = h("dd");
          dd.appendChild(h(q.bound ? "span" : "span", q.bound ? "vd-val" : "vd-pending",
            q.bound ? (q.value === "" ? "（空字串）" : '"' + q.value + '"') : (p.created ? "null（尚未繫結）" : "—")));
          if (q.errors.length) dd.appendChild(h("span", "vd-err", "✖ " + q.errors.join("；")));
          row.appendChild(dd);
          dl.appendChild(row);
        });
        box.appendChild(dl);
      }
      dst.appendChild(box);
    });
  }

  // ---------------------------------------------------------------- SVG 箭頭（參考、繫結）
  function drawArrows() {
    $$("[data-arrows]").forEach(function (box) {
      var svg = box.querySelector(".vd-arrows");
      if (!svg) return;
      svg.textContent = "";
      if (!box.offsetParent) return;
      var br = box.getBoundingClientRect();
      svg.setAttribute("width", String(Math.ceil(box.scrollWidth)));
      svg.setAttribute("height", String(Math.ceil(box.scrollHeight)));
      var defs = svgEl("defs", {});
      ["ref", "bind", "shadow"].forEach(function (k) {
        var m = svgEl("marker", { id: "vd-mk-" + k, viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "7", markerHeight: "7", orient: "auto-start-reverse" });
        m.appendChild(svgEl("path", { d: "M0 0 10 5 0 10Z", "class": "vd-mk vd-mk-" + k }));
        defs.appendChild(m);
      });
      svg.appendChild(defs);
      var pairs = [];
      $$("[data-arrow-from]", box).forEach(function (dot) {
        var target = box.querySelector('.vd-obj[data-obj="' + dot.getAttribute("data-arrow-from") + '"]');
        if (target && dot.offsetParent) pairs.push({ a: dot, b: target, kind: "ref", id: dot.getAttribute("data-arrow-from") });
      });
      $$("[data-bind-from]", box).forEach(function (row) {
        var target = box.querySelector('[data-bind-target="' + row.getAttribute("data-bind-from") + '"]');
        if (target) pairs.push({ a: row, b: target, kind: row.classList.contains("is-shadowed") ? "shadow" : "bind" });
      });
      pairs.forEach(function (p) {
        var a = p.a.getBoundingClientRect(), b = p.b.getBoundingClientRect();
        var ax = a.left - br.left, ay = a.top - br.top, bx = b.left - br.left, by = b.top - br.top;
        var sx = ax + a.width, sy = ay + a.height / 2, ex, ey, d;
        if (bx >= sx - 4) {                        // 目標在右邊：水平曲線
          ex = bx; ey = Math.max(by + 10, Math.min(by + b.height - 10, sy));
          if (p.kind !== "ref") ey = by + b.height / 2;
          var dx = Math.max(24, (ex - sx) / 2);
          d = "M" + sx + " " + sy + " C" + (sx + dx) + " " + sy + " " + (ex - dx) + " " + ey + " " + ex + " " + ey;
        } else if (by > ay + a.height) {          // 目標在下方（窄畫面）
          ex = Math.min(bx + b.width - 16, Math.max(bx + 16, sx - 8)); ey = by;
          d = "M" + sx + " " + sy + " C" + (sx + 36) + " " + sy + " " + ex + " " + (ey - 40) + " " + ex + " " + ey;
        } else if (by + b.height < ay) {          // 目標在上方
          ex = Math.min(bx + b.width - 16, Math.max(bx + 16, sx - 8)); ey = by + b.height;
          d = "M" + sx + " " + sy + " C" + (sx + 36) + " " + sy + " " + ex + " " + (ey + 40) + " " + ex + " " + ey;
        } else {                                   // 同一欄：從右側繞過去
          ex = bx + b.width; ey = by + Math.min(b.height / 2, 22);
          var out = Math.max(sx, ex) + 34;
          d = "M" + sx + " " + sy + " C" + out + " " + sy + " " + out + " " + ey + " " + ex + " " + ey;
        }
        var path = svgEl("path", { d: d, "class": "vd-arrow vd-arrow-" + p.kind, "marker-end": "url(#vd-mk-" + p.kind + ")" });
        if (p.id) path.setAttribute("data-arrow", p.id);
        svg.appendChild(path);
      });
    });
  }
  var arrowQueued = false;
  function queueArrows() {
    if (arrowQueued) return;
    arrowQueued = true;
    requestAnimationFrame(function () { arrowQueued = false; drawArrows(); });
  }

  // ---------------------------------------------------------------- 這一步的變化（之前 → 之後）
  function beforeText(d) {
    if (d.before !== null && d.before !== undefined) return display(d.before);
    if (d.kind === "local" || d.kind === "static" || d.kind === "field" || d.kind === "value") return "（新）";
    return null;
  }
  function diffItem(d) {
    var li = h("li", "vd-diff-" + d.kind);
    li.appendChild(h("span", "vd-diff-what", d.what));
    var val = h("span", "vd-diff-val");
    var b = beforeText(d);
    if (b !== null) {
      val.appendChild(h("span", "vd-diff-before" + (d.before === null || d.before === undefined ? " is-none" : ""), b));
      var arrow = h("span", "vd-diff-arrow", "→");
      arrow.setAttribute("aria-label", "變成");
      val.appendChild(arrow);
    }
    val.appendChild(h("span", "vd-diff-after", display(d.after)));
    li.appendChild(val);
    return li;
  }
  function renderDiff(s) {
    var box = $("[data-diff]");
    box.textContent = "";
    if (!s.diff || !s.diff.length) {
      box.appendChild(h("p", "vd-diff-none", "這一步沒有改變任何狀態：只是判斷條件或往下一行走。"));
      return;
    }
    box.appendChild(h("p", "vd-diff-head", "這一步造成的變化（之前 → 之後）"));
    var ul = h("ul", "vd-diff-list");
    s.diff.slice(0, MAX_DIFF).forEach(function (d) { ul.appendChild(diffItem(d)); });
    box.appendChild(ul);
    if (s.diff.length > MAX_DIFF) {
      var more = h("details", "vd-diff-more");
      more.appendChild(h("summary", null, "其他 " + (s.diff.length - MAX_DIFF) + " 項變化"));
      var ul2 = h("ul", "vd-diff-list");
      s.diff.slice(MAX_DIFF).forEach(function (d) { ul2.appendChild(diffItem(d)); });
      more.appendChild(ul2);
      box.appendChild(more);
    }
  }

  // ---------------------------------------------------------------- 步驟清單
  function buildSteps() {
    var ol = $("[data-steps]");
    if (!ol) return;
    ol.textContent = "";
    steps().forEach(function (s, k) {
      var li = h("li");
      var b = h("button", "vd-stepbtn", String(k + 1));
      b.type = "button";
      b.setAttribute("data-act", "goto");
      b.setAttribute("data-i", String(k));
      b.setAttribute("aria-label", "第 " + (k + 1) + " 步：" + s.explain);
      b.title = (k + 1) + "．" + s.explain;
      li.appendChild(b);
      ol.appendChild(li);
    });
  }

  // ---------------------------------------------------------------- 顯示第 n 步
  function show(announce) {
    var list = steps(), s = step(), n = list.length, prev = state.i ? list[state.i - 1] : null;
    markLine(s, prev);
    $("#vd-step-label").textContent = "第 " + (state.i + 1) + " / " + n + " 步";
    $("[data-step-text]").textContent = s.explain;
    renderDiff(s);
    var note = $("[data-step-note]"), ev = $("[data-step-evidence]"), more = $("[data-more]");
    note.hidden = !s.note; note.textContent = s.note || "";
    ev.hidden = !s.evidence.length;
    ev.textContent = s.evidence.length ? "依據的實測：" + s.evidence.join("、") : "";
    more.hidden = !s.note && !s.evidence.length;
    root.classList.remove("vd-anim");
    $$(".vd-panel").forEach(function (p) {
      var body = p.querySelector("[data-panel-body]");
      body.textContent = "";
      render[p.getAttribute("data-panel")](s, body);
    });
    if (data.view === "flow") renderFlow(s, list);
    if (data.view === "binding") renderBinding(s);
    // 變化的短暫提示：重新觸發動畫（prefers-reduced-motion 時 CSS 不播放）
    void root.offsetWidth;
    root.classList.add("vd-anim");
    var range = $("[data-act=seek]");
    range.max = String(n); range.value = String(state.i + 1);
    range.setAttribute("aria-valuetext", "第 " + (state.i + 1) + " 步，共 " + n + " 步");
    $("[data-count]").textContent = (state.i + 1) + " / " + n;
    $$(".vd-stepbtn").forEach(function (b, k) {
      b.classList.toggle("is-done", k < state.i);
      if (k === state.i) {
        b.setAttribute("aria-current", "step");
        var ol = b.closest("ol"), r = b.getBoundingClientRect(), or = ol.getBoundingClientRect();
        if (r.left < or.left || r.right > or.right) ol.scrollLeft += (r.left - or.left) - or.width / 2 + r.width / 2;
      } else b.removeAttribute("aria-current");
    });
    $("[data-act=back]").disabled = state.i === 0;
    $("[data-act=reset]").disabled = state.i === 0;
    $("[data-act=next]").disabled = state.i === n - 1;
    root.setAttribute("data-step", String(state.i + 1));
    if (announce) $("[data-live]").textContent = "第 " + (state.i + 1) + " 步，共 " + n + " 步。" + s.explain;
    queueArrows();
  }
  function go(i, announce) {
    var n = steps().length;
    state.i = Math.max(0, Math.min(n - 1, i));
    show(announce !== false);
    if (state.i === n - 1) stop();
  }
  function stop() {
    if (state.timer) { clearInterval(state.timer); state.timer = null; }
    var b = $("[data-act=play]");
    b.setAttribute("aria-pressed", "false"); b.setAttribute("aria-label", "自動播放");
    root.classList.remove("is-playing");
  }
  function play() {
    if (state.i === steps().length - 1) go(0, false);
    var b = $("[data-act=play]");
    b.setAttribute("aria-pressed", "true"); b.setAttribute("aria-label", "暫停自動播放");
    root.classList.add("is-playing");
    state.timer = setInterval(function () { go(state.i + 1, true); }, PLAY_MS);
  }
  function scenario(k) {
    stop();
    state.sc = k; state.i = 0;
    $$(".vd-scenario").forEach(function (b, j) { b.setAttribute("aria-pressed", j === k ? "true" : "false"); });
    root.setAttribute("data-scenario", data.scenarios[k].id);
    var sum = $("[data-scenario-sum]");
    if (sum) sum.textContent = data.scenarios[k].summary || "";
    buildSteps();
    show(true);
  }

  // ---------------------------------------------------------------- 事件
  root.addEventListener("click", function (e) {
    var b = e.target.closest("button");
    if (!b || !root.contains(b)) return;
    var act = b.getAttribute("data-act");
    if (act === "next") { stop(); go(state.i + 1); }
    else if (act === "back") { stop(); go(state.i - 1); }
    else if (act === "reset") { stop(); go(0); }
    else if (act === "goto") { stop(); go(parseInt(b.getAttribute("data-i"), 10)); }
    else if (act === "play") { if (state.timer) stop(); else play(); }
    else if (b.classList.contains("vd-scenario")) {
      scenario($$(".vd-scenario").indexOf(b));
    } else if (b.getAttribute("role") === "tab") {
      selectCode(b.getAttribute("data-code"), false);
    }
  });
  $("[data-act=seek]").addEventListener("input", function (e) { stop(); go(parseInt(e.target.value, 10) - 1); });
  // 分頁：左右鍵切換（WAI-ARIA Tabs）
  var tablist = $(".vd-tabs");
  if (tablist) tablist.addEventListener("keydown", function (e) {
    var tabs = $$("[role=tab]", tablist), k = tabs.indexOf(document.activeElement);
    if (k < 0) return;
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      var t = tabs[(k + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
      selectCode(t.getAttribute("data-code"), true);
    }
  });
  // 快速鍵：焦點在實驗區內（程式碼框、範圍滑桿、分頁除外）時，← → 上一步／下一步，Home 重設
  root.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    var t = e.target;
    if (t.closest("pre, input, [role=tab], textarea, select")) return;
    if (e.key === "ArrowRight") { e.preventDefault(); stop(); go(state.i + 1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); stop(); go(state.i - 1); }
    else if (e.key === "Home") { e.preventDefault(); stop(); go(0); }
  });
  // 參考與物件互相標示：滑鼠移入或聚焦「→ 物件」時，標出對應的物件卡與箭頭
  function hl(e, on) {
    var r = e.target.closest && e.target.closest("[data-ref]");
    if (!r) return;
    var id = r.getAttribute("data-ref");
    $$('.vd-obj[data-obj="' + id + '"]').forEach(function (o) { o.classList.toggle("is-target", on); });
    $$('.vd-arrow[data-arrow="' + id + '"]').forEach(function (a) { a.classList.toggle("is-target", on); });
  }
  root.addEventListener("mouseover", function (e) { hl(e, true); });
  root.addEventListener("mouseout", function (e) { hl(e, false); });
  root.addEventListener("focusin", function (e) { hl(e, true); });
  root.addEventListener("focusout", function (e) { hl(e, false); });
  root.addEventListener("toggle", queueArrows, true);
  window.addEventListener("resize", queueArrows);
  if (window.ResizeObserver) new ResizeObserver(queueArrows).observe(root);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(queueArrows);
  document.addEventListener("visibilitychange", function () { if (document.hidden) stop(); });
  if (reduce && reduce.addEventListener) reduce.addEventListener("change", function () { show(false); });

  // 有 JavaScript 時，文字版步驟預設收合（內容仍在，可展開）
  var tr = document.getElementById("vd-transcript");
  if (tr) tr.open = false;
  root.classList.add("is-ready");
  scenario(0);
  $("[data-live]").textContent = "";
})();
