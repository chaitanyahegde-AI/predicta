/* New estimate: multi-step form with inline validation and a live preview.
   Without JS every step shows at once and the server validates on submit. */
(function () {
  "use strict";

  var form = document.querySelector("[data-estimate-form]");
  if (!form) return;
  var meta = JSON.parse(document.getElementById("estimate-meta").textContent);
  var fmt = window.Costra;
  var steps = Array.prototype.slice.call(form.querySelectorAll("[data-step]"));
  var total = steps.length;
  var current = parseInt(form.getAttribute("data-start-step"), 10) || 1;
  var furthest = current;

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var val = function (name) {
    var el = form.elements[name];
    if (!el) return "";
    if (el instanceof RadioNodeList) return el.value;
    return (el.value || "").trim();
  };
  var num = function (s) {
    s = String(s || "").replace(/[,₹\s]/g, "");
    if (s === "") return null;
    var n = Number(s);
    return isFinite(n) ? n : NaN;
  };

  /* ------------------------------------------------ validation rules (mirror the server) */
  var rules = {
    name: function (v) { return v.length < 3 ? "Enter a project name of at least 3 characters." : v.length > 80 ? "Keep the project name under 80 characters." : ""; },
    domain: function (v) { return v ? "" : "Choose the business domain."; },
    stack: function (v) { return v ? "" : "Choose the main tech stack."; },
    methodology: function (v) { return v ? "" : "Choose a delivery methodology."; },
    delivery: function (v) { return v ? "" : "Choose how finished the software needs to be."; },
    ai_speedup: function (v) { return v ? "" : "Choose how much AI assistance you’ll use."; },
    ai_tool_cost: function (v) {
      if (!v) return "";
      var n = num(v);
      return (n === null || isNaN(n) || n < 0 || n > 200000 || Math.round(n) !== n) ? "Enter the monthly AI tool cost per person in rupees, 0 to 2,00,000." : "";
    },
    start: function (v) { return /^\d{4}-(0[1-9]|1[0-2])$/.test(v) ? "" : "Enter the start month."; },
    budget: function (v) {
      if (!v) return "";
      var n = num(v);
      if (isNaN(n)) return "Enter the budget as a number of rupees, e.g. 25000000.";
      if (n < 500000) return "Budget must be at least ₹5,00,000.";
      if (n > 5000 * 1e7) return "Budget looks too large. Check the number of zeros.";
      return "";
    },
    function_points: function (v) {
      if (val("sizing_method") !== "fp") return "";
      var n = num(v);
      if (n === null || isNaN(n)) return "Enter the size in function points.";
      return n < 50 || n > 20000 ? "Function points must be between 50 and 20,000." : "";
    },
    kloc: function (v) {
      if (val("sizing_method") !== "kloc") return "";
      var n = num(v);
      if (n === null || isNaN(n)) return "Enter the size in KLOC (thousands of lines of code).";
      return n < 1 || n > 2000 ? "KLOC must be between 1 and 2,000." : "";
    },
    integrations: intRule(0, 50, "Enter a whole number of integrations.", "Integrations must be between 0 and 50."),
    volatility: function (v) { return v ? "" : "Choose how much the requirements are likely to change."; },
    team_size: intRule(1, 200, "Enter the team size as a whole number.", "Team size must be between 1 and 200 people."),
    duration_months: intRule(1, 60, "Enter the duration in whole months.", "Duration must be between 1 and 60 months."),
    dev_experience: function (v) {
      var n = num(v);
      if (n === null || isNaN(n)) return "Enter the team's average years of experience.";
      return n < 0 || n > 30 ? "Experience must be between 0 and 30 years." : "";
    },
    complexity: function (v) { return v ? "" : "Choose a complexity level."; },
    blended_rate: intRule(30000, 2000000, "Enter the rate in rupees per person-month.", "Rate must be between ₹30,000 and ₹20,00,000 per person-month."),
  };
  function intRule(lo, hi, missing, range) {
    return function (v) {
      var n = num(v);
      if (n === null || isNaN(n) || Math.round(n) !== n) return missing;
      return n < lo || n > hi ? range : "";
    };
  }

  var alertIcon = '<svg class="icon-sm mt-px" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="' +
    ($("use") ? $("use").getAttribute("href").split("#")[0] : "") + '#circle-alert"/></svg>';

  function setError(name, msg) {
    var box = document.getElementById("err-" + name);
    var el = form.elements[name];
    if (box) {
      box.textContent = "";
      if (msg) { box.insertAdjacentHTML("afterbegin", alertIcon); box.appendChild(document.createTextNode(msg)); }
    }
    if (el && !(el instanceof RadioNodeList)) {
      if (msg) el.setAttribute("aria-invalid", "true"); else el.removeAttribute("aria-invalid");
    }
  }

  function fieldsIn(step) {
    var names = [];
    $$("input[name], select[name]", step).forEach(function (el) {
      if (names.indexOf(el.name) === -1 && rules[el.name]) names.push(el.name);
    });
    return names;
  }

  function validateStep(step) {
    var firstBad = null;
    fieldsIn(step).forEach(function (name) {
      var msg = rules[name](val(name));
      setError(name, msg);
      if (msg && !firstBad) firstBad = name;
    });
    if (firstBad) {
      var el = form.elements[firstBad];
      (el instanceof RadioNodeList ? el[0] : el).focus();
    }
    return !firstBad;
  }

  /* Re-check a field once the user has touched it, so errors clear as they fix them. */
  form.addEventListener("change", function (e) {
    var name = e.target.name;
    if (rules[name] && document.getElementById("err-" + name) && document.getElementById("err-" + name).textContent) {
      setError(name, rules[name](val(name)));
    }
  });
  form.addEventListener("input", function (e) {
    var name = e.target.name;
    var box = document.getElementById("err-" + name);
    if (rules[name] && box && box.textContent && !rules[name](val(name))) setError(name, "");
  });

  /* ------------------------------------------------ stepper */
  var backBtn = $("[data-back]", form), nextBtn = $("[data-next]", form), submitBtn = $("[data-submit]", form);
  var stepButtons = $$("[data-goto]");

  function render() {
    steps.forEach(function (s) { s.hidden = parseInt(s.getAttribute("data-step"), 10) !== current; s.classList.remove("border-t"); });
    stepButtons.forEach(function (b) {
      var n = parseInt(b.getAttribute("data-goto"), 10);
      var dot = $("[data-dot]", b), label = $("[data-step-label]", b);
      b.disabled = n > furthest;
      b.setAttribute("aria-current", n === current ? "step" : "false");
      dot.className = "step-dot " + (n === current ? "border-accent bg-accent text-on-accent"
        : n < current ? "border-accent bg-accent-soft text-accent"
        : n <= furthest ? "border-accent text-accent" : "border-line-strong text-ink-2");
      dot.innerHTML = n < current ? '<svg class="icon-sm" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><use href="' + alertIcon.match(/href="([^#]+)/)[1] + '#check"/></svg>' : String(n);
      if (label) label.className = "hidden font-medium sm:inline " + (n === current ? "text-ink" : "text-ink-2");
    });
    $("[data-step-mobile]").textContent = "Step " + current + " of " + total + ": " + meta.steps[current - 1];
    $("[data-step-count]", form).textContent = "Step " + current + " of " + total;
    backBtn.style.visibility = current === 1 ? "hidden" : "visible";
    nextBtn.classList.toggle("hidden", current === total);
    submitBtn.classList.toggle("hidden", current !== total);
    if (current === total) buildReview();
  }

  function go(n, focus) {
    current = Math.max(1, Math.min(total, n));
    furthest = Math.max(furthest, current);
    render();
    if (focus) {
      var h = $("h2", steps[current - 1]);
      h.setAttribute("tabindex", "-1");
      h.focus({ preventScroll: true });
      form.scrollIntoView({ behavior: fmt.reduceMotion ? "auto" : "smooth", block: "start" });
    }
  }

  nextBtn.addEventListener("click", function () {
    if (validateStep(steps[current - 1])) go(current + 1, true);
  });
  backBtn.addEventListener("click", function () { go(current - 1, true); });
  stepButtons.forEach(function (b) {
    b.addEventListener("click", function () {
      var n = parseInt(b.getAttribute("data-goto"), 10);
      if (n > current && !validateStep(steps[current - 1])) return;
      go(n, true);
    });
  });
  // Enter in a text field moves to the next step instead of submitting early.
  form.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && e.target.tagName === "INPUT" && current < total) {
      e.preventDefault();
      nextBtn.click();
    }
  });

  form.addEventListener("submit", function (e) {
    for (var i = 0; i < steps.length - 1; i++) {
      if (!validateStep(steps[i])) { e.preventDefault(); go(i + 1, false); validateStep(steps[i]); return; }
    }
    submitBtn.disabled = true;
    $("[data-submit-idle]", form).classList.add("hidden");
    $("[data-submit-busy]", form).classList.remove("hidden");
    $("[data-submit-busy]", form).classList.add("inline-flex");
  });

  /* ------------------------------------------------ sizing method + hints */
  function syncSizing() {
    var m = val("sizing_method");
    $$("[data-size]", form).forEach(function (el) { el.hidden = el.getAttribute("data-size") !== m; });
    klocHint();
  }
  function klocHint() {
    var hint = document.getElementById("kloc-hint");
    var k = num(val("kloc")), stack = val("stack");
    if (!hint) return;
    if (k && !isNaN(k) && stack) {
      var fp = Math.round(k * 1000 / meta.locPerFp[stack]);
      hint.textContent = "≈ " + fmt.groupIndian(fp) + " function points in " + meta.stackNames[stack] + ".";
    } else hint.textContent = "";
  }
  $$("input[name=sizing_method]", form).forEach(function (r) { r.addEventListener("change", syncSizing); });
  form.elements.kloc.addEventListener("input", klocHint);
  form.elements.stack.addEventListener("change", klocHint);

  $$("[data-inr-hint]", form).forEach(function (input) {
    var out = document.getElementById(input.getAttribute("data-inr-hint"));
    function upd() {
      var n = num(input.value);
      out.textContent = n && !isNaN(n) && n >= 1000 ? "= ₹" + fmt.groupIndian(n) + (n >= 1e5 ? " (" + fmt.inrCompact(n) + ")" : "") : "";
    }
    input.addEventListener("input", upd);
    upd();
  });

  /* ------------------------------------------------ review */
  function buildReview() {
    var box = $("[data-review]", form);
    var size = val("sizing_method") === "kloc"
      ? val("kloc") + " KLOC" + (val("stack") ? " (≈ " + fmt.groupIndian(Math.round(num(val("kloc")) * 1000 / meta.locPerFp[val("stack")])) + " FP)" : "")
      : fmt.groupIndian(num(val("function_points")) || 0) + " function points";
    var budget = num(val("budget"));
    var groups = [
      [1, "Project basics", [
        ["Project", val("name")], ["Domain", val("domain")], ["Tech stack", meta.stackNames[val("stack")] || "—"],
        ["Methodology", val("methodology")], ["Start", val("start") ? new Date(val("start") + "-01").toLocaleDateString("en-IN", { month: "short", year: "numeric" }) : "—"],
        ["Budget", budget ? fmt.inrCompact(budget) + " (₹" + fmt.groupIndian(budget) + ")" : "Not set"],
      ]],
      [2, "Size & scope", [["Delivery level", meta.delivery[val("delivery")] || "—"], ["Size", size], ["Integrations", val("integrations")], ["Requirements volatility", meta.volatility[val("volatility")] || "—"]]],
      [3, "Team & schedule", [
        ["Team", val("team_size") + (val("team_size") === "1" ? " person" : " people")], ["Duration", val("duration_months") + (val("duration_months") === "1" ? " month" : " months")],
        ["Experience", val("dev_experience") + " years average"], ["AI assistance", meta.ai[val("ai_speedup")] || "None"], ["AI tools", "₹" + fmt.groupIndian(num(val("ai_tool_cost")) || 0) + " per person per month"], ["Complexity", meta.complexity[val("complexity")] || "—"],
        ["Cost per person-month", "₹" + fmt.groupIndian(num(val("blended_rate")) || 0)],
      ]],
    ];
    box.textContent = "";
    groups.forEach(function (g) {
      var sec = document.createElement("section");
      sec.className = "rounded-(--radius-control) border border-line";
      var head = document.createElement("div");
      head.className = "flex items-center justify-between border-b border-line px-3 py-2";
      var h = document.createElement("h3");
      h.className = "text-sm font-medium";
      h.textContent = g[1];
      var edit = document.createElement("button");
      edit.type = "button";
      edit.className = "btn btn-ghost h-8 px-2 text-xs";
      edit.textContent = "Edit";
      edit.setAttribute("aria-label", "Edit " + g[1]);
      edit.addEventListener("click", function () { go(g[0], true); });
      head.appendChild(h); head.appendChild(edit);
      var dl = document.createElement("dl");
      dl.className = "grid grid-cols-1 gap-x-6 gap-y-2 px-3 py-3 text-sm sm:grid-cols-2";
      g[2].forEach(function (row) {
        var d = document.createElement("div");
        d.className = "flex justify-between gap-3 sm:block";
        var dt = document.createElement("dt"); dt.className = "text-xs text-ink-2"; dt.textContent = row[0];
        var dd = document.createElement("dd"); dd.className = "num text-right font-medium sm:text-left"; dd.textContent = row[1];
        d.appendChild(dt); d.appendChild(dd); dl.appendChild(d);
      });
      sec.appendChild(head); sec.appendChild(dl); box.appendChild(sec);
    });
  }

  /* ------------------------------------------------ live preview */
  var preview = $("[data-preview]");
  var timer = null, inflight = null;
  var missingLabels = { domain: "Domain", stack: "Tech stack", function_points: "Size (function points)", kloc: "Size (KLOC)", team_size: "Team size", duration_months: "Duration" };

  function updatePreview() {
    clearTimeout(timer);
    timer = setTimeout(function () {
      if (inflight) inflight.abort();
      inflight = new AbortController();
      $("[data-preview-busy]", preview).classList.remove("hidden");
      $("[data-preview-ready]", preview).style.opacity = "0.55";
      fetch(form.getAttribute("data-quick-url"), { method: "POST", body: new FormData(form), signal: inflight.signal })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(showPreview)
        .catch(function (err) {
          if (err.name === "AbortError") return;
          $("[data-preview-error]", preview).classList.remove("hidden");
        })
        .finally(function () {
          $("[data-preview-busy]", preview).classList.add("hidden");
          $("[data-preview-ready]", preview).style.opacity = "";
        });
    }, 350);
  }

  function showPreview(d) {
    $("[data-preview-error]", preview).classList.add("hidden");
    var empty = $("[data-preview-empty]", preview), ready = $("[data-preview-ready]", preview);
    if (!d.ready) {
      empty.classList.remove("hidden");
      ready.classList.add("hidden");
      var ul = $("[data-preview-missing]", preview);
      ul.textContent = "";
      d.missing.forEach(function (k) {
        var li = document.createElement("li");
        li.className = "flex items-center gap-1.5";
        li.innerHTML = '<span class="h-1.5 w-1.5 rounded-full bg-line-strong" aria-hidden="true"></span>';
        li.appendChild(document.createTextNode(missingLabels[k] || k));
        ul.appendChild(li);
      });
      return;
    }
    empty.classList.add("hidden");
    ready.classList.remove("hidden");
    $("[data-preview-p50]", preview).textContent = fmt.inrCompact(d.p50);
    $("[data-preview-p10]", preview).textContent = fmt.inrCompact(d.p10);
    $("[data-preview-p90]", preview).textContent = fmt.inrCompact(d.p90);
    var lo = d.p10 * 0.9, hi = d.p90 * 1.1, pos = function (v) { return ((v - lo) / (hi - lo) * 100).toFixed(1) + "%"; };
    var band = $("[data-preview-band]", preview);
    band.style.left = pos(d.p10);
    band.style.width = ((d.p90 - d.p10) / (hi - lo) * 100).toFixed(1) + "%";
    $("[data-preview-mark]", preview).style.left = pos(d.p50);
    var risk = $("[data-preview-risk]", preview);
    if (d.overrun_prob != null) {
      var p = Math.round(d.overrun_prob * 100);
      var cls = p >= 60 ? "text-over" : p >= 30 ? "text-on" : "text-under";
      risk.innerHTML = "";
      var strong = document.createElement("span");
      strong.className = "num font-semibold " + cls;
      strong.textContent = p + "%";
      risk.appendChild(strong);
      risk.appendChild(document.createTextNode(" chance of going over the budget"));
      risk.classList.remove("hidden");
    } else risk.classList.add("hidden");
    var feas = $("[data-preview-feasibility]", preview);
    if (d.feasibility) {
      var f = d.feasibility;
      $("[data-preview-feasibility-text]", preview).textContent =
        "This size is about " + fmt.groupIndian(Math.round(f.effort_pm)) + " person-months of work; the team and timeline give " +
        fmt.groupIndian(f.capacity_pm) + ". " +
        (f.team_needed ? "You’d need about " + f.team_needed + " people, or " + f.months_needed + " months." :
                         "No team size fits this timeline. Check the size, or plan it in phases.");
      feas.classList.remove("hidden");
    } else feas.classList.add("hidden");
  }

  form.addEventListener("input", updatePreview);
  form.addEventListener("change", updatePreview);

  /* ------------------------------------------------ init */
  $$("[data-js-only]", form).forEach(function (el) { el.hidden = false; });
  backBtn.hidden = false;
  nextBtn.hidden = false;
  syncSizing();
  if (form.querySelector('[aria-invalid="true"]')) {
    furthest = total - 1;
  }
  /* Suggest a subscription amount when an AI level is picked, until the user types their own. */
  var aiCost = $("[data-ai-cost]");
  if (aiCost) {
    aiCost.addEventListener("input", function () { aiCost.dataset.touched = "1"; });
    if (aiCost.value && aiCost.value !== "0") aiCost.dataset.touched = "1";
    $$('input[name="ai_speedup"]').forEach(function (r) {
      r.addEventListener("change", function () {
        if (aiCost.dataset.touched || !(r.value in meta.aiToolHint)) return;
        aiCost.value = String(meta.aiToolHint[r.value]);
        aiCost.dispatchEvent(new Event("change", { bubbles: true }));
      });
    });
  }

  render();
  updatePreview();
  var summary = $("[data-error-summary]");
  if (summary) summary.focus();
})();
