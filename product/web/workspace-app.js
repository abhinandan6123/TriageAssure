const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];

let incidents = [];
let agentRuns = 0;
let currentId = null;
let latestAgentResults = {};
let latestRunIncident = null;

async function api(path, opts = {}) {
    const r = await fetch('/api/workspace' + path, {
        headers: { 'Content-Type': 'application/json' },
        ...opts
    });

    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || 'Request failed');
    return d;
}

function esc(s = '') {
    return String(s).replace(/[&<>"']/g, c => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    }[c]));
}

const agentProfiles = {
    alert: {
        name: 'Alert Analyst',
        icon: '◎',
        category: 'DETERMINISTIC SPECIALIST',
        purpose: 'Classifies incoming alerts and establishes an initial triage assessment.',
        analyzes: [
            'Alert title and description',
            'Severity and source information',
            'Host or asset context',
            'Available alert indicators',
            'Initial triage signals and risk heuristics'
        ],
        limitations: [
            'A heuristic risk score is not a calibrated probability.',
            'Classification depends on the information supplied with the incident.',
            'It does not independently verify endpoint telemetry.'
        ]
    },
    evidence: {
        name: 'Evidence Investigator',
        icon: '⌘',
        category: 'DETERMINISTIC SPECIALIST',
        purpose: 'Examines the supplied evidence and identifies missing context and provenance gaps.',
        analyzes: [
            'Supplied indicators and evidence fields',
            'Source metadata',
            'Evidence completeness',
            'Provenance and verification gaps',
            'Supporting and missing information'
        ],
        limitations: [
            'It cannot retrieve telemetry that was not supplied.',
            'An indicator is not independently verified merely because it is present.',
            'External threat intelligence is not automatically available.'
        ]
    },
    rcc: {
        name: 'RCC / AP-RDC Specialist',
        icon: '∿',
        category: 'RESEARCH FRAMEWORK',
        purpose: 'Connects the investigation workflow with the RCC / AP-RDC research framework.',
        analyzes: [
            'Evidence relationships and redundancy',
            'Independent corroboration considerations',
            'Research framework availability',
            'Model and calibration artifact readiness',
            'Certification eligibility and guardrails'
        ],
        limitations: [
            'Certification requires a compatible validated fitted model and calibration artifacts.',
            'A missing artifact must not be represented as a successful certificate.',
            'Research integration does not establish production validation.'
        ]
    },
    challenger: {
        name: 'Challenger Agent',
        icon: '◇',
        category: 'DETERMINISTIC SPECIALIST',
        purpose: 'Challenges premature conclusions and examines weaknesses in the available evidence.',
        analyzes: [
            'Evidence redundancy',
            'Contradictory or incomplete observations',
            'Unsupported conclusions',
            'Alternative explanations',
            'Confidence and uncertainty gaps'
        ],
        limitations: [
            'It can challenge the evidence provided, not evidence it cannot access.',
            'A challenge is an analytical finding, not a verified incident fact.',
            'It does not independently establish malicious activity.'
        ]
    },
    llm: {
        name: 'LLM Investigation Assistant',
        icon: '✳',
        category: 'OPTIONAL LANGUAGE MODEL',
        purpose: 'Produces an additional natural-language investigation summary using the configured LLM provider.',
        analyzes: [
            'Incident information supplied to the workflow',
            'Available specialist findings',
            'Supporting and missing evidence',
            'Investigation uncertainty',
            'Potential next investigative steps'
        ],
        limitations: [
            'This component is optional and depends on provider configuration.',
            'Generated content can be incorrect and requires analyst review.',
            'It does not replace verified telemetry or threat intelligence.',
            'Do not submit sensitive production data without reviewing provider privacy requirements.'
        ]
    },
    response: {
        name: 'Response Planner',
        icon: '⛨',
        category: 'DETERMINISTIC SPECIALIST',
        purpose: 'Suggests safe next steps for an analyst based on the investigation findings.',
        analyzes: [
            'Current incident assessment',
            'Available evidence and uncertainty',
            'Investigation recommendation',
            'Potential escalation requirements',
            'Human-review requirements'
        ],
        limitations: [
            'Recommendations are proposals only.',
            'No containment, blocking or remediation action is executed.',
            'Human approval and separate operational controls remain necessary.'
        ]
    }
};

function show(view) {
    $$('.view').forEach(x => x.classList.add('hidden'));
    $('#view-' + view).classList.remove('hidden');

    $$('.nav').forEach(x =>
        x.classList.toggle('active', x.dataset.view === view)
    );

    $('#pageTitle').textContent = ({
        overview: 'Command Center',
        incidents: 'Incidents',
        agents: 'AI Agent Control Room',
        audit: 'Audit Trail'
    })[view];
}

$$('.nav').forEach(b => {
    b.onclick = () => {
        show(b.dataset.view);
        if (b.dataset.view === 'audit') loadAudit();
    };
});

$$('[data-goto]').forEach(b => {
    b.onclick = () => show(b.dataset.goto);
});

function card(x) {
    return `
    <div class="incident" data-id="${esc(x.id)}" role="button" tabindex="0">
        <div class="severity ${esc(x.severity)}"></div>
        <div class="incident-main">
            <b>${esc(x.title)}</b>
            <small>${esc(x.id)} · ${esc(x.source)} · ${esc(x.host || 'unknown')}</small>
        </div>
        <span class="tag">${esc(x.status)}</span>
        <div class="incident-meta">
            ${esc(x.severity)}<br>
            ${new Date(x.created_at).toLocaleString()}
        </div>
    </div>`;
}

function bindCards() {
    $$('.incident[data-id]').forEach(el => {
        el.onclick = () => openDetail(el.dataset.id);
        el.onkeydown = e => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                openDetail(el.dataset.id);
            }
        };
    });
}

