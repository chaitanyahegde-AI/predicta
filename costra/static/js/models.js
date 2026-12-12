/* Model insights charts: error by model, R² by model, actual vs predicted scatter. */
(function () {
  "use strict";

  var src = document.getElementById("models-data");
  if (!src || !window.Chart) return;
  var payload = JSON.parse(src.textContent), models = payload.models, pm = payload.unit === "pm";
  var C = window.CostraCharts, fmt = window.Costra;
  var names = models.map(function (m) { return m.name; });
  // Effort models report person-months; cost models report rupees.
  var lakhs = function (v) { return pm ? v.toFixed(1) + " PM" : "₹" + (v / 1e5).toFixed(1) + " L"; };
  var short = function (v) { return pm ? (v < 10 ? v.toFixed(1) : Math.round(v)) + " PM" : fmt.inrCompact(v); };
  var axis = function (v) { return pm ? v + " PM" : fmt.inrAxis(v); };

  /* ------------------------------------------------ MAE / RMSE */
  var errCanvas = document.getElementById("err-chart");
  C.register(function () {
    var t = C.theme();
    return new Chart(errCanvas, {
      type: "bar",
      data: {
        labels: names,
        datasets: [
          { label: "MAE", data: models.map(function (m) { return m.mae; }), backgroundColor: t.accent, borderRadius: 4, borderSkipped: "start", barThickness: 10 },
          { label: "RMSE", data: models.map(function (m) { return m.rmse; }), backgroundColor: t.lineStrong, borderRadius: 4, borderSkipped: "start", barThickness: 10 },
        ],
      },
      options: {
        indexAxis: "y",
        layout: { padding: { right: 8 } },
        scales: {
          x: { beginAtZero: true, grid: { color: t.line }, border: { display: false },
               ticks: { maxTicksLimit: 6, callback: function (v) { return pm ? v + " PM" : "₹" + Math.round(v / 1e5) + " L"; } } },
          y: { grid: { display: false }, border: { color: t.lineStrong } },
        },
        plugins: { tooltip: { callbacks: { label: function (ctx) { return " " + ctx.dataset.label + "  " + lakhs(ctx.parsed.x); } } } },
      },
    });
  });

  /* ------------------------------------------------ R² */
  var r2Canvas = document.getElementById("r2-chart");
  C.register(function () {
    var t = C.theme();
    return new Chart(r2Canvas, {
      type: "bar",
      data: {
        labels: names,
        datasets: [{ label: "R²", data: models.map(function (m) { return m.r2; }),
          backgroundColor: models.map(function (m) { return m.production ? t.accent : C.alpha(t.accent, 0.45); }),
          borderRadius: 4, borderSkipped: "start", barThickness: 14 }],
      },
      options: {
        indexAxis: "y",
        layout: { padding: { right: 44 } },
        scales: {
          x: { min: 0, max: 1, grid: { color: t.line }, border: { display: false }, ticks: { stepSize: 0.2 } },
          y: { grid: { display: false }, border: { color: t.lineStrong } },
        },
        plugins: {
          barTipLabels: { format: function (v) { return v.toFixed(3); } },
          tooltip: { displayColors: false, callbacks: { label: function (ctx) { return "R² " + ctx.parsed.x.toFixed(3); } } },
        },
      },
      plugins: [C.plugins.barTipLabels],
    });
  });

  /* ------------------------------------------------ scatter */
  var scCanvas = document.getElementById("scatter-chart");
  var current = (models.find(function (m) { return m.production; }) || models[0]).key;
  var all = [];
  models.forEach(function (m) { m.points.forEach(function (p) { all.push(p[0], p[1]); }); });
  var lo = Math.min.apply(null, all) * 0.9, hi = Math.max.apply(null, all) * 1.05;

  function nice(v) { var m = v / Math.pow(10, Math.floor(Math.log10(v) + 1e-9)); return [1, 2, 5].indexOf(Math.round(m)) >= 0 && Math.abs(m - Math.round(m)) < 0.01; }
  function logTick(v) { return nice(v) ? axis(v) : ""; }
  function logGrid(t) { return function (ctx) { return ctx.tick && nice(ctx.tick.value) ? t.line : "transparent"; }; }

  function modelBy(key) { return models.find(function (m) { return m.key === key; }); }
  function points(key) { return modelBy(key).points.map(function (p) { return { x: p[0], y: p[1] }; }); }

  var guides = {
    id: "guides",
    beforeDatasetsDraw: function (chart) {
      var t = C.theme(), xs = chart.scales.x, ys = chart.scales.y, ctx = chart.ctx, area = chart.chartArea;
      ctx.save();
      ctx.beginPath(); ctx.rect(area.left, area.top, area.width, area.height); ctx.clip();
      // ±25% band
      ctx.fillStyle = C.alpha(t.ink3, 0.10);
      ctx.beginPath();
      ctx.moveTo(xs.getPixelForValue(lo), ys.getPixelForValue(lo * 1.25));
      ctx.lineTo(xs.getPixelForValue(hi), ys.getPixelForValue(hi * 1.25));
      ctx.lineTo(xs.getPixelForValue(hi), ys.getPixelForValue(hi * 0.75));
      ctx.lineTo(xs.getPixelForValue(lo), ys.getPixelForValue(lo * 0.75));
      ctx.closePath(); ctx.fill();
      // y = x
      ctx.strokeStyle = t.ink2; ctx.lineWidth = 1.5; ctx.setLineDash([6, 4]);
      ctx.beginPath();
      ctx.moveTo(xs.getPixelForValue(lo), ys.getPixelForValue(lo));
      ctx.lineTo(xs.getPixelForValue(hi), ys.getPixelForValue(hi));
      ctx.stroke();
      ctx.restore();
    },
  };

  C.register(function () {
    var t = C.theme();
    return new Chart(scCanvas, {
      type: "scatter",
      data: { datasets: [{ label: "Test project", data: points(current), pointRadius: 4.5, pointHoverRadius: 6, pointHitRadius: 10,
        backgroundColor: C.alpha(t.accent, 0.85), borderColor: t.surface, borderWidth: 1.5 }] },
      options: {
        interaction: { mode: "nearest", intersect: false },
        scales: {
          // Log scale: costs span lakhs to crores, so equal distances mean equal % errors.
          x: { type: "logarithmic", min: lo, max: hi, title: { display: true, text: pm ? "Actual effort (log scale)" : "Actual cost (log scale)", color: t.ink2 },
               grid: { color: logGrid(t) }, border: { color: t.lineStrong }, ticks: { autoSkip: false, maxRotation: 0, callback: logTick } },
          y: { type: "logarithmic", min: lo, max: hi, title: { display: true, text: pm ? "Predicted effort (log scale)" : "Predicted cost (log scale)", color: t.ink2 },
               grid: { color: logGrid(t) }, border: { display: false }, ticks: { autoSkip: false, callback: logTick } },
        },
        plugins: {
          tooltip: {
            displayColors: false,
            callbacks: {
              title: function () { return modelBy(current).name; },
              label: function (ctx) {
                var a = ctx.parsed.x, p = ctx.parsed.y;
                return ["Actual " + short(a), "Predicted " + short(p) + " (" + fmt.pctSigned((p / a - 1) * 100) + ")"];
              },
            },
          },
        },
      },
      plugins: [guides],
    });
  });

  function renderScatterExtras() {
    var m = modelBy(current);
    var within25 = m.points.filter(function (p) { return Math.abs(p[1] / p[0] - 1) <= 0.25; }).length;
    document.querySelector("[data-scatter-summary]").textContent =
      m.name + ": " + within25 + " of " + m.points.length + " projects within ±25%. MAE " + lakhs(m.mae) + ", R² " + m.r2.toFixed(3) + ".";
    var tb = document.querySelector("[data-scatter-table]");
    tb.textContent = "";
    m.points.forEach(function (p, i) {
      var tr = document.createElement("tr");
      var cells = [String(i + 1), short(p[0]), short(p[1]), fmt.pctSigned((p[1] / p[0] - 1) * 100)];
      cells.forEach(function (c, j) {
        var cell = document.createElement(j === 0 ? "th" : "td");
        if (j === 0) { cell.scope = "row"; cell.className = "h-9 border-b border-line px-3 text-left font-normal text-ink-2"; }
        else cell.className = "num h-9 text-right";
        cell.textContent = c;
        tr.appendChild(cell);
      });
      tb.appendChild(tr);
    });
  }
  renderScatterExtras();

  document.querySelectorAll("[data-scatter-model]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      current = btn.getAttribute("data-scatter-model");
      document.querySelectorAll("[data-scatter-model]").forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
      var chart = Chart.getChart(scCanvas);
      chart.data.datasets[0].data = points(current);
      chart.update();
      renderScatterExtras();
    });
  });
})();
