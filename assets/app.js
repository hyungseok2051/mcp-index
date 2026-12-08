/* MCP Index — client-side search, filters, theme, tabs, copy. No dependencies. */
(function () {
  "use strict";

  /* ---------- theme ---------- */
  var root = document.documentElement;
  var saved = null;
  try { saved = localStorage.getItem("theme"); } catch (e) { saved = null; }
  if (saved === "light" || saved === "dark") root.setAttribute("data-theme", saved);

  function currentTheme() {
    var attr = root.getAttribute("data-theme");
    if (attr) return attr;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function paintToggle() {
    var btn = document.getElementById("theme-toggle");
    if (btn) {
      var t = currentTheme();
      btn.textContent = t === "dark" ? "☀" : "☾";
      btn.setAttribute("aria-label", t === "dark" ? "Switch to light theme" : "Switch to dark theme");
      btn.setAttribute("title", btn.getAttribute("aria-label"));
    }
  }
  document.addEventListener("click", function (e) {
    var btn = e.target.closest && e.target.closest("#theme-toggle");
    if (!btn) return;
    var next = currentTheme() === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("theme", next); } catch (err) {}
    paintToggle();
  });
  paintToggle();

  /* ---------- copy buttons ---------- */
  document.addEventListener("click", function (e) {
    var btn = e.target.closest && e.target.closest(".copy");
    if (!btn) return;
    var pre = btn.parentElement.querySelector("pre");
    if (!pre) return;
    var text = pre.innerText;
    var done = function () { btn.textContent = "copied"; setTimeout(function () { btn.textContent = "copy"; }, 1400); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () { fallback(); });
    } else { fallback(); }
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); done(); } catch (err) {}
      document.body.removeChild(ta);
    }
  });

  /* ---------- tabs ---------- */
  document.querySelectorAll(".tabs").forEach(function (group) {
    group.addEventListener("click", function (e) {
      var b = e.target.closest("button[role=tab]");
      if (!b) return;
      var name = group.getAttribute("data-group");
      group.querySelectorAll("button[role=tab]").forEach(function (x) { x.setAttribute("aria-selected", String(x === b)); });
      document.querySelectorAll('[data-tabgroup="' + name + '"]').forEach(function (p) {
        p.hidden = p.getAttribute("data-tab") !== b.getAttribute("data-tab");
      });
    });
  });

  /* ---------- directory search ---------- */
  var box = document.getElementById("search-input");
  if (!box) return;

  var list = document.getElementById("results");
  var countEl = document.getElementById("result-count");
  var emptyEl = document.getElementById("no-results");
  var moreBtn = document.getElementById("load-more");
  var base = window.SITE_BASE || "";
  var PAGE = 30;
  var data = null;
  var shown = PAGE;

  var params = new URLSearchParams(location.search);
  var state = {
    q: params.get("q") || "",
    status: params.get("status") || "all",
    cat: params.get("category") || "all",
    sort: params.get("sort") || "relevance"
  };
  box.value = state.q;

  function fmtMs(ms) { return ms == null ? "—" : ms + " ms"; }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function badge(status) {
    var map = { UP: ["b-up", "Live"], AUTH_REQUIRED: ["b-auth", "Key required"], DOWN: ["b-down", "No response"] };
    var v = map[status] || ["b-plain", "Unchecked"];
    return '<span class="badge ' + v[0] + '"><span class="dot"></span>' + v[1] + "</span>";
  }

  function apply() {
    if (!data) return;
    var q = state.q.trim().toLowerCase();
    var terms = q ? q.split(/\s+/) : [];
    var rows = data.filter(function (r) {
      if (state.status !== "all") {
        if (state.status === "live" && r[5] !== "UP") return false;
        if (state.status === "auth" && r[5] !== "AUTH_REQUIRED") return false;
        if (state.status === "down" && r[5] !== "DOWN") return false;
      }
      if (state.cat !== "all" && r[4] !== state.cat) return false;
      if (!terms.length) return true;
      var hay = r[7];
      return terms.every(function (t) { return hay.indexOf(t) !== -1; });
    });

    if (state.sort === "latency") {
      rows.sort(function (a, b) { return (a[6] == null ? 1e9 : a[6]) - (b[6] == null ? 1e9 : b[6]); });
    } else if (state.sort === "stars") {
      rows.sort(function (a, b) { return (b[8] || 0) - (a[8] || 0); });
    } else if (state.sort === "name") {
      rows.sort(function (a, b) { return a[1].localeCompare(b[1]); });
    } else if (state.sort === "updated") {
      rows.sort(function (a, b) { return (b[9] || "").localeCompare(a[9] || ""); });
    } else if (q) {
      rows.sort(function (a, b) {
        var at = a[1].toLowerCase().indexOf(q) === 0 ? 0 : 1;
        var bt = b[1].toLowerCase().indexOf(q) === 0 ? 0 : 1;
        if (at !== bt) return at - bt;
        return (a[6] == null ? 1e9 : a[6]) - (b[6] == null ? 1e9 : b[6]);
      });
    }

    if (countEl) countEl.textContent = rows.length.toLocaleString();
    if (list) {
      var slice = rows.slice(0, shown);
      list.innerHTML = slice.map(function (r) {
        var stars = r[8] ? ' · ★ ' + r[8].toLocaleString() : "";
        return '<a class="card" href="' + base + r[0] + '">' +
          '<h3>' + esc(r[1]) + "</h3>" +
          "<p>" + esc(r[3]) + "</p>" +
          '<div class="meta">' + badge(r[5]) +
          '<span class="badge b-plain">' + fmtMs(r[6]) + "</span>" +
          '<span class="badge b-plain">' + esc(r[4]) + stars + "</span></div></a>";
      }).join("");
    }
    if (emptyEl) emptyEl.hidden = rows.length !== 0;
    if (moreBtn) {
      moreBtn.hidden = rows.length <= shown;
      moreBtn.textContent = "Show more (" + (rows.length - shown) + " left)";
    }
    var url = new URL(location.href);
    ["q", "status", "category", "sort"].forEach(function (k) { url.searchParams.delete(k); });
    if (state.q) url.searchParams.set("q", state.q);
    if (state.status !== "all") url.searchParams.set("status", state.status);
    if (state.cat !== "all") url.searchParams.set("category", state.cat);
    if (state.sort !== "relevance") url.searchParams.set("sort", state.sort);
    history.replaceState(null, "", url);
  }

  box.addEventListener("input", function () { state.q = box.value; shown = PAGE; apply(); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement !== box) { e.preventDefault(); box.focus(); }
  });
  document.querySelectorAll("[data-status]").forEach(function (c) {
    c.setAttribute("aria-pressed", String(c.getAttribute("data-status") === state.status));
    c.addEventListener("click", function () {
      state.status = c.getAttribute("data-status"); shown = PAGE;
      document.querySelectorAll("[data-status]").forEach(function (x) {
        x.setAttribute("aria-pressed", String(x === c));
      });
      apply();
    });
  });
  var catSel = document.getElementById("category-select");
  if (catSel) {
    catSel.value = state.cat;
    catSel.addEventListener("change", function () { state.cat = catSel.value; shown = PAGE; apply(); });
  }
  var sortSel = document.getElementById("sort-select");
  if (sortSel) {
    sortSel.value = state.sort;
    sortSel.addEventListener("change", function () { state.sort = sortSel.value; shown = PAGE; apply(); });
  }
  if (moreBtn) moreBtn.addEventListener("click", function () { shown += PAGE; apply(); });

  fetch(base + "/assets/servers-index.json")
    .then(function (r) { return r.json(); })
    .then(function (json) {
      data = json.map(function (s) {
        return [s.u, s.t, s.n, s.d, s.c, s.s, s.ms, (s.t + " " + s.n + " " + s.d + " " + s.c + " " + (s.tags || "")).toLowerCase(), s.stars || 0, s.up || ""];
      });
      apply();
    })
    .catch(function () {
      if (countEl) countEl.textContent = "?";
    });
})();
