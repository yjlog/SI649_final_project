const API_BASE = window.location.protocol === "file:" ? "http://localhost:8000" : "";
const API_URL = `${API_BASE}/api/small-world-experiment`;
const sections = ["hero", "sec-experiment", "sec-distribution"];

const svg = d3.select("#chart");
const width = 1100;
const height = 820;

svg.attr("viewBox", `0 0 ${width} ${height}`);

const g = svg.append("g");
const linkLayer = g.append("g").attr("class", "link-layer");
const pathLayer = g.append("g").attr("class", "path-layer");
const nodeLayer = g.append("g").attr("class", "node-layer");
const labelLayer = g.append("g").attr("class", "label-layer");

const margin = 80;

function scaleX(x) {
  return margin + ((x + 1) / 2) * (width - 2 * margin);
}

function scaleY(y) {
  return margin + ((y + 1) / 2) * (height - 2 * margin);
}

function pathKey(a, b) {
  return [a, b].sort().join("--");
}

function buildNav() {
  const nav = document.getElementById("section-nav");
  sections.forEach((id, i) => {
    const dot = document.createElement("button");
    dot.className = "nav-dot" + (i === 0 ? " active" : "");
    dot.setAttribute("aria-label", id);
    dot.onclick = () => document.getElementById(id).scrollIntoView({ behavior: "smooth" });
    nav.appendChild(dot);
  });
}

function updateNav(idx) {
  document.querySelectorAll(".nav-dot").forEach((d, i) => {
    d.classList.toggle("active", i === idx);
  });
}

function initHeroCanvas() {
  const canvas = document.getElementById("hero-canvas");
  const ctx = canvas.getContext("2d");
  let W, H;
  const particles = [];
  const N = 70;

  function resize() {
    W = canvas.width = canvas.parentElement.offsetWidth;
    H = canvas.height = canvas.parentElement.offsetHeight;
  }

  resize();
  window.addEventListener("resize", resize);

  for (let i = 0; i < N; i++) {
    particles.push({
      x: Math.random() * W,
      y: Math.random() * H,
      vx: (Math.random() - 0.5) * 0.4,
      vy: (Math.random() - 0.5) * 0.4,
      r: Math.random() * 2 + 1
    });
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);

    for (const p of particles) {
      p.x += p.vx;
      p.y += p.vy;
      if (p.x < 0 || p.x > W) p.vx *= -1;
      if (p.y < 0 || p.y > H) p.vy *= -1;

      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(0,240,255,0.4)";
      ctx.fill();
    }

    for (let i = 0; i < N; i++) {
      for (let j = i + 1; j < N; j++) {
        const dx = particles[i].x - particles[j].x;
        const dy = particles[i].y - particles[j].y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 140) {
          ctx.beginPath();
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.strokeStyle = `rgba(0,240,255,${0.14 * (1 - dist / 140)})`;
          ctx.lineWidth = 0.8;
          ctx.stroke();
        }
      }
    }

    requestAnimationFrame(draw);
  }

  draw();
}

function getLabelOffset(index) {
  const offsets = [
    { dx: 0, dy: 28 },
    { dx: 0, dy: -24 },
    { dx: -56, dy: 0 },
    { dx: 56, dy: 0 },
    { dx: -34, dy: 24 },
    { dx: 34, dy: -24 },
    { dx: 0, dy: 38 }
  ];
  return offsets[index % offsets.length];
}

function applyStage(stageIndex, data, elements) {
  const { nodes, links, pathLinks, labels } = elements;
  const path = data.meta.path;

  d3.selectAll(".step").classed("active", false);
  d3.select(`.step[data-step="${stageIndex}"]`).classed("active", true);

  if (stageIndex === 0) {
    links
      .classed("dimmed", false)
      .transition()
      .duration(500)
      .style("opacity", 0.75);

    pathLinks
      .transition()
      .duration(300)
      .style("opacity", 0);

    nodes
      .classed("dimmed", false)
      .classed("source", false)
      .classed("target", false)
      .classed("path-node", false)
      .transition()
      .duration(500)
      .style("opacity", 1);

    labels.classed("visible", false);
  }

  if (stageIndex === 1) {
    links
      .classed("dimmed", false)
      .transition()
      .duration(500)
      .style("opacity", 0.12);

    pathLinks
      .transition()
      .duration(300)
      .style("opacity", 0);

    nodes
      .classed("dimmed", true)
      .classed("source", d => d.is_source)
      .classed("target", d => d.is_target)
      .classed("path-node", false)
      .transition()
      .duration(500)
      .style("opacity", d => (d.is_source || d.is_target ? 1 : 0.22));

    labels.classed("visible", d => d.is_source || d.is_target);
  }

  if (stageIndex === 2) {
    const visiblePathNodes = new Set(path.slice(0, Math.max(2, path.length - 1)));

    links
      .classed("dimmed", true)
      .transition()
      .duration(500)
      .style("opacity", 0.04);

    pathLinks
      .transition()
      .duration(600)
      .style("opacity", (d, i) => (i < path.length - 2 ? 1 : 0));

    nodes
      .classed("source", d => d.is_source)
      .classed("target", false)
      .classed("path-node", d => visiblePathNodes.has(d.id) && !d.is_source)
      .classed("dimmed", d => !visiblePathNodes.has(d.id))
      .transition()
      .duration(500)
      .style("opacity", d => (visiblePathNodes.has(d.id) ? 1 : 0.12));

    labels.classed("visible", d => visiblePathNodes.has(d.id));
  }

  if (stageIndex === 3) {
    const fullPathNodes = new Set(path);

    links
      .classed("dimmed", true)
      .transition()
      .duration(500)
      .style("opacity", 0.04);

    pathLinks
      .transition()
      .duration(700)
      .style("opacity", 1);

    nodes
      .classed("source", d => d.is_source)
      .classed("target", d => d.is_target)
      .classed("path-node", d => fullPathNodes.has(d.id) && !d.is_source && !d.is_target)
      .classed("dimmed", d => !fullPathNodes.has(d.id))
      .transition()
      .duration(500)
      .style("opacity", d => (fullPathNodes.has(d.id) ? 1 : 0.1));

    labels.classed("visible", d => fullPathNodes.has(d.id));
  }
}

