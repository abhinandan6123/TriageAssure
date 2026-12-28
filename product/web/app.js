const $ = (selector) => document.querySelector(selector);
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));

let evidenceItems = [];

async function getJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response.json();
}
function sizeLabel(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
function renderEvidence() {
  const q = ($("#evidenceSearch")?.value || "").trim().toLowerCase();
  const filtered = evidenceItems.filter(x => `${x.name} ${x.path} ${x.category}`.toLowerCase().includes(q));
  $("#evidenceCount").textContent = `${filtered.length} / ${evidenceItems.length} files`;
  $("#fileGrid").innerHTML = filtered.map(x => `
    <article class="file">
      <div class="filetop"><div class="fileicon">${x.category === "figures" ? "▧" : "▤"}</div><span class="filetype">${esc(x.extension)}</span></div>
      <b>${esc(x.name)}</b>
      <small>${esc(x.category)} · ${esc(x.path)} · ${sizeLabel(x.size_bytes)}</small>
      <a class="filelink" href="${esc(x.download_url)}" target="_blank" rel="noopener">Open / download ↗</a>
    </article>`).join("") || '<p class="empty">No files match this search.</p>';
}
async function load() {
  try {
    const [overview, exp, data] = await Promise.all([
      getJSON("/api/overview"), getJSON("/api/experiments"), getJSON("/api/metrics")
    ]);
    $("#apiStatus").textContent = "Healthy";
    $("#connectionLabel").textContent = "API CONNECTED";
    $("#metricCount").textContent = overview.metric_files;
    $("#evidenceCountTop").textContent = overview.evidence_files;
    $("#experimentRows").innerHTML = exp.experiments.map(item => {
      const files = item.evidence_files || [];
      const links = files.length
        ? `<div class="evidence-links">${files.slice(0,3).map(f => `<a href="${esc(f.download_url)}" target="_blank" rel="noopener">${esc(f.name)}</a>`).join("")}${files.length > 3 ? `<span>+${files.length-3} more in Evidence library</span>` : ""}</div>`
        : '<span class="muted">No standalone file indexed</span>';
      return `<tr><td>${esc(item.group)}</td><td><span class="tag">${esc(item.stage)}</span></td><td>${links}</td><td><span class="tag complete">${esc(item.status)}</span></td></tr>`;
    }).join("");
    const archiveCards = (data.submitted_archives || []).map(a => `
      <article class="archive"><div class="fileicon">▣</div><div class="archiveinfo"><b>${esc(a.name)}</b><small>${sizeLabel(a.size_bytes)} · Original submitted ZIP</small></div><a href="${esc(a.download_url)}">Download ZIP ↗</a></article>`).join("");
    $("#archiveGrid").innerHTML = archiveCards || '<p class="empty">No submitted archives found.</p>';
    evidenceItems = [
      ...(data.artifacts || []), ...(data.submitted_outputs || []), ...(data.figures || [])
    ].map(x => ({...x, extension: x.name.split(".").slice(-2).join(".").toUpperCase()}));
    renderEvidence();
  } catch (error) {
    $("#apiStatus").textContent = "Offline";
    $("#connectionLabel").textContent = "API UNAVAILABLE";
    $("#experimentRows").innerHTML = '<tr><td colspan="4">The API could not be reached. Check the service logs and refresh.</td></tr>';
    console.error("TriageAssure dashboard load failed:", error);
  }
}
$("#refresh").addEventListener("click", load);
$("#evidenceSearch").addEventListener("input", renderEvidence);
load();
