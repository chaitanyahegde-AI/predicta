/* Chart.js defaults and helpers that follow the Costra design tokens. */
(function () {
  "use strict";

  function token(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  function theme() {
    return {
      ink: token("--c-ink"),
      ink2: token("--c-ink-2"),
      ink3: token("--c-ink-3"),
      line: token("--c-border"),
      lineStrong: token("--c-border-strong"),
      surface: token("--c-surface"),
      accent: token("--c-accent"),
      under: token("--c-under"),
      on: token("--c-on"),
      over: token("--c-over"),
    };
  }

  function applyDefaults() {
    var t = theme();
    Chart.defaults.font.family = '"Fira Sans", ui-sans-serif, system-ui, sans-serif';
    Chart.defaults.font.size = 12;
    Chart.defaults.color = t.ink2;
    Chart.defaults.borderColor = t.line;
    Chart.defaults.maintainAspectRatio = false;
    Chart.defaults.animation.duration = window.Costra.reduceMotion ? 0 : 300;
    Chart.defaults.plugins.legend.display = false; // legends are HTML, above each chart
    var tt = Chart.defaults.plugins.tooltip;
    tt.backgroundColor = t.surface;
    tt.titleColor = t.ink2;
    tt.bodyColor = t.ink;
    tt.borderColor = t.lineStrong;
    tt.borderWidth = 1;
    tt.cornerRadius = 6;
    tt.padding = 10;
    tt.boxPadding = 4;
    tt.titleFont = { weight: "500", size: 12 };
    tt.bodyFont = { size: 12 };
    tt.usePointStyle = true;
  }

  function alpha(color, a) {
    // Works for #rrggbb tokens.
    var h = color.replace("#", "");
    var r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
    return "rgba(" + r + "," + g + "," + b + "," + a + ")";
  }

  /* Vertical hairline that follows the hovered x position. */
  var crosshair = {
    id: "crosshair",
    afterDatasetsDraw: function (chart) {
      var active = chart.tooltip && chart.tooltip.getActiveElements();
      if (!active || !active.length) return;
      var x = active[0].element.x, area = chart.chartArea, ctx = chart.ctx;
      ctx.save();
      ctx.strokeStyle = theme().lineStrong;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, area.top);
      ctx.lineTo(x, area.bottom);
      ctx.stroke();
      ctx.restore();
    },
  };

  /* Labelled vertical marker, e.g. "Today". */
  var marker = {
    id: "marker",
    beforeDatasetsDraw: function (chart, _args, opts) {
      if (opts == null || opts.index == null) return;
      var xScale = chart.scales.x, area = chart.chartArea, ctx = chart.ctx, t = theme();
      var x = xScale.getPixelForValue(opts.index);
      ctx.save();
      ctx.strokeStyle = t.ink3;
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(x, area.top + 14);
      ctx.lineTo(x, area.bottom);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = t.ink2;
      ctx.font = '500 11px "Fira Sans", sans-serif';
      ctx.textAlign = "center";
      ctx.fillText(opts.label || "", x, area.top + 8);
      ctx.restore();
    },
  };

  /* Value label at the tip of each horizontal bar, in text ink (never series colour). */
  var barTipLabels = {
    id: "barTipLabels",
    afterDatasetsDraw: function (chart, _args, opts) {
      if (!opts || !opts.format) return;
      var ctx = chart.ctx, t = theme();
      chart.data.datasets.forEach(function (ds, di) {
        chart.getDatasetMeta(di).data.forEach(function (bar, i) {
          var v = ds.data[i];
          ctx.save();
          ctx.fillStyle = t.ink2;
          ctx.font = '500 11px "Fira Sans", sans-serif';
          ctx.textBaseline = "middle";
          ctx.textAlign = "left";
          var neg = v < 0, label = opts.format(v), w = ctx.measureText(label).width;
          var area = chart.chartArea;
          // Flip to the other side of the bar's base when the label would leave the plot.
          if (neg && bar.x - 6 - w < area.left) { neg = false; ctx.fillText(label, bar.base + 6, bar.y); ctx.restore(); return; }
          // Bar runs to the edge: write the label inside its end, in white.
          if (!neg && bar.x + 6 + w > area.right + 44) { ctx.textAlign = "right"; ctx.fillStyle = "#FFFFFF"; ctx.fillText(label, bar.x - 6, bar.y); ctx.restore(); return; }
          ctx.textAlign = neg ? "right" : "left";
          ctx.fillText(label, bar.x + (neg ? -6 : 6), bar.y);
          ctx.restore();
        });
      });
    },
  };

  /* Re-render charts when the theme changes so colours follow the tokens. */
  var builders = [];
  function register(build) {
    var chart = build();
    builders.push({ build: build, chart: chart });
    return chart;
  }
  document.addEventListener("costra:themechange", function () {
    applyDefaults();
    builders.forEach(function (b) {
      b.chart.destroy();
      b.chart = b.build();
    });
  });

  function hideSkeleton(canvas) {
    var sk = canvas.parentElement.querySelector("[data-chart-skeleton]");
    if (sk) sk.remove();
  }

  applyDefaults();
  window.CostraCharts = {
    theme: theme,
    alpha: alpha,
    register: register,
    hideSkeleton: hideSkeleton,
    plugins: { crosshair: crosshair, marker: marker, barTipLabels: barTipLabels },
  };
})();
