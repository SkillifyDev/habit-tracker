document.addEventListener("DOMContentLoaded", () => {
  // ---------- Mobile menu toggle ----------
  const hamburger = document.querySelector(".hamburger");
  if (hamburger)
    hamburger.addEventListener("click", () =>
      document.body.classList.toggle("nav-open")
    );

  // ---------- Chart.js setup ----------
  let statsChart = null;
  const canvas = document.getElementById("statsChart");

  async function fetchStats() {
    const res = await fetch("/api/stats");
    if (!res.ok) throw new Error("Stats fetch failed");
    return await res.json();
  }

  function createOrUpdateChart(labels, dataPoints) {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    // normalize keys (app.py returns {dates, counts})
    const labs = labels || [];
    const dataArr = dataPoints || [];

    if (!statsChart) {
      statsChart = new Chart(ctx, {
        type: "line",
        data: {
          labels: labs,
          datasets: [
            {
              label: "Completions (last 30 days)",
              data: dataArr,
              borderColor: "rgba(124,58,237,1)",
              backgroundColor: "rgba(124,58,237,0.12)",
              fill: true,
              tension: 0.25,
              pointRadius: 3,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } },
        },
      });
    } else {
      statsChart.data.labels = labs;
      statsChart.data.datasets[0].data = dataArr;
      statsChart.update();
    }
  }

  async function renderChart() {
    try {
      const d = await fetchStats();
      if (!d) return;
      // app.py returns { dates: [...], counts: [...] }
      createOrUpdateChart(d.dates || d.labels, d.counts || d.data);
    } catch (err) {
      console.error("renderChart error:", err);
    }
  }

  // ---------- AJAX mark done (with chart refresh) ----------
  document.querySelectorAll("form.ajax-mark").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = form.querySelector("button[type='submit']");
      if (btn) btn.disabled = true;

      const fd = new FormData(form);
      try {
        // use getAttribute to avoid collision with input[name="action"]
        const actionUrl = form.getAttribute("action") || "/mark";
        const res = await fetch(actionUrl, {
          method: "POST",
          body: fd,
        });

        if (!res.ok) {
          const text = await res.text();
          console.error("Mark failed", res.status, text);
          alert("Action failed");
          return;
        }

        const j = await res.json();

        // UI updates
        const habitId = j.habit_id;
        const done = j.done; // 1 or 0
        const streak = j.streak;

        const streakSpan = document.querySelector(
          `.streak[data-habit-id="${habitId}"]`
        );
        if (streakSpan && streak !== null) streakSpan.textContent = streak;

        if (btn) {
          if (done === 1) {
            btn.classList.remove("btn-custom");
            btn.classList.add("btn-outline");
            btn.textContent = "Undone";
            form.querySelector("input[name='action']").value = "undone";
          } else {
            btn.classList.remove("btn-outline");
            btn.classList.add("btn-custom");
            btn.textContent = "Mark done";
            form.querySelector("input[name='action']").value = "done";
          }
        }

        // refresh chart data after mark
        await renderChart();
      } catch (err) {
        console.error(err);
        alert("Network error");
      } finally {
        if (btn) btn.disabled = false;
      }
    });
  });

  // ---------- Delete confirmation handler ----------
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      const msg = form.dataset.confirm || "Are you sure?";
      if (!confirm(msg)) e.preventDefault();
    });
  });

  // initial chart render
  renderChart();
});