async function refresh() {
    try {
        incidents = (await api('/incidents')).incidents || [];

        $('#openCount').textContent =
            incidents.filter(x => x.status === 'open').length;

        $('#highCount').textContent =
            incidents.filter(x => ['critical', 'high'].includes(x.severity)).length;

        $('#agentCount').textContent = agentRuns;

        $('#recentList').innerHTML =
            incidents.slice(0, 5).map(card).join('') ||
            '<div class="empty">No alerts yet. Create a synthetic alert to start an investigation.</div>';

        $('#allList').innerHTML =
            incidents.map(card).join('') ||
            '<div class="empty">No incidents have been created.</div>';

        $('#agentIncident').innerHTML =
            incidents.map(x =>
                `<option value="${esc(x.id)}">${esc(x.id)} — ${esc(x.title)}</option>`
            ).join('');

        bindCards();
    } catch (e) {
        console.error(e);
    }
}

async function init() {
    try {
        const s = await api('/status');

        $('#llmState').textContent =
            s.llm_configured ? 'LLM configured' : 'LLM not configured';

        $('#llmMetric').textContent =
            s.llm_configured ? 'Configured' : 'Optional';

        const r = await api('/research-engine');

        $('#rccState').textContent =
            r.available
                ? 'RCC/AP-RDC model loaded'
                : 'RCC/AP-RDC model unavailable';

        $('#rccState').title =
            r.available
                ? (r.model?.model_version || '')
                : (r.reason || 'No validated model artifact');

    } catch (e) {
        $('#llmState').textContent = 'API unavailable';
        $('#rccState').textContent = 'Research engine unavailable';
    }

    await refresh();
}

function openCreate() {
    $('#modal').classList.remove('hidden');
}

function closeCreate() {
    $('#modal').classList.add('hidden');
}

$('#newAlert').onclick = $('#newAlert2').onclick = openCreate;
$('#closeModal').onclick = $('#cancelModal').onclick = closeCreate;

$('#alertForm').onsubmit = async e => {
    e.preventDefault();

    const f = new FormData(e.target);
    const data = Object.fromEntries(f.entries());

    data.indicators = (data.indicators || '')
        .split(',')
        .map(x => x.trim())
        .filter(Boolean);

    try {
        const r = await api('/incidents', {
            method: 'POST',
            body: JSON.stringify(data)
        });

        await api(`/incidents/${r.incident_id}/analyze`, {
            method: 'POST'
        });

        closeCreate();
        e.target.reset();
        await refresh();
        openDetail(r.incident_id);

    } catch (err) {
        alert(err.message);
    }
};