function setupScroll(data, elements) {
  gsap.registerPlugin(ScrollTrigger);

  const totalStages = 4;

  ScrollTrigger.create({
    trigger: "#sec-experiment",
    start: "top top",
    end: "+=300%",
    scrub: true,
    pin: ".section-inner",
    onUpdate: self => {
      const progress = self.progress;
      let stageIndex = Math.floor(progress * totalStages);

      if (stageIndex >= totalStages) stageIndex = totalStages - 1;
      applyStage(stageIndex, data, elements);
    }
  });
}

function setupGSAP() {
  gsap.registerPlugin(ScrollTrigger);

  gsap.utils.toArray(".fade-in:not(.step)").forEach(el => {
    gsap.to(el, {
      opacity: 1,
      y: 0,
      duration: 0.8,
      ease: "power2.out",
      scrollTrigger: {
        trigger: el,
        start: "top 85%",
        toggleActions: "play none none none"
      }
    });
  });

  sections.forEach((id, idx) => {
    ScrollTrigger.create({
      trigger: `#${id}`,
      start: "top center",
      end: "bottom center",
      onEnter: () => updateNav(idx),
      onEnterBack: () => updateNav(idx)
    });
  });

  gsap.to("#hero .hero-content", {
    opacity: 1,
    y: 0,
    duration: 1.2,
    ease: "power3.out",
    delay: 0.4
  });
}

function renderLegend() {
  const legendSvg = d3
    .select("#legend-box")
    .append("svg")
    .attr("viewBox", "0 0 260 150")
    .style("width", "260px")
    .style("height", "150px");

  const legend = legendSvg.append("g")
    .attr("class", "legend")
    .attr("transform", "translate(14,24)");

  const legendItems = [
    { label: "Source", colorClass: "source" },
    { label: "Target", colorClass: "target" },
    { label: "Message Chain", colorClass: "path-node" }
  ];

  legendItems.forEach((item, i) => {
    const row = legend.append("g").attr("transform", `translate(0, ${i * 42})`);

    row.append("circle")
      .attr("class", `node ${item.colorClass}`)
      .attr("cx", 0)
      .attr("cy", 0)
      .attr("r", 10);

    row.append("text")
      .attr("x", 22)
      .attr("y", 0)
      .text(item.label);
  });
}

