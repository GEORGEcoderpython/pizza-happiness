(() => {
  const data = JSON.parse(document.getElementById("analytics-data").textContent);
  const trend = document.getElementById("orders-chart");
  const ranking = document.getElementById("pizza-chart");
  if (!window.Chart) return;

  Chart.defaults.font.family = 'Manrope, "Segoe UI", sans-serif';
  Chart.defaults.color = "#526057";
  const animation = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const options = { responsive: true, maintainAspectRatio: false, animation, locale: "ru-RU" };
  const legend = { display: false };
  const grid = { color: "#e9e1d3" };
  if (trend) {
    new Chart(trend, {
      type: "bar",
      data: {
        labels: data.dates,
        datasets: [
          { type: "line", label: "Оформлено", data: data.placed, order: 0, borderColor: "#943d2c",
            backgroundColor: "#943d2c", borderWidth: 2, pointRadius: data.dates.length > 30 ? 0 : 2.5, tension: 0.25 },
          { label: "Выдано", data: data.issued, order: 1, backgroundColor: "#7e9f88", borderRadius: 4, maxBarThickness: 26 },
        ],
      },
      options: {
        ...options,
        interaction: { mode: "index", intersect: false },
        plugins: { legend },
        scales: {
          x: { grid: { display: false }, ticks: { maxTicksLimit: 10, maxRotation: 0 } },
          y: { beginAtZero: true, grid, ticks: { precision: 0 } },
        },
      },
    });
  }
  if (ranking) {
    new Chart(ranking, {
      type: "bar",
      data: {
        labels: data.pizzas,
        datasets: [{
          label: "Пицц выдано", data: data.quantities,
          backgroundColor: ["#943d2c", "#456952", "#62836c", "#7e9f88", "#9eb5a3"],
          borderRadius: 5, maxBarThickness: 24,
        }],
      },
      options: {
        ...options,
        indexAxis: "y",
        plugins: { legend },
        scales: {
          x: { beginAtZero: true, grid, ticks: { precision: 0, maxTicksLimit: 6 } },
          y: { grid: { display: false }, ticks: {
            callback(value) {
              const label = this.getLabelForValue(value);
              return label.length > 22 ? label.slice(0, 21) + "…" : label;
            },
          } },
        },
      },
    });
  }
})();