async function openDetail(id) {
    currentId = id;

    try {
        const x = await api('/incidents/' + id);
        const a = x.analysis || null;

        $('#detailTitle').textContent = x.title;

        $('#detailBody').innerHTML = `
        <div class="detail-grid">
            <div class="detail-box">
                <small>Incident ID</small>
                <p>${esc(x.id)}</p>
            </div>
            <div class="detail-box">
                <small>Severity / Status</small>
                <p>${esc(x.severity)} / ${esc(x.status)}</p>
            </div>
            <div class="detail-box">
                <small>Source / Host</small>
                <p>${esc(x.source)} / ${esc(x.host)}</p>
            </div>
            <div class="detail-box">
                <small>Indicators</small>
                <p>${esc((x.indicators || []).join(', ') || 'None supplied')}</p>
            </div>
            <div class="detail-box full-width">
                <small>Description</small>
                <p>${esc(x.description)}</p>
            </div>
        </div>

        <h3 class="detail-heading">Triage assessment</h3>

        ${a ? `
        <div class="detail-grid">
            <div class="detail-box">
                <small>Demo risk score</small>
                <p>${esc(a.risk_score)} · ${esc(a.risk_band)}</p>
            </div>
            <div class="detail-box">
                <small>Recommendation</small>
                <p>${esc((a.recommendation || '').replaceAll('_', ' '))}</p>
            </div>
            <div class="detail-box full-width">
                <small>Signals</small>
                <p>${esc((a.signals || []).join(', ') || 'No vocabulary match')}</p>
            </div>
            <div class="detail-box full-width">
                <small>Limitations</small>
                <p>${(a.uncertainty || []).map(esc).join('<br>')}</p>
            </div>
        </div>` : '<p class="muted">Analysis not run.</p>'}

        <div class="decision-row">
            <button class="ghost" id="reanalyze">Run analysis</button>
            <button class="ghost" id="gotoAgents">Run AI agents</button>
            <button class="ghost" id="auditIncident">View audit</button>
        </div>

        <h3 class="detail-heading">Record analyst decision</h3>

        <div class="form-row">
            <select id="decisionSelect">
                <option value="continue_investigation">Continue investigation</option>
                <option value="escalate">Escalate</option>
                <option value="dismiss_candidate">Dismiss candidate (requires separate policy review)</option>
            </select>
            <input id="decisionWhy" placeholder="Rationale required">
        </div>

        <button class="primary decision-save" id="saveDecision">Save decision</button>
        <p class="muted safety-note">
            No containment or response action can be executed from this workspace.
        </p>`;

        $('#detailModal').classList.remove('hidden');

        $('#reanalyze').onclick = async () => {
            await api(`/incidents/${id}/analyze`, { method: 'POST' });
            await openDetail(id);
            await refresh();
        };

        $('#gotoAgents').onclick = () => {
            $('#detailModal').classList.add('hidden');
            show('agents');
            $('#agentIncident').value = id;
        };

        $('#auditIncident').onclick = async () => {
            const d = await api(`/incidents/${id}/audit`);
            $('#detailBody').insertAdjacentHTML(
                'beforeend',
                '<h3 class="detail-heading">Incident audit</h3>' +
                d.events.map(auditCard).join('')
            );
        };

        $('#saveDecision').onclick = async () => {
            try {
                await api(`/incidents/${id}/decision`, {
                    method: 'POST',
                    body: JSON.stringify({
                        decision: $('#decisionSelect').value,
                        rationale: $('#decisionWhy').value
                    })
                });

                alert('Analyst decision recorded');
                await refresh();

            } catch (e) {
                alert(e.message);
            }
        };

    } catch (e) {
        alert(e.message);
    }
}

$('#closeDetail').onclick = () =>
    $('#detailModal').classList.add('hidden');

function auditCard(e) {
    return `
    <div class="audit-item">
        <b>${esc(e.event_type)} · ${esc(e.actor)}</b>
        <p>${esc(e.created_at)}\n${esc(e.detail)}</p>
    </div>`;
}

function agentStatus(agentKey) {
    const p = agentProfiles[agentKey];

    if (agentKey === 'llm') {
        const result = latestAgentResults[p.name];
        if (!result) return 'Not run in this session';
        return result.status || 'Output available';
    }

    const result = latestAgentResults[p.name];
    return result ? (result.status || 'Completed') : 'Not run in this session';
}

