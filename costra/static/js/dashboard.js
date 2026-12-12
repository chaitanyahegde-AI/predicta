/* Dashboard charts: predicted vs actual trend, and variance by project. */
(function () {
  "use strict";

  var source = document.getElementById("dashboard-data");
  if (!source || !window.Chart) return;
  var data = JSON.parse(source.textContent);
  var C = window.CostraCharts;
  var fmt = window.Costra;

  function shortMonth(label) {
    // "Jan 2027" -> "Jan ’27" on January, otherwise "Feb".
    var parts = label.split(" ");
    return parts[0] === "Jan" ? "Jan ’" + parts[1].slice(2) : parts[0];
  }

  /* ------------------------------------------------ predicted vs actual */
  var trendCanvas = document.getElementById("trend-chart");
  if (trendCanvas) {
    C.register(function () {
      var t = C.theme(), tr = data.trend;
      return new Chart(trendCanvas, {
        type: "line",
        data: {
          labels: tr.labels,
          datasets: [
            { key: "p90", label: "80% range high", data: tr.p90, borderWidth: 0, pointRadius: 0, pointHitRadius: 0,
              fill: "+1", backgroundColor: C.alpha(t.accent, 0.14), order: 5 },
            { key: "p10", label: "80% range low", data: tr.p10, borderWidth: 0, pointRadius: 0, pointHitRadius: 0,
              fill: false, order: 5 },
            { key: "plan", label: "Planned budget", data: tr.plan, borderColor: t.ink3, borderWidth: 1.5,
              pointRadius: 0, tension: 0.3, order: 3 },
            { key: "predicted", label: "Predicted", data: tr.predicted, borderColor: t.ink, borderWidth: 2,
              borderDash: [5, 4], pointRadius: 0, tension: 0.3, order: 2 },
            { key: "actual", label: "Actual", data: tr.actual, borderColor: t.accent, borderWidth: 2,
              pointRadius: function (ctx) { return ctx.dataIndex === tr.as_of_position ? 4 : 0; },
              pointBackgroundColor: t.accent, pointBorderColor: t.surface, pointBorderWidth: 2,
              tension: 0.3, order: 1 },
          ],
        },
        options: {
          interaction: { mode: "index", intersect: false },
          layout: { padding: { top: 6, right: 8 } },
          scales: {
            x: {
              grid: { display: false },
              border: { color: t.lineStrong },
              ticks: { maxRotation: 0, autoSkipPadding: 12, callback: function (v) { return shortMonth(this.getLabelForValue(v)); } },
            },
            y: {
              beginAtZero: true,
              grid: { color: t.line },
              border: { display: false },
              ticks: { maxTicksLimit: 6, callback: function (v) { return fmt.inrAxis(v); } },
            },
          },
          plugins: {
            marker: { index: tr.as_of_position, label: "Today" },
            tooltip: {
              filter: function (item) { return item.dataset.key !== "p10" && item.raw != null; },
              itemSort: function (a, b) {
                var order = { actual: 0, predicted: 1, p90: 2, plan: 3 };
                return order[a.dataset.key] - order[b.dataset.key];
              },
              callbacks: {
                label: function (ctx) {
                  var k = ctx.dataset.key;
                  if (k === "p90") {
                    var lo = tr.p10[ctx.dataIndex];
                    if (ctx.dataIndex <= tr.as_of_position) return null;
                    return " 80% range  " + fmt.inrCompact(lo) + " – " + fmt.inrCompact(ctx.raw);
                  }
                  return " " + ctx.dataset.label + "  " + fmt.inrCompact(ctx.raw);
                },
                labelPointStyle: function () { return { pointStyle: "line", rotation: 0 }; },
                labelColor: function (ctx) {
                  var c = ctx.dataset.key === "p90" ? C.alpha(C.theme().accent, 0.4) : ctx.dataset.borderColor;
                  return { borderColor: c, backgroundColor: c, borderWidth: 2 };
                },
              },
            },
          },
        },
        plugins: [C.plugins.crosshair, C.plugins.marker],
      });
    });
    C.hideSkeleton(trendCanvas);
  }

  /* ------------------------------------------------ variance by project */
  var varCanvas = document.getElementById("variance-chart");
  if (varCanvas) {
    C.register(function () {
      var t = C.theme();
      var rows = data.variance;
      var colorFor = { under: t.under, on: t.on, over: t.over };
      var statusText = { under: "Under budget", on: "On budget", over: "Over budget" };
      var values = rows.map(function (r) { return r.variance_pct; });
      var maxAbs = Math.max.apply(null, values.map(Math.abs).concat([5]));
      var step = maxAbs > 10 ? 10 : 5;
      var bound = Math.ceil(maxAbs / step) * step;
      return new Chart(varCanvas, {
        type: "bar",
        data: {
          labels: rows.map(function (r) { return r.name; }),
          datasets: [{
            label: "Variance",
            data: values,
            backgroundColor: rows.map(function (r) { return colorFor[r.status]; }),
            hoverBackgroundColor: rows.map(function (r) { return C.alpha(colorFor[r.status], 0.8); }),
            borderRadius: 4,
            borderSkipped: "start",
            barThickness: 14,
          }],
        },
        options: {
          indexAxis: "y",
          layout: { padding: { left: 4, right: 44 } },
          scales: {
            x: {
              min: -bound, max: bound,
              grid: { color: function (ctx) { return ctx.tick.value === 0 ? t.lineStrong : t.line; } },
              border: { display: false },
              ticks: { stepSize: step, maxRotation: 0, callback: function (v) { return (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v) + "%"; } },
            },
            y: {
              grid: { display: false },
              border: { display: false },
              ticks: {
                color: t.ink2,
                callback: function (v) {
                  var l = this.getLabelForValue(v);
                  return l.length > 22 ? l.slice(0, 21) + "…" : l;
                },
              },
            },
          },
          plugins: {
            barTipLabels: { format: function (v) { return fmt.pctSigned(v); } },
            tooltip: {
              displayColors: false,
              callbacks: {
                title: function (items) { return rows[items[0].dataIndex].name; },
                label: function (ctx) {
                  var r = rows[ctx.dataIndex];
                  return [fmt.pctSigned(r.variance_pct) + "  (" + (r.variance_abs > 0 ? "+" : "") + fmt.inrCompact(r.variance_abs) + ")", statusText[r.status]];
                },
              },
            },
          },
        },
        plugins: [C.plugins.barTipLabels],
      });
    });
    C.hideSkeleton(varCanvas);
  }
})();
