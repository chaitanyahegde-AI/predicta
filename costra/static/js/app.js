/* Shared behaviour for every page. No framework; progressive enhancement only. */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ------------------------------------------------ Indian number formatting */
  function groupIndian(n) {
    var s = String(Math.round(Math.abs(n)));
    if (s.length <= 3) return s;
    var head = s.slice(0, -3), tail = s.slice(-3), parts = [];
    while (head.length > 2) { parts.unshift(head.slice(-2)); head = head.slice(0, -2); }
    if (head) parts.unshift(head);
    return parts.join(",") + "," + tail;
  }
  function inrCompact(n, digits) {
    digits = digits == null ? 2 : digits;
    var a = Math.abs(n), out;
    if (a >= 1e7) out = "₹" + (a / 1e7).toFixed(digits) + " Cr";
    else if (a >= 1e5) out = "₹" + (a / 1e5).toFixed(1) + " L";
    else out = "₹" + groupIndian(a);
    return (n < 0 ? "−" : "") + out;
  }
  function inrAxis(n) {
    var a = Math.abs(n);
    if (a >= 1e7) return "₹" + +(a / 1e7).toFixed(1) + " Cr";
    if (a >= 1e5) return "₹" + +(a / 1e5).toFixed(0) + " L";
    return "₹" + groupIndian(a);
  }
  function pctSigned(x, digits) {
    digits = digits == null ? 1 : digits;
    var s = Math.abs(x).toFixed(digits) + "%";
    return x < 0 ? "−" + s : x > 0 ? "+" + s : s;
  }

  window.Costra = { groupIndian: groupIndian, inrCompact: inrCompact, inrAxis: inrAxis, pctSigned: pctSigned, reduceMotion: reduceMotion };

  /* ------------------------------------------------ theme toggle */
  var toggle = document.querySelector("[data-theme-toggle]");
  function syncToggleLabel() {
    if (!toggle) return;
    var dark = document.documentElement.classList.contains("dark");
    toggle.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
  }
  syncToggleLabel();
  if (toggle) {
    toggle.addEventListener("click", function () {
      var dark = document.documentElement.classList.toggle("dark");
      localStorage.setItem("costra-theme", dark ? "dark" : "light");
      syncToggleLabel();
      document.dispatchEvent(new CustomEvent("costra:themechange"));
    });
  }

  /* ------------------------------------------------ KPI count-up (once, on load) */
  var formatters = {
    inr: function (v) { return inrCompact(v); },
    "pct-signed": function (v) { return pctSigned(v); },
    int: function (v) { return String(Math.round(v)); },
  };
  if (!reduceMotion) {
    document.querySelectorAll("[data-countup]").forEach(function (el) {
      var target = parseFloat(el.getAttribute("data-countup"));
      var fmt = formatters[el.getAttribute("data-format")] || formatters.int;
      var finalText = el.textContent;
      if (!isFinite(target)) return;
      var start = null, duration = 600;
      el.setAttribute("aria-label", finalText.trim());
      function step(ts) {
        if (start === null) start = ts;
        var t = Math.min(1, (ts - start) / duration);
        var eased = 1 - Math.pow(1 - t, 3);
        el.textContent = t < 1 ? fmt(target * eased) : finalText;
        if (t < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
  }

  /* ------------------------------------------------ chart / table view toggles */
  document.querySelectorAll("[data-view-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = btn.getAttribute("data-view-toggle");
      var view = btn.getAttribute("data-view");
      document.querySelectorAll('[data-view-toggle="' + target + '"]').forEach(function (b) {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      document.querySelectorAll('[data-view-panel="' + target + '"]').forEach(function (panel) {
        panel.classList.toggle("hidden", panel.getAttribute("data-panel") !== view);
      });
    });
  });

  /* ------------------------------------------------ whole-row links (the name link stays the keyboard target) */
  document.querySelectorAll("tr[data-href]").forEach(function (row) {
    row.addEventListener("click", function (e) {
      if (e.target.closest("a, button, input, select")) return;
      if (window.getSelection && String(window.getSelection())) return;
      window.location.href = row.getAttribute("data-href");
    });
  });

  /* ------------------------------------------------ filters submit on change */
  document.querySelectorAll("form[data-autosubmit]").forEach(function (form) {
    form.addEventListener("change", function () {
      // Drop empty params so URLs stay clean and shareable.
      Array.prototype.forEach.call(form.elements, function (el) {
        if (el.name && !el.value) el.disabled = true;
      });
      document.querySelector("main") && document.querySelector("main").setAttribute("aria-busy", "true");
      form.submit();
    });
  });
})();