function openAgent(agentKey) {
    const p = agentProfiles[agentKey];
    if (!p) return;

    const result = latestAgentResults[p.name];
    const output = result
        ? (result.finding || 'The latest run did not return a finding.')
        : 'No agent output is available in this browser session yet. Run the coordinated investigation workflow to populate this section.';

    const status = agentStatus(agentKey);

    $('#agentModalTitle').textContent = p.name;

    $('#agentModalBody').innerHTML = `
        <div class="agent-profile-banner agent-${agentKey}">
            <div class="profile-icon">${p.icon}</div>
            <div>
                <span class="profile-category">${esc(p.category)}</span>
                <h3>${esc(p.name)}</h3>
                <p>${esc(p.purpose)}</p>
            </div>
        </div>

        <div class="profile-status-row">
            <span class="profile-status-label">Latest status</span>
            <span class="profile-status">${esc(status)}</span>
            <span class="profile-status-note">
                ${latestRunIncident
                    ? 'Incident: ' + esc(latestRunIncident)
                    : 'No completed run in this session'}
            </span>
        </div>

        <div class="profile-columns">
            <div class="profile-section">
                <h4>What this component analyses</h4>
                <ul>${p.analyzes.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
            </div>

            <div class="profile-section">
                <h4>Guardrails and limitations</h4>
                <ul>${p.limitations.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
            </div>
        </div>

        <div class="profile-output">
            <div class="profile-output-heading">
                <h4>Latest investigation output</h4>
                <span>${result ? 'LATEST SESSION RESULT' : 'AWAITING RUN'}</span>
            </div>
            <p>${esc(output)}</p>
        </div>

        <div class="profile-actions">
            <button class="primary" id="agentGoToRun">Open agent control room</button>
            <button class="ghost" id="agentCloseBottom">Close</button>
        </div>
    `;

    $('#agentModal').classList.remove('hidden');

    $('#agentGoToRun').onclick = () => {
        $('#agentModal').classList.add('hidden');
        $('#detailModal').classList.add('hidden');
        show('agents');

        if (latestRunIncident) {
            $('#agentIncident').value = latestRunIncident;
        }
    };

    $('#agentCloseBottom').onclick = () =>
        $('#agentModal').classList.add('hidden');
}

$$('[data-agent]').forEach(el => {
    el.addEventListener('click', () => openAgent(el.dataset.agent));
});

$('#closeAgentModal').onclick = () =>
    $('#agentModal').classList.add('hidden');

['modal', 'detailModal', 'agentModal'].forEach(id => {
    const el = document.getElementById(id);

    el.addEventListener('click', e => {
        if (e.target === el) el.classList.add('hidden');
    });
});

document.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
        $('#modal').classList.add('hidden');
        $('#detailModal').classList.add('hidden');
        $('#agentModal').classList.add('hidden');
    }
});

$('#runAgents').onclick = async () => {
    const id = $('#agentIncident').value;

    if (!id) {
        alert('Create/select an incident first');
        return;
    }

    $('#runAgents').disabled = true;
    $('#agentOutput').textContent = 'Investigation workflow running…';

    try {
        const r = await api(`/incidents/${id}/agents/run`, {
            method: 'POST',
            body: JSON.stringify({
                use_llm: $('#useLLM').checked,
                question: $('#agentQuestion').value
            })
        });

        agentRuns++;
        latestRunIncident = id;
        latestAgentResults = {};

        (r.agents || []).forEach(a => {
            latestAgentResults[a.agent] = a;
        });

        $('#agentOutput').innerHTML =
            (r.agents || []).map(a => `
                <div class="agent-result">
                    <b>${esc(a.agent)} · ${esc(a.status)}</b>
                    <p class="muted">${esc(a.finding)}</p>
                </div>
            `).join('') +
            `<p class="muted">${esc(r.note || '')}</p>`;

        await refresh();

    } catch (e) {
        $('#agentOutput').textContent = e.message;

    } finally {
        $('#runAgents').disabled = false;
    }
};

async function loadAudit() {
    try {
        const d = await api('/audit');

        $('#auditList').innerHTML =
            (d.events || []).map(auditCard).join('') ||
            '<div class="empty">No audit events recorded.</div>';

    } catch (e) {
        $('#auditList').innerHTML =
            `<div class="empty">${esc(e.message)}</div>`;
    }
}

$('#refreshAudit').onclick = loadAudit;

init();
