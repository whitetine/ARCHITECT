/* ARCHITECT Visual Debugger（Phase 5.5）
 * 只「顯示」建置時算好的第 n 步狀態（scripts/experiments.py）；不計算、不執行任何程式碼、不使用 eval、不連線。
 * 所有文字以 textContent 寫入，資料中的字元不會被當成 HTML。
 */
(function () {
  "use strict";
  var root = document.getElementById("vd");
  var dataEl = document.getElementById("vd-data");
  if (!root || !dataEl) return;
  var data;
  try { data = JSON.parse(dataEl.textContent); } catch (e) { return; }

  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
  var PLAY_MS = 2200;
  var state = { sc: 0, i: 0, timer: null };
  var $ = function (sel, el) { return (el || root).querySelector(sel); };
  var $$ = function (sel, el) { return Array.prototype.slice.call((el || root).querySelectorAll(sel)); };

  function h(tag, cls, text) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text !== undefined && text !== null) el.textContent = text;
    return el;
  }
  function display(v) { return String(v).replace(/<DATE>/g, "yyyy-MM-dd"); }
  function steps() { return data.scenarios[state.sc].steps; }
  function step() { return steps()[state.i]; }

  // ---------------------------------------------------------------- 程式碼
  function selectCode(id, focus) {
    $$(".vd-tabs [role=tab]").forEach(function (t) {
      var on = t.getAttribute("data-code") === id;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      if (on && focus) t.focus();
    });
    if ($(".vd-tabs")) $$(".vd-code").forEach(function (f) { f.hidden = f.getAttribute("data-code") !== id; });
  }
  function markLine(s) {
    $$(".vd-code .line.is-current").forEach(function (l) { l.classList.remove("is-current"); l.removeAttribute("aria-current"); });
    selectCode(s.code, false);
    var fig = $('.vd-code[data-code="' + s.code + '"]');
    if (!fig) return;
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

  // ---------------------------------------------------------------- 面板
  function valueNode(v, objects) {
    if (v.ref) {
      var o = objects.filter(function (x) { return x.id === v.ref; })[0];
      var chip = h("span", "vd-ref", "→ " + (o ? o.label : v.ref));
      chip.setAttribute("data-ref", v.ref);
      return chip;
    }
    return h("span", "vd-val", display(v.value));
  }
  function changed(cls) { var b = h("span", "vd-chg " + (cls || ""), "已變更"); return b; }

  function varTable(rows, objects, caption) {
    var t = h("table", "vd-table");
    if (caption) t.appendChild(h("caption", null, caption));
    var head = h("tr");
    ["名稱", "型別", "值"].forEach(function (x) { var th = h("th", null, x); th.scope = "col"; head.appendChild(th); });
    var thead = h("thead"); thead.appendChild(head); t.appendChild(thead);
    var tb = h("tbody");
    rows.forEach(function (v) {
      var tr = h("tr", v.changed ? "is-changed" : "");
      var th = h("th", "vd-name", v.name); th.scope = "row";
      tr.appendChild(th);
      tr.appendChild(h("td", "vd-type", v.type));
      var td = h("td");
      td.appendChild(valueNode(v, objects));
      if (v.changed) td.appendChild(changed());
      tr.appendChild(td);
      tb.appendChild(tr);
    });
    t.appendChild(tb);
    return t;
  }
  function empty(text) { return h("p", "vd-empty", text); }

  var render = {
    locals: function (s, body) {
      var top = s.frames[s.frames.length - 1];
      if (top && top.locals.length) body.appendChild(varTable(top.locals, s.objects, top.name + " 的區域變數與參數"));
      else body.appendChild(empty(top ? top.name + " 還沒有區域變數。" : "目前沒有執行中的方法。"));
      if (s.statics.length) body.appendChild(varTable(s.statics, s.objects, "靜態欄位（屬於類別，所有物件共用）"));
    },
    stack: function (s, body) {
      if (!s.frames.length) { body.appendChild(empty("呼叫堆疊是空的：目前沒有執行中的方法。")); return; }
      var ol = h("ol", "vd-stack");
      for (var k = s.frames.length - 1; k >= 0; k--) {
        var li = h("li", k === s.frames.length - 1 ? "is-top" : "");
        li.appendChild(h("span", "vd-frame", s.frames[k].name));
        if (k === s.frames.length - 1) li.appendChild(h("span", "vd-tag", "目前"));
        ol.appendChild(li);
      }
      body.appendChild(ol);
      body.appendChild(h("p", "vd-hint", "最上面是正在執行的方法；它返回後，回到下一層。"));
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
            var row = h("div", o.changed.indexOf(f.name) >= 0 ? "is-changed" : "");
            row.appendChild(h("dt", null, f.name));
            var dd = h("dd");
            dd.appendChild(valueNode(f, s.objects));
            if (o.changed.indexOf(f.name) >= 0) dd.appendChild(changed());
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
        var li = h("li", "vd-msg is-" + m.dir + (k === s.http.length - 1 ? " is-latest" : ""));
        var head = h("p", "vd-msg-dir", m.dir === "request" ? "瀏覽器 → 伺服器" : "伺服器 → 瀏覽器");
        if (k === s.http.length - 1) head.appendChild(h("span", "vd-tag", "最新"));
        li.appendChild(head);
        li.appendChild(h("p", "vd-msg-line", m.line));
        if (m.headers.length || m.body.length) {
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
      ["鍵（欄位）", "嘗試的值", "錯誤"].forEach(function (x) { var th = h("th", null, x); th.scope = "col"; tr.appendChild(th); });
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
      var sec = h("div", "vd-db");
      sec.appendChild(h("h3", "vd-sub", "DbContext 追蹤的實體"));
      if (!s.entities.length) sec.appendChild(empty("沒有被追蹤的實體。"));
      else {
        var t = h("table", "vd-table");
        var tr = h("tr");
        ["實體", "狀態", "值"].forEach(function (x) { var th = h("th", null, x); th.scope = "col"; tr.appendChild(th); });
        var thead = h("thead"); thead.appendChild(tr); t.appendChild(thead);
        var tb = h("tbody");
        s.entities.forEach(function (e) {
          var r = h("tr", e.changed_now ? "is-changed" : "");
          var th = h("th", "vd-name", e.key); th.scope = "row"; r.appendChild(th);
          var st = h("td"); st.appendChild(h("span", "vd-state is-" + e.state.toLowerCase(), e.state));
          if (e.changed_now) st.appendChild(changed());
          r.appendChild(st);
          var td = h("td");
          var keys = Object.keys(e.values);
          var dl = h("dl", "vd-fields vd-fields-inline");
          keys.forEach(function (k) {
            var mod = e.modified.indexOf(k) >= 0;
            var row = h("div", mod ? "is-modified" : "");
            row.appendChild(h("dt", null, k));
            var dd = h("dd", null, display(e.values[k]));
            if (mod) dd.appendChild(h("span", "vd-tag", "已修改"));
            row.appendChild(dd);
            dl.appendChild(row);
          });
          e.modified.filter(function (k) { return keys.indexOf(k) < 0; }).forEach(function (k) {
            var row = h("div", "is-modified"); row.appendChild(h("dt", null, k));
            var dd = h("dd"); dd.appendChild(h("span", "vd-tag", "已修改")); row.appendChild(dd); dl.appendChild(row);
          });
          td.appendChild(dl);
          r.appendChild(td);
          tb.appendChild(r);
        });
        t.appendChild(tb);
        sec.appendChild(t);
      }
      sec.appendChild(h("h3", "vd-sub", "送出的 SQL"));
      if (!s.sql.length) sec.appendChild(empty("還沒有送出任何 SQL。"));
      else {
        var ol = h("ol", "vd-sql");
        s.sql.forEach(function (q, k) {
          var li = h("li", k === s.sql.length - 1 ? "is-latest" : "");
          var pre = h("pre"); pre.textContent = q; li.appendChild(pre);
          ol.appendChild(li);
        });
        sec.appendChild(ol);
      }
      body.appendChild(sec);
    }
  };

  // ---------------------------------------------------------------- 顯示第 n 步
  function show(announce) {
    var list = steps(), s = step(), n = list.length;
    markLine(s);
    $("#vd-step-label").textContent = "第 " + (state.i + 1) + " / " + n + " 步";
    $("[data-step-text]").textContent = s.explain;
    var note = $("[data-step-note]");
    note.hidden = !s.note; note.textContent = s.note || "";
    $("[data-step-changes]").textContent = s.changes.length ? "這一步：" + s.changes.join("、") : "這一步：沒有狀態改變";
    var ev = $("[data-step-evidence]");
    ev.hidden = !s.evidence.length;
    ev.textContent = s.evidence.length ? "依據的實測：" + s.evidence.join("、") : "";
    $$(".vd-panel").forEach(function (p) {
      var body = p.querySelector("[data-panel-body]");
      body.textContent = "";
      render[p.getAttribute("data-panel")](s, body);
    });
    var range = $("[data-act=seek]");
    range.max = String(n); range.value = String(state.i + 1);
    range.setAttribute("aria-valuetext", "第 " + (state.i + 1) + " 步，共 " + n + " 步");
    $("[data-count]").textContent = (state.i + 1) + " / " + n;
    $("[data-act=back]").disabled = state.i === 0;
    $("[data-act=reset]").disabled = state.i === 0;
    $("[data-act=next]").disabled = state.i === n - 1;
    root.setAttribute("data-step", String(state.i + 1));
    if (announce) $("[data-live]").textContent = "第 " + (state.i + 1) + " 步，共 " + n + " 步。" + s.explain;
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
  // 參考與物件互相標示：滑鼠移入或聚焦「→ 物件」時，標出對應的物件卡
  function hl(e, on) {
    var r = e.target.closest && e.target.closest("[data-ref]");
    if (!r) return;
    $$('.vd-obj[data-obj="' + r.getAttribute("data-ref") + '"]').forEach(function (o) { o.classList.toggle("is-target", on); });
  }
  root.addEventListener("mouseover", function (e) { hl(e, true); });
  root.addEventListener("mouseout", function (e) { hl(e, false); });
  document.addEventListener("visibilitychange", function () { if (document.hidden) stop(); });
  if (reduce && reduce.addEventListener) reduce.addEventListener("change", function () { show(false); });

  // 有 JavaScript 時，文字版步驟預設收合（內容仍在，可展開）
  var tr = document.getElementById("vd-transcript");
  if (tr) tr.open = false;
  root.classList.add("is-ready");
  scenario(0);
  $("[data-live]").textContent = "";
})();
