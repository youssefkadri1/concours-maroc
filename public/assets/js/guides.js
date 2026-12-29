"use strict";
/* Concours Maroc — calendar / guides / archive interactions.
   - Theme toggle shared with the home page (cm_theme).
   - Calendar: filter month cards + table rows by sector.
   - Archive: render public/data-archive.json with search/sector/year filters.
   All data rendered with textContent (no innerHTML with untrusted data). */

(function () {
  /* ---------- theme ---------- */
  var btn = document.getElementById("themeBtn");
  function currentTheme() {
    return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
  }
  if (btn) {
    btn.setAttribute("aria-pressed", currentTheme() === "dark" ? "true" : "false");
    btn.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      btn.setAttribute("aria-pressed", next === "dark" ? "true" : "false");
      try { localStorage.setItem("cm_theme", next); } catch (e) {}
    });
  }

  /* ---------- calendar sector filter ---------- */
  var sectorSel = document.getElementById("calSector");
  if (sectorSel) {
    var applyCal = function () {
      var v = sectorSel.value;
      document.querySelectorAll("[data-sectors]").forEach(function (el) {
        var list = (el.getAttribute("data-sectors") || "").split(/\s+/);
        el.hidden = !!v && list.indexOf(v) === -1;
      });
      var visible = 0;
      document.querySelectorAll(".month-card").forEach(function (el) {
        if (!el.hidden) visible++;
      });
      var note = document.getElementById("calCount");
      if (note) note.textContent = visible + " شهراً يعرض نمطاً معتاداً لهذا الاختيار.";
    };
    sectorSel.addEventListener("change", applyCal);
    applyCal();
  }

  /* ---------- archive ---------- */
  var archBody = document.getElementById("archBody");
  if (!archBody) return;
  var searchEl = document.getElementById("archSearch");
  var sectorEl = document.getElementById("archSector");
  var yearEl = document.getElementById("archYear");
  var countEl = document.getElementById("archCount");
  var entries = [];

  function norm(s) {
    return String(s || "")
      .toLowerCase()
      .replace(/[\u064B-\u0652]/g, "")
      .replace(/[إأآ]/g, "ا")
      .replace(/ة/g, "ه")
      .replace(/ى/g, "ي")
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }

  function cell(text) {
    var td = document.createElement("td");
    td.textContent = text == null || text === "" ? "—" : String(text);
    return td;
  }

  function render() {
    var q = norm(searchEl ? searchEl.value : "");
    var sector = sectorEl ? sectorEl.value : "";
    var year = yearEl ? yearEl.value : "";
    archBody.replaceChildren();
    var shown = 0;
    entries.forEach(function (e) {
      if (sector && e.sector !== sector) return;
      if (year && String(e.year) !== year) return;
      if (q && norm([e.title, e.org, e.sector, e.year].join(" ")).indexOf(q) === -1) return;
      shown++;
      var tr = document.createElement("tr");
      tr.appendChild(cell(e.year));
      tr.appendChild(cell(e.sector_label || e.sector));
      tr.appendChild(cell(e.org));
      tr.appendChild(cell(e.title));
      tr.appendChild(cell(e.positions));
      var td = document.createElement("td");
      if (e.source_url) {
        var a = document.createElement("a");
        try {
          var u = new URL(e.source_url);
          if (u.protocol === "https:" || u.protocol === "http:") {
            a.href = u.href;
            a.target = "_blank";
            a.rel = "noopener noreferrer";
            a.textContent = e.source_label || "المصدر";
            td.appendChild(a);
          }
        } catch (err) { td.textContent = "—"; }
      } else {
        td.textContent = "—";
      }
      tr.appendChild(td);
      archBody.appendChild(tr);
    });
    if (countEl) {
      countEl.textContent = shown
        ? "يُعرض " + shown + " من " + entries.length + " مباراة سابقة موثقة."
        : "لا نتائج مطابقة في الأرشيف الموثق الحالي.";
    }
  }

  fetch("/data-archive.json")
    .then(function (r) { if (!r.ok) throw new Error("http " + r.status); return r.json(); })
    .then(function (data) {
      entries = Array.isArray(data.entries) ? data.entries : [];
      var sectors = {}, years = {};
      entries.forEach(function (e) {
        if (e.sector) sectors[e.sector] = e.sector_label || e.sector;
        if (e.year) years[e.year] = true;
      });
      if (sectorEl) {
        Object.keys(sectors).sort().forEach(function (k) {
          var o = document.createElement("option");
          o.value = k; o.textContent = sectors[k];
          sectorEl.appendChild(o);
        });
      }
      if (yearEl) {
        Object.keys(years).sort().reverse().forEach(function (y) {
          var o = document.createElement("option");
          o.value = y; o.textContent = y;
          yearEl.appendChild(o);
        });
      }
      render();
    })
    .catch(function () {
      if (countEl) countEl.textContent = "تعذر تحميل بيانات الأرشيف حالياً. أعد المحاولة لاحقاً.";
    });

  [searchEl, sectorEl, yearEl].forEach(function (el) {
    if (el) el.addEventListener("input", render);
    if (el) el.addEventListener("change", render);
  });
})();
