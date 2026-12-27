const data = JSON.parse(document.querySelector("#chart-data").textContent);

function drawCharts() {
  const palette = document.documentElement.classList.contains("dark") ? ["#D7A57B","#AA896A","#EFE0CC","#C4AC8D","#977559","#D3BD9A","#AF9E8B","#E4C3A4"] : ["#855A3A","#C08457","#A47551","#CCAE8F","#766456","#B8A18B","#D9BF9F","#9D8772"];
  const ink = getComputedStyle(document.documentElement).getPropertyValue("--muted");
  document.querySelectorAll("canvas[data-index]").forEach(canvas => {
    Chart.getChart(canvas)?.destroy();
    const [title, type, counts] = data[canvas.dataset.index];
    new Chart(canvas, {
      type,
      data: {labels:Object.keys(counts),datasets:[{label:title,data:Object.values(counts),backgroundColor:type==="line"?palette[0]:palette,borderColor:type==="line"?palette[0]:"transparent",borderRadius:4,tension:0.2}]},
      options: {responsive:true,maintainAspectRatio:false,color:ink,plugins:{legend:{display:type==="doughnut",position:"bottom"}},
        scales:type==="doughnut"?{}:{x:{ticks:{color:ink}},y:{beginAtZero:true,ticks:{precision:0,color:ink}}}}
    });
  });
}
drawCharts();
window.addEventListener("themechange", drawCharts);



