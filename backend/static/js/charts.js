(function () {
  const node = document.getElementById("series-data");
  const canvas = document.getElementById("activityChart");
  if (!node || !canvas || !window.Chart) return;
  const series = JSON.parse(node.textContent);
  if (!series.labels || !series.labels.length) return;
  const styles = getComputedStyle(document.documentElement);
  new Chart(canvas, {
    type: series.labels[0] && series.labels[0].includes("/") ? "line" : "bar",
    data: {
      labels: series.labels,
      datasets: [{
        label: "Activité",
        data: series.values,
        borderColor: "#4f46e5",
        backgroundColor: "rgba(124, 58, 237, .25)",
        tension: 0.3,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: styles.getPropertyValue("--muted") } },
        y: { beginAtZero: true, ticks: { precision: 0, color: styles.getPropertyValue("--muted") } },
      },
    },
  });
})();
