/* Prediction result charts: cost distribution, breakdown, and cost drivers. */
(function () {
  "use strict";

  var src = document.getElementById("prediction-data");
  if (!src || !window.Chart) return;
  var data = JSON.parse(src.textContent);
  var C = window.CostraCharts, fmt = window.Costra;

  /* ------------------------------------------------ distribution */
  var distCanvas = document.getElementById("dist-chart");
  if (distCanvas) {
    C.register(function () {
      var t = C.theme(), d = data.dist, budget = data.budget;
      var pts = d.x.map(function (x, i) { return { x: x, y: d.y[i] }; });
      var budgetLine = {
        id: "budgetLine",
        afterDatasetsDraw: function (chart) {
          var xs = chart.scales.x, area = chart.chartArea, ctx = chart.ctx;
          function vline(v, label, dashed, color) {
            if (v < xs.min || v > xs.max) return;
            var x = xs.getPixelForValue(v);
            ctx.save();
            ctx.strokeStyle = color; ctx.lineWidth = 1.5;
            if (dashed) ctx.setLineDash([6, 4]);
            ctx.beginPath(); ctx.moveTo(x, area.top + 16); ctx.lineTo(x, area.bottom); ctx.stroke();
            ctx.setLineDash([]);
            ctx.fillStyle = t.ink2; ctx.font = '500 11px "Fira Sans", sans-serif'; ctx.textAlign = "center";
            ctx.fillText(label, x, area.top + 9);
            ctx.restore();
          }
          if (budget) vline(budget, "Budget " + fmt.inrCompact(budget), true, t.ink2);
          vline(data.p50, "P50", false, t.accent);
        },
      };
      return new Chart(distCanvas, {
        type: "line",
        data: {
          datasets: [{
            data: pts, parsing: false, borderWidth: 2, pointRadius: 0, tension: 0.35, fill: "origin",
            segment: {
              borderColor: function (ctx) { return budget && ctx.p1.parsed.x > budget ? t.over : t.accent; },
              backgroundColor: function (ctx) { return budget && ctx.p1.parsed.x > budget ? C.alpha(t.over, 0.18) : C.alpha(t.accent, 0.18); },
            },
            borderColor: t.accent,
          }],
        },
        options: {
          interaction: { mode: "nearest", axis: "x", intersect: false },
          layout: { padding: { top: 4, right: 12 } },
          scales: {
            x: { type: "linear", min: d.x[0], max: d.x[d.x.length - 1], grid: { display: false }, border: { color: t.lineStrong },
                 ticks: { maxTicksLimit: 7, callback: function (v) { return fmt.inrAxis(v); } } },
            y: { display: false, min: 0, max: 1.15 },
          },
          plugins: {
            tooltip: {
              displayColors: false,
              callbacks: {
                title: function (items) { return "Final cost " + fmt.inrCompact(items[0].parsed.x); },
                label: function (ctx) {
                  if (!budget) return "Relative likelihood " + Math.round(ctx.parsed.y * 100) + "% of peak";
                  return ctx.parsed.x > budget ? "Above budget" : "Within budget";
                },
              },
            },
          },
        },
        plugins: [budgetLine, C.plugins.crosshair],
      });
    });
    C.hideSkeleton(distCanvas);
  }

  /* ------------------------------------------------ breakdown (phase / resource) */
  var bdCanvas = document.getElementById("breakdown-chart");
  var mode = "phases";
  var bdChart = null;
  if (bdCanvas) {
    bdChart = C.register(function () {
      var t = C.theme();
      var rows = data[mode];
      return new Chart(bdCanvas, {
        type: "bar",
        data: {
          labels: rows.map(function (r) { return r.name; }),
          datasets: [{ data: rows.map(function (r) { return r.cost; }), backgroundColor: t.accent,
                       hoverBackgroundColor: C.alpha(t.accent, 0.8), borderRadius: 4, borderSkipped: "start", barThickness: 16 }],
        },
        options: {
          indexAxis: "y",
          layout: { padding: { right: 70 } },
          scales: {
            x: { beginAtZero: true, grid: { color: t.line }, border: { display: false },
                 ticks: { maxTicksLimit: 5, callback: function (v) { return fmt.inrAxis(v); } } },
            y: { grid: { display: false }, border: { color: t.lineStrong } },
          },
          plugins: {
            barTipLabels: { format: function (v) { return fmt.inrCompact(v) ; } },
            tooltip: {
              displayColors: false,
              callbacks: {
                label: function (ctx) {
                  var r = data[mode][ctx.dataIndex];
                  return fmt.inrCompact(r.cost) + " · " + (r.share * 100).toFixed(1) + "% of total";
                },
              },
            },
          },
        },
        plugins: [C.plugins.barTipLabels],
      });
    });
    C.hideSkeleton(bdCanvas);

    document.querySelectorAll("[data-breakdown]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        mode = btn.getAttribute("data-breakdown");
        document.querySelectorAll("[data-breakdown]").forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
        document.querySelectorAll("[data-breakdown-table]").forEach(function (tb) {
          tb.classList.toggle("hidden", tb.getAttribute("data-breakdown-table") !== mode);
        });
        var rows = data[mode];
        var chart = Chart.getChart(bdCanvas);
        chart.data.labels = rows.map(function (r) { return r.name; });
        chart.data.datasets[0].data = rows.map(function (r) { return r.cost; });
        chart.update();
      });
    });
  }

  /* ------------------------------------------------ drivers (diverging) */
  var drvCanvas = document.getElementById("drivers-chart");
  if (drvCanvas) {
    C.register(function () {
      var t = C.theme(), rows = data.drivers;
      var vals = rows.map(function (r) { return r.impact_pct; });
      var maxAbs = Math.max.apply(null, vals.map(Math.abs).concat([10]));
      var step = maxAbs > 60 ? 25 : maxAbs > 30 ? 20 : maxAbs > 15 ? 10 : 5;
      var maxPos = Math.max.apply(null, vals.concat([step]));
      var maxNeg = Math.max.apply(null, vals.map(function (v) { return -v; }).concat([step]));
      // Asymmetric axis: room for the largest bar on each side, zero stays visible.
      var hi = Math.ceil(maxPos / step) * step, lo = -Math.ceil(maxNeg / step) * step;
      return new Chart(drvCanvas, {
        type: "bar",
        data: {
          labels: rows.map(function (r) { return r.label; }),
          datasets: [{
            data: vals,
            backgroundColor: vals.map(function (v) { return v > 0 ? t.over : t.under; }),
            hoverBackgroundColor: vals.map(function (v) { return C.alpha(v > 0 ? t.over : t.under, 0.8); }),
            borderRadius: 4, borderSkipped: "start", barThickness: 14,
          }],
        },
        options: {
          indexAxis: "y",
          layout: { padding: { left: 4, right: 48 } },
          scales: {
            x: { min: lo, max: hi, border: { display: false },
                 grid: { color: function (ctx) { return ctx.tick.value === 0 ? t.lineStrong : t.line; } },
                 ticks: { stepSize: step, maxRotation: 0, callback: function (v) { return (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v) + "%"; } } },
            y: { grid: { display: false }, border: { display: false } },
          },
          plugins: {
            barTipLabels: { format: function (v) { return fmt.pctSigned(v); } },
            tooltip: {
              displayColors: false,
              callbacks: {
                label: function (ctx) {
                  var r = rows[ctx.dataIndex];
                  return [fmt.pctSigned(r.impact_pct) + (r.impact_pct > 0 ? " more" : " less") + " labour cost", r.detail];
                },
              },
            },
          },
        },
        plugins: [C.plugins.barTipLabels],
      });
    });
    C.hideSkeleton(drvCanvas);
  }
})();
