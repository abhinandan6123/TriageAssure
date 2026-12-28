const $ = (selector) => document.querySelector(selector);
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));

async function getJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Request failed: ${url} (${response.status})`);
  return response.json();
}

async function load() {
  try {
    const [overview, experiments, metrics] = await Promise.all([
      getJSON("/api/overview"),
      getJSON("/api/experiments"),
      getJSON("/api/metrics")
    ]);
    $("#apiStatus").textContent = "Healthy";
    $("#connectionLabel").textContent = "API CONNECTED";
    $("#metricCount").textContent = overview.metric_files;

    $("#experimentRows").innerHTML = experiments.experiments.map((item) => {
      const evidence = item.evidence_files?.length ? esc(item.evidence_files.join(", ")) : "—";
      return `<tr><td>${esc(item.group)}</td><td><span class="tag">${esc(item.stage)}</span></td><td>${evidence}</td><td><span class="tag complete">${esc(item.status)}</span></td></tr>`;
    }).join("");

    const metricCards = metrics.available.slice(0, 16).map((filename) => `
      <div class="file"><div class="fileicon">▤</div><b>${esc(filename)}</b>
      <small>Research metric · <a href="/api/metric-file/${encodeURIComponent(filename)}">Open file</a></small></div>`);
    const archiveCards = (metrics.submitted_archives || []).map((filename) => `
      <div class="file"><div class="fileicon">▣</div><b>${esc(filename)}</b>
      <small>Submitted experiment evidence archive</small></div>`);
    $("#fileGrid").innerHTML = [...metricCards, ...archiveCards].join("") ||
      '<p class="empty">No result artifacts are available in this deployment.</p>';
  } catch (error) {
    $("#apiStatus").textContent = "Offline";
    $("#connectionLabel").textContent = "API UNAVAILABLE";
    $("#experimentRows").innerHTML = '<tr><td colspan="4">The API could not be reached. Refresh or check the service logs.</td></tr>';
    console.error("TriageAssure dashboard load failed:", error);
  }
}
$("#refresh").addEventListener("click", load);
load();
