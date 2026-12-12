/* Optimizer / what-if: sliders call the scenario API and update everything live. */
(function () {
  "use strict";

  var root = document.querySelector("[data-optimizer]");
  if (!root || !window.Chart) return;
  var C = window.CostraCharts, fmt = window.Costra;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  var payload = JSON.parse(document.getElementById("optimizer-data").textContent);
  var base = payload.base;
  var api = root.getAttribute("data-api");
  var subjectId = root.getAttribute("data-id");
  var results = $("[data-results]");

  var state = { team_size: base.team_size, duration_months: base.duration_months, scope_pct: 100, extra: {} };
  var extraLabels = {
    volatility: function (v) { return "Requirement churn " + Math.round(v * 100) + "%"; },
    dev_experience: function (v) { return "Avg experience " + v + " yrs"; },
    blended_rate: function (v) { return "Rate ₹" + fmt.groupIndian(v) + "/month"; },
    integrations: function (v) { return v + " integrations"; },
    ai_speedup: function (v) { return "AI-assisted coding " + v + "×"; },
    ai_tool_cost: function (v) { return "AI tools ₹" + fmt.groupIndian(v) + "/person/month"; },
    delivery: function (v) { return { prototype: "Working prototype", mvp: "MVP first", production: "Production", critical: "High-scale" }[v] || v; },
  };

  /* ------------------------------------------------ helpers */
  function signedInr(v) { return (v > 0 ? "+" : v < 0 ? "−" : "") + fmt.inrCompact(Math.abs(v)); }
  function deltaNode(el, diff, pct, goodWhenDown, suffix) {
    el.textContent = "";
    if (Math.abs(diff) < 1) { el.textContent = "Same as baseline"; return; }
    var span = document.createElement("span");
    var good = goodWhenDown ? diff < 0 : diff > 0;
    span.className = "num font-medium " + (good ? "text-under" : "text-over");
    span.textContent = suffix(diff, pct);
    el.appendChild(span);
    el.appendChild(document.createTextNode(" vs baseline"));
  }

  /* ------------------------------------------------ render */
  function render(p) {
    var s = p.scenario, b = p.base;
    $('[data-k="p50"]').textContent = fmt.inrCompact(s.p50);
    deltaNode($('[data-k="p50-delta"]'), s.p50 - b.p50, (s.p50 / b.p50 - 1) * 100, true,
      function (d, pct) { return signedInr(d) + " (" + fmt.pctSigned(pct) + ")"; });

    var probEl = $('[data-k="prob"]');
    if (s.overrun_prob != null) {
      var pr = Math.round(s.overrun_prob * 100);
      probEl.textContent = pr + "%";
      probEl.className = "mt-2 text-[28px] leading-9 font-semibold tracking-tight " + (pr >= 60 ? "text-over" : pr >= 30 ? "text-on" : "text-under");
      deltaNode($('[data-k="prob-delta"]'), pr - Math.round(b.overrun_prob * 100), 0, true,
        function (d) { return (d > 0 ? "+" : "−") + Math.abs(d) + " pts"; });
    }

    $('[data-k="months"]').textContent = s.duration_months + " mo";
    var note = $('[data-k="months-note"]');
    note.textContent = "";
    var tight = s.needed_months > s.duration_months * 1.02;
    var span = document.createElement("span");
    span.className = tight ? "font-medium text-over" : "text-ink-2";
    span.textContent = tight ? "Work needs " + s.needed_months + " months" : "Work fits (" + s.needed_months + " months needed)";
    note.appendChild(span);

    $('[data-k="burn"]').textContent = fmt.inrCompact(s.monthly_burn);
    var burnEl = $('[data-k="burn-delta"]');
    burnEl.textContent = "";
    var bd = s.monthly_burn - b.monthly_burn;
    if (Math.abs(bd) < 1) burnEl.textContent = "Same as baseline";
    else {
      var bs = document.createElement("span");
      bs.className = "num font-medium text-ink";
      bs.textContent = signedInr(bd);
      burnEl.appendChild(bs);
      burnEl.appendChild(document.createTextNode(" per month vs baseline"));
    }

    renderCurve(p);
    renderResources(p);
    renderSuggestions(p);
    renderExtras(p);

    var changed = s.team_size !== b.team_size || s.duration_months !== b.duration_months ||
      state.scope_pct !== 100 || Object.keys(state.extra).length > 0;
    $("[data-reset]").disabled = !changed;
  }

  /* ------------------------------------------------ cost curve */
  var curveCanvas = document.getElementById("curve-chart");
  function curveData(p) {
    return {
      line: p.curve.months.map(function (m, i) { return { x: m, y: p.curve.p50[i] }; }),
      scen: [{ x: p.scenario.duration_months, y: p.scenario.p50 }],
      base: [{ x: p.base.duration_months, y: p.base.p50 }],
    };
  }
  C.register(function () {
    var t = C.theme(), d = curveData(payload);
    var budgetLine = {
      id: "budgetLine",
      beforeDatasetsDraw: function (chart) {
        if (!payload.budget) return;
        var ys = chart.scales.y, area = chart.chartArea, ctx = chart.ctx;
        if (payload.budget < ys.min || payload.budget > ys.max) return;
        var y = ys.getPixelForValue(payload.budget);
        ctx.save();
        ctx.strokeStyle = t.ink2; ctx.lineWidth = 1.5; ctx.setLineDash([6, 4]);
        ctx.beginPath(); ctx.moveTo(area.left, y); ctx.lineTo(area.right, y); ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = t.ink2; ctx.font = '500 11px "Fira Sans", sans-serif'; ctx.textAlign = "right";
        ctx.fillText("Budget " + fmt.inrCompact(payload.budget), area.right, y - 5);
        ctx.restore();
      },
    };
    return new Chart(curveCanvas, {
      type: "line",
      data: {
        datasets: [
          { key: "line", label: "Predicted cost", data: d.line, borderColor: t.accent, borderWidth: 2, pointRadius: 0, tension: 0.25, order: 3 },
          { key: "scen", label: "This scenario", data: d.scen, showLine: false, pointRadius: 6, pointHoverRadius: 7,
            pointBackgroundColor: t.accent, pointBorderColor: t.surface, pointBorderWidth: 2, order: 1 },
          { key: "base", label: "Baseline", data: d.base, showLine: false, pointRadius: 5, pointHoverRadius: 6,
            pointBackgroundColor: t.ink2, pointBorderColor: t.surface, pointBorderWidth: 2, order: 2 },
        ],
      },
      options: {
        parsing: { xAxisKey: "x", yAxisKey: "y" },
        interaction: { mode: "nearest", intersect: false },
        layout: { padding: { top: 8, right: 8 } },
        scales: {
          x: { type: "linear", grid: { display: false }, border: { color: t.lineStrong },
               ticks: { maxRotation: 0, autoSkipPadding: 10, maxTicksLimit: 8, precision: 0, callback: function (v) { return v + " mo"; } } },
          y: { grid: { color: t.line }, border: { display: false }, grace: "8%",
               ticks: { maxTicksLimit: 6, callback: function (v) { return fmt.inrAxis(v); } } },
        },
        plugins: {
          tooltip: {
            displayColors: false,
            callbacks: {
              title: function (items) { return items[0].parsed.x + " months"; },
              label: function (ctx) { return ctx.dataset.label + "  " + fmt.inrCompact(ctx.parsed.y); },
            },
          },
        },
      },
      plugins: [budgetLine],
    });
  });
  function renderCurve(p) {
    var chart = Chart.getChart(curveCanvas), d = curveData(p);
    chart.data.datasets[0].data = d.line;
    chart.data.datasets[1].data = d.scen;
    chart.data.datasets[2].data = d.base;
    chart.update();
    var tb = $("[data-curve-table]");
    tb.textContent = "";
    p.curve.months.forEach(function (m, i) {
      var tr = document.createElement("tr");
      var th = document.createElement("th");
      th.scope = "row"; th.className = "h-10 border-b border-line px-3 text-left font-normal";
      th.textContent = m + " months" + (m === p.scenario.duration_months ? " (scenario)" : "");
      var td = document.createElement("td");
      td.className = "num h-10 text-right"; td.textContent = fmt.inrCompact(p.curve.p50[i]);
      tr.appendChild(th); tr.appendChild(td); tb.appendChild(tr);
    });
  }

  /* ------------------------------------------------ resources */
  var resCanvas = document.getElementById("res-chart");
  C.register(function () {
    var t = C.theme();
    return new Chart(resCanvas, {
      type: "bar",
      data: {
        labels: payload.base.resources.map(function (r) { return r.name; }),
        datasets: [
          { label: "Baseline", data: [], backgroundColor: t.lineStrong, borderRadius: 4, borderSkipped: "start", barThickness: 8 },
          { label: "Scenario", data: [], backgroundColor: t.accent, borderRadius: 4, borderSkipped: "start", barThickness: 8 },
        ],
      },
      options: {
        indexAxis: "y",
        scales: {
          x: { beginAtZero: true, grid: { color: t.line }, border: { display: false },
               ticks: { maxTicksLimit: 5, callback: function (v) { return fmt.inrAxis(v); } } },
          y: { grid: { display: false }, border: { color: t.lineStrong } },
        },
        plugins: {
          tooltip: {
            callbacks: { label: function (ctx) { return " " + ctx.dataset.label + "  " + fmt.inrCompact(ctx.parsed.x); } },
          },
        },
      },
    });
  });
  function renderResources(p) {
    var chart = Chart.getChart(resCanvas);
    var names = p.base.resources.map(function (r) { return r.name; });
    var scenBy = {};
    p.scenario.resources.forEach(function (r) { scenBy[r.name] = r.cost; });
    chart.data.labels = names;
    chart.data.datasets[0].data = p.base.resources.map(function (r) { return r.cost; });
    chart.data.datasets[1].data = names.map(function (n) { return scenBy[n] || 0; });
    chart.update();
    var tb = $("[data-res-table]");
    tb.textContent = "";
    p.base.resources.forEach(function (r) {
      var s = scenBy[r.name] || 0, diff = s - r.cost;
      var tr = document.createElement("tr");
      [[r.name, "th"], [fmt.inrCompact(r.cost)], [fmt.inrCompact(s)], [Math.abs(diff) < 1 ? "—" : signedInr(diff)]].forEach(function (c, i) {
        var cell = document.createElement(c[1] || "td");
        if (i === 0) { cell.scope = "row"; cell.className = "h-10 border-b border-line px-3 text-left font-normal"; }
        else cell.className = "num h-10 text-right" + (i === 3 && Math.abs(diff) >= 1 ? (diff < 0 ? " text-under" : " text-over") : "");
        cell.textContent = c[0];
        tr.appendChild(cell);
      });
      tb.appendChild(tr);
    });
  }

  /* ------------------------------------------------ suggestions */
  function renderSuggestions(p) {
    var list = $("[data-suggestions]");
    list.textContent = "";
    var items = p.suggestions;
    $("[data-sugg-empty]").classList.toggle("hidden", items.length > 0);
    $("[data-sugg-total]").textContent = items.length ? items.length + " idea" + (items.length > 1 ? "s" : "") : "";
    var maxSaving = Math.max.apply(null, items.map(function (s) { return s.saving; }).concat([1]));
    items.forEach(function (sg) {
      var li = document.createElement("li");
      li.className = "grid grid-cols-1 gap-3 px-4 py-3.5 sm:grid-cols-[minmax(0,1fr)_160px_auto] sm:items-center sm:gap-6";
      var text = document.createElement("div");
      var title = document.createElement("p"); title.className = "font-medium"; title.textContent = sg.title;
      var trade = document.createElement("p"); trade.className = "mt-0.5 text-sm text-ink-2"; trade.textContent = sg.tradeoff;
      text.appendChild(title); text.appendChild(trade);

      var fig = document.createElement("div");
      var amt = document.createElement("p"); amt.className = "num font-semibold text-under";
      amt.textContent = "−" + fmt.inrCompact(sg.saving) + " ";
      var pct = document.createElement("span"); pct.className = "text-xs font-normal text-ink-2"; pct.textContent = sg.saving_pct + "%";
      amt.appendChild(pct);
      var bar = document.createElement("div"); bar.className = "mt-1.5 h-1.5 rounded-full bg-surface-2"; bar.setAttribute("aria-hidden", "true");
      var fill = document.createElement("span"); fill.className = "block h-full rounded-full bg-under";
      fill.style.width = Math.max(4, sg.saving / maxSaving * 100).toFixed(1) + "%";
      bar.appendChild(fill);
      fig.appendChild(amt); fig.appendChild(bar);
      if (sg.new_overrun_prob != null) {
        var risk = document.createElement("p"); risk.className = "mt-1 text-xs text-ink-2";
        risk.textContent = Math.round(sg.new_overrun_prob * 100) + "% overrun risk after";
        fig.appendChild(risk);
      }

      var btn = document.createElement("button");
      btn.type = "button"; btn.className = "btn btn-secondary justify-self-start sm:justify-self-end";
      btn.textContent = "Apply";
      btn.setAttribute("aria-label", "Apply: " + sg.title);
      btn.addEventListener("click", function () { applyChanges(sg.changes); });

      li.appendChild(text); li.appendChild(fig); li.appendChild(btn);
      list.appendChild(li);
    });
  }

  /* ------------------------------------------------ extra (non-slider) changes */
  function renderExtras() {
    var keys = Object.keys(state.extra);
    $("[data-extra-wrap]").classList.toggle("hidden", keys.length === 0);
    var ul = $("[data-extra]");
    ul.textContent = "";
    keys.forEach(function (k) {
      var li = document.createElement("li");
      var b = document.createElement("button");
      b.type = "button";
      b.className = "inline-flex h-7 items-center gap-1 rounded-full border border-line-strong bg-surface-2 pr-1.5 pl-2.5 text-xs font-medium text-ink hover:border-ink-3";
      b.textContent = extraLabels[k] ? extraLabels[k](state.extra[k]) : k;
      b.setAttribute("aria-label", "Remove change: " + b.textContent);
      b.insertAdjacentHTML("beforeend", ' <svg class="icon-sm text-ink-2" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="' + spriteUrl() + '#x"/></svg>');
      b.addEventListener("click", function () { delete state.extra[k]; refresh(); });
      li.appendChild(b); ul.appendChild(li);
    });
  }
  function spriteUrl() { var u = $("use"); return u ? u.getAttribute("href").split("#")[0] : ""; }

  /* ------------------------------------------------ levers */
  var sliders = {};
  $$("[data-lever]").forEach(function (el) { sliders[el.getAttribute("data-lever")] = el; });
  // Scope moves in whole percent so applied suggestions (e.g. 85%) land exactly.
  sliders.scope_pct.step = "1";

  function setOutput(key) {
    var out = $('[data-out="' + key + '"]');
    var v = state[key];
    if (key === "scope_pct") {
      out.textContent = v + "% · " + fmt.groupIndian(Math.round(base.function_points * v / 100)) + " FP";
    } else out.textContent = v + (key === "team_size" ? (v === 1 ? " person" : " people") : (v === 1 ? " month" : " months"));
  }

  function setSlider(key, value) {
    var el = sliders[key];
    if (value > Number(el.max)) el.max = String(value);
    if (value < Number(el.min)) el.min = String(value);
    el.value = String(value);
    state[key] = value;
    setOutput(key);
  }

  Object.keys(sliders).forEach(function (key) {
    setOutput(key);
    sliders[key].addEventListener("input", function () {
      state[key] = Number(sliders[key].value);
      setOutput(key);
      schedule();
    });
  });

  function applyChanges(changes) {
    Object.keys(changes).forEach(function (k) {
      var v = changes[k];
      if (k === "team_size" || k === "duration_months") setSlider(k, v);
      else if (k === "function_points") setSlider("scope_pct", Math.round(v / base.function_points * 100));
      else state.extra[k] = v;
    });
    refresh();
  }

  $("[data-reset]").addEventListener("click", function () {
    setSlider("team_size", base.team_size);
    setSlider("duration_months", base.duration_months);
    setSlider("scope_pct", 100);
    state.extra = {};
    refresh();
  });

  /* ------------------------------------------------ API */
  var timer = null, inflight = null;
  function schedule() { clearTimeout(timer); timer = setTimeout(refresh, 120); }

  function changesPayload() {
    var c = {
      team_size: state.team_size,
      duration_months: state.duration_months,
      function_points: Math.round(base.function_points * state.scope_pct / 100),
    };
    Object.keys(state.extra).forEach(function (k) { c[k] = state.extra[k]; });
    return c;
  }

  function syncUrl() {
    var q = new URLSearchParams({ id: subjectId });
    if (state.team_size !== base.team_size) q.set("team", state.team_size);
    if (state.duration_months !== base.duration_months) q.set("months", state.duration_months);
    if (state.scope_pct !== 100) q.set("scope", state.scope_pct);
    history.replaceState(null, "", location.pathname + "?" + q.toString());
  }

  function refresh() {
    if (inflight) inflight.abort();
    inflight = new AbortController();
    results.style.opacity = "0.6";
    results.setAttribute("aria-busy", "true");
    fetch(api, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: subjectId, changes: changesPayload() }), signal: inflight.signal,
    })
      .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
      .then(function (p) {
        payload = p;
        $("[data-api-error]").classList.add("hidden");
        $("[data-api-error]").classList.remove("flex");
        render(p);
        syncUrl();
      })
      .catch(function (e) {
        if (e.name === "AbortError") return;
        $("[data-api-error]").classList.remove("hidden");
        $("[data-api-error]").classList.add("flex");
      })
      .finally(function () { results.style.opacity = ""; results.removeAttribute("aria-busy"); });
  }

  /* ------------------------------------------------ init (restore levers from a shared URL) */
  render(payload);
  var q = new URLSearchParams(location.search);
  var restored = false;
  if (q.get("team")) { setSlider("team_size", Number(q.get("team"))); restored = true; }
  if (q.get("months")) { setSlider("duration_months", Number(q.get("months"))); restored = true; }
  if (q.get("scope")) { setSlider("scope_pct", Number(q.get("scope"))); restored = true; }
  if (restored) refresh();
})();
