/* API Automation Toolkit — dashboard interactions (vanilla JS, no deps) */
(function () {
  "use strict";

  // ── Mobile sidebar toggle ────────────────────────────────────────────────
  function initNav() {
    const toggle = document.querySelector("[data-nav-toggle]");
    const scrim = document.querySelector(".scrim");
    if (toggle) toggle.addEventListener("click", () => document.body.classList.toggle("nav-open"));
    if (scrim) scrim.addEventListener("click", () => document.body.classList.remove("nav-open"));
    document.querySelectorAll(".nav__link").forEach((link) =>
      link.addEventListener("click", () => document.body.classList.remove("nav-open"))
    );
  }

  // ── Toasts: auto-dismiss + manual close ──────────────────────────────────
  function initToasts() {
    document.querySelectorAll(".toast").forEach((toast) => {
      const close = () => {
        toast.style.transition = "opacity .25s, transform .25s";
        toast.style.opacity = "0";
        toast.style.transform = "translateX(30px)";
        setTimeout(() => toast.remove(), 260);
      };
      const btn = toast.querySelector(".toast__close");
      if (btn) btn.addEventListener("click", close);
      setTimeout(close, 5200);
    });
  }

  // ── Copy-to-clipboard buttons ────────────────────────────────────────────
  function initCopy() {
    document.querySelectorAll("[data-copy]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const sel = btn.getAttribute("data-copy");
        const target = sel ? document.querySelector(sel) : null;
        const text = btn.getAttribute("data-copy-text") || (target ? target.textContent : "");
        try {
          await navigator.clipboard.writeText(text.trim());
          const original = btn.innerHTML;
          btn.innerHTML = "Copied";
          btn.classList.add("badge--success");
          setTimeout(() => {
            btn.innerHTML = original;
            btn.classList.remove("badge--success");
          }, 1400);
        } catch (e) {
          /* clipboard blocked — ignore */
        }
      });
    });
  }

  // ── Loading state on form submit ─────────────────────────────────────────
  function initFormLoading() {
    document.querySelectorAll("form[data-loading]").forEach((form) => {
      form.addEventListener("submit", () => {
        const btn = form.querySelector('[type="submit"]');
        if (btn && !btn.disabled) {
          btn.dataset.label = btn.innerHTML;
          btn.classList.add("is-loading");
          btn.innerHTML = '<span class="spinner"></span> Working…';
        }
      });
    });
  }

  // ── Auth-type conditional fields (client form) ───────────────────────────
  function initAuthFields() {
    const select = document.querySelector('[data-role="auth-type"]');
    if (!select) return;
    const update = () => {
      const val = select.value;
      document.querySelectorAll("[data-auth-when]").forEach((el) => {
        const when = el.getAttribute("data-auth-when").split(",");
        el.classList.toggle("hide", !when.includes(val));
      });
    };
    select.addEventListener("change", update);
    update();
  }

  // ── Chart.js trend chart ─────────────────────────────────────────────────
  function initTrendChart() {
    const el = document.getElementById("trendChart");
    if (!el || typeof Chart === "undefined") return;
    let data;
    try {
      data = JSON.parse(el.getAttribute("data-series"));
    } catch (e) {
      return;
    }
    const ctx = el.getContext("2d");
    const green = ctx.createLinearGradient(0, 0, 0, 300);
    green.addColorStop(0, "rgba(52,211,153,0.35)");
    green.addColorStop(1, "rgba(52,211,153,0.02)");
    const red = ctx.createLinearGradient(0, 0, 0, 300);
    red.addColorStop(0, "rgba(248,113,113,0.30)");
    red.addColorStop(1, "rgba(248,113,113,0.02)");

    new Chart(ctx, {
      type: "line",
      data: {
        labels: data.labels,
        datasets: [
          {
            label: "Successful",
            data: data.success,
            borderColor: "#34d399",
            backgroundColor: green,
            fill: true,
            tension: 0.38,
            borderWidth: 2,
            pointRadius: 0,
            pointHoverRadius: 5,
            pointHoverBackgroundColor: "#34d399",
          },
          {
            label: "Failed",
            data: data.failure,
            borderColor: "#f87171",
            backgroundColor: red,
            fill: true,
            tension: 0.38,
            borderWidth: 2,
            pointRadius: 0,
            pointHoverRadius: 5,
            pointHoverBackgroundColor: "#f87171",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: {
            align: "end",
            labels: { color: "#8a95ad", usePointStyle: true, pointStyle: "circle", boxWidth: 8, padding: 16 },
          },
          tooltip: {
            backgroundColor: "#121a2b",
            borderColor: "rgba(255,255,255,0.14)",
            borderWidth: 1,
            titleColor: "#e7ecf7",
            bodyColor: "#c2cadd",
            padding: 12,
            cornerRadius: 10,
          },
        },
        scales: {
          x: {
            grid: { color: "rgba(255,255,255,0.04)" },
            ticks: { color: "#5f6a83", maxRotation: 0, autoSkipPadding: 16 },
            border: { display: false },
          },
          y: {
            beginAtZero: true,
            grid: { color: "rgba(255,255,255,0.05)" },
            ticks: { color: "#5f6a83", precision: 0 },
            border: { display: false },
          },
        },
      },
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initNav();
    initToasts();
    initCopy();
    initFormLoading();
    initAuthFields();
    initTrendChart();
  });
})();