async function init() {
  buildNav();
  initHeroCanvas();
  setupGSAP();
  renderDistanceChart();

  let data;
  try {
    const response = await fetch(API_URL);
    data = await response.json();
  } catch (e) {
    document.getElementById("loading-screen").innerHTML =
      '<p style="color:#ff4757;font-size:16px;">Cannot connect to server.<br>Run: python main_merged.py<br>(port 8000)</p>';
    return;
  }

  const nodes = data.nodes.map(d => ({
    ...d,
    xScaled: scaleX(d.x),
    yScaled: scaleY(d.y)
  }));

  const nodeMap = new Map(nodes.map(d => [d.id, d]));
  const pathSet = new Set(data.meta.path);
  const pathIndexMap = new Map();
  data.meta.path.forEach((id, i) => pathIndexMap.set(id, i));

  const links = data.links.map(d => ({
    ...d,
    x1: nodeMap.get(d.source).xScaled,
    y1: nodeMap.get(d.source).yScaled,
    x2: nodeMap.get(d.target).xScaled,
    y2: nodeMap.get(d.target).yScaled,
    key: pathKey(d.source, d.target)
  }));

  const pathLinksData = data.links
    .filter(d => d.is_path)
    .map(d => ({
      ...d,
      x1: nodeMap.get(d.source).xScaled,
      y1: nodeMap.get(d.source).yScaled,
      x2: nodeMap.get(d.target).xScaled,
      y2: nodeMap.get(d.target).yScaled,
      key: pathKey(d.source, d.target)
    }));

  linkLayer
    .selectAll("line.link")
    .data(links)
    .join("line")
    .attr("class", "link")
    .attr("x1", d => d.x1)
    .attr("y1", d => d.y1)
    .attr("x2", d => d.x2)
    .attr("y2", d => d.y2);

  const pathLinks = pathLayer
    .selectAll("line.path-link")
    .data(pathLinksData)
    .join("line")
    .attr("class", "link path-link")
    .attr("x1", d => d.x1)
    .attr("y1", d => d.y1)
    .attr("x2", d => d.x2)
    .attr("y2", d => d.y2);

  const nodeSelection = nodeLayer
    .selectAll("circle.node")
    .data(nodes)
    .join("circle")
    .attr("class", "node")
    .attr("cx", d => d.xScaled)
    .attr("cy", d => d.yScaled)
    .attr("r", d => (d.is_source || d.is_target ? 14 : 10));

  const labels = labelLayer
    .selectAll("text.node-label")
    .data(nodes.filter(d => pathSet.has(d.id)))
    .join("text")
    .attr("class", "node-label")
    .attr("x", d => {
      const idx = pathIndexMap.get(d.id);
      const { dx } = getLabelOffset(idx);
      return d.xScaled + dx;
    })
    .attr("y", d => {
      const idx = pathIndexMap.get(d.id);
      const { dy } = getLabelOffset(idx);
      return d.yScaled + dy;
    })
    .text(d => d.label);

  renderLegend();

  const elements = {
    nodes: nodeSelection,
    links: linkLayer.selectAll("line.link"),
    pathLinks,
    labels
  };

  applyStage(0, data, elements);
  setupScroll(data, elements);

  gsap.to("#loading-screen", {
    opacity: 0,
    duration: 0.6,
    onComplete: () => {
      document.getElementById("loading-screen").style.display = "none";
    }
  });
}

function renderDistanceChart() {
  const data = [
    { degree: "1", value: 114 },
    { degree: "2", value: 9257 },
    { degree: "3", value: 40525 },
    { degree: "4", value: 3512 },
    { degree: "5", value: 112 },
    { degree: "6", value: 7 },
    { degree: "Not connected", value: 669 }
  ];

  const svg = d3.select("#distance-chart");
  svg.selectAll("*").remove();

  const width = 1200;
  const height = 700;
  const margin = { top: 70, right: 40, bottom: 100, left: 90 };

  svg.attr("viewBox", `0 0 ${width} ${height}`);

  const chartW = width - margin.left - margin.right;
  const chartH = height - margin.top - margin.bottom;

  const g = svg.append("g")
    .attr("transform", `translate(${margin.left},${margin.top})`);

  const x = d3.scaleBand()
    .domain(data.map(d => d.degree))
    .range([0, chartW])
    .padding(0.22);

  const y = d3.scaleLinear()
    .domain([0, d3.max(data, d => d.value) * 1.08])
    .nice()
    .range([chartH, 0]);

  g.append("g")
    .attr("class", "grid")
    .call(d3.axisLeft(y).tickSize(-chartW).tickFormat(""));

  const bars = g.selectAll(".bar")
    .data(data)
    .join("rect")
    .attr("class", d => d.degree === "Not connected" ? "bar not-connected" : "bar")
    .attr("x", d => x(d.degree))
    .attr("width", x.bandwidth())
    .attr("y", chartH)
    .attr("height", 0);

  bars.transition()
    .duration(1000)
    .delay((d, i) => i * 90)
    .attr("y", d => y(d.value))
    .attr("height", d => chartH - y(d.value));

  g.append("g")
    .attr("class", "axis")
    .attr("transform", `translate(0,${chartH})`)
    .call(d3.axisBottom(x));

  g.append("g")
    .attr("class", "axis")
    .call(d3.axisLeft(y).ticks(6).tickFormat(d3.format(",")));

  g.selectAll(".bar-label")
    .data(data)
    .join("text")
    .attr("class", "bar-label")
    .attr("x", d => x(d.degree) + x.bandwidth() / 2)
    .attr("y", d => y(d.value) - 12)
    .style("opacity", 0)
    .text(d => d.value.toLocaleString())
    .transition()
    .duration(800)
    .delay((d, i) => 400 + i * 90)
    .style("opacity", 1);

  svg.append("text")
    .attr("class", "chart-title")
    .attr("x", width / 2)
    .attr("y", 34)
    .text("Distribution of Actor Distances from Elon Musk");

  svg.append("text")
    .attr("class", "axis-label")
    .attr("x", width / 2)
    .attr("y", height - 20)
    .text("Degrees of Separation from Elon Musk");

  svg.append("text")
    .attr("class", "axis-label")
    .attr("transform", `translate(24, ${height / 2}) rotate(-90)`)
    .text("Number of Actors");
}



init();
