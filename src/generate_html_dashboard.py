import json
from pathlib import Path

from unified_intelligence import build_unified_intelligence
from design_readiness import build_readiness
from rule_loader import load_rules

ROOT = Path(__file__).resolve().parent.parent

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VLSI Physical Design Intelligence</title>

<style>
:root {
    --bg: #080f1c;
    --panel: #111c2e;
    --border: #26364d;
    --text: #e5edf7;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --green: #34d399;
    --red: #f87171;
    --orange: #fb923c;
}

* { box-sizing: border-box; }

body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont,
                 "Segoe UI", sans-serif;
    line-height: 1.5;
}

header {
    padding: 36px 5%;
    border-bottom: 1px solid var(--border);
    background: linear-gradient(120deg,#111c2e,#080f1c);
}

h1 { font-size: clamp(25px,4vw,38px); margin: 8px 0; }
h2 { font-size: 20px; margin: 0 0 18px; }
p { color: var(--muted); }

.eyebrow {
    color: var(--accent);
    font-size: 12px;
    letter-spacing: 3px;
    font-weight: bold;
}

main {
    max-width: 1600px;
    margin: auto;
    padding: 25px 5%;
}

.notice {
    padding: 14px;
    border: 1px solid #665322;
    background: #292313;
    color: #fde68a;
    border-radius: 8px;
    font-size: 13px;
    margin-bottom: 24px;
}

.toolbar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 24px;
}

select, input {
    background: var(--panel);
    color: var(--text);
    border: 1px solid var(--border);
    padding: 10px 14px;
    border-radius: 6px;
    font-size: 14px;
}

.grid {
    display: grid;
    grid-template-columns: repeat(auto-fit,minmax(190px,1fr));
    gap: 15px;
    margin-bottom: 22px;
}

.two-col {
    display: grid;
    grid-template-columns: repeat(auto-fit,minmax(300px,1fr));
    gap: 18px;
    margin-bottom: 22px;
}

.panel, .kpi {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 22px;
}

.panel { margin-bottom: 22px; }
.two-col .panel { margin-bottom: 0; }

.kpi-label {
    color: var(--muted);
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 1px;
}

.kpi-value {
    font-size: 30px;
    font-weight: 700;
    margin-top: 8px;
}

.kpi-note { color: var(--muted); font-size: 12px; }

.PASS, .MET, .P2 { color: var(--green); }
.CRITICAL, .P0, .VIOLATED { color: var(--red); }
.HIGH, .P1 { color: var(--orange); }
.INFO { color: var(--accent); }

.table-wrap { overflow-x: auto; }

table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}

th, td {
    padding: 12px;
    text-align: left;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
}

th {
    color: var(--muted);
    background: #0d1727;
    white-space: nowrap;
}

tr:hover td { background: #16243a; }

.bar-track {
    background: #26364d;
    border-radius: 4px;
    height: 12px;
    overflow: hidden;
}

.bar-fill {
    height: 100%;
    border-radius: 4px;
}

.bar-label {
    display: flex;
    justify-content: space-between;
    margin: 15px 0 6px;
    font-size: 13px;
}

.filters {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 18px;
}

details summary {
    cursor: pointer;
    color: var(--accent);
}

details p {
    color: var(--text);
    font-size: 12px;
    white-space: pre-wrap;
}

footer {
    padding: 30px 5%;
    border-top: 1px solid var(--border);
    color: var(--muted);
    font-size: 12px;
}

@media(max-width:600px) {
    main { padding: 18px 3%; }
    .panel { padding: 14px; }
    .kpi-value { font-size: 25px; }
}
</style>
</head>

<body>

<header>
<div class="eyebrow">SEMICONDUCTOR ENGINEERING PORTFOLIO</div>
<h1>Physical Design Intelligence</h1>
<p>Multi-run engineering analytics and optimization planning</p>
</header>

<main>

<div class="notice">
SYNTHETIC DEMONSTRATION — Illustrative engineering rules.
No proprietary design data, actual LLM inference,
independent signoff or tapeout approval.
</div>

<div class="toolbar">
<label for="runSelect">Select design run:</label>
<select id="runSelect"></select>
<span id="readiness"></span>
</div>

<div class="grid" id="kpis"></div>

<div class="two-col">
<section class="panel">
<h2>Engineering Severity</h2>
<div id="severityChart"></div>
</section>

<section class="panel">
<h2>Power Distribution</h2>
<div id="powerChart"></div>
</section>
</div>

<section class="panel">
<h2>Multi-Run Design Comparison</h2>
<div class="table-wrap" id="comparison"></div>
</section>

<div class="two-col">
<section class="panel">
<h2>Placement Density Comparison</h2>
<div id="densityChart"></div>
</section>

<section class="panel">
<h2>Total Power Comparison</h2>
<div id="powerComparison"></div>
</section>
</div>

<section class="panel">
<h2>Timing Analysis</h2>
<div class="table-wrap" id="timing"></div>
</section>

<section class="panel">
<h2>Clock Analysis</h2>
<div class="table-wrap" id="clocks"></div>
</section>

<section class="panel">
<h2>Physical Implementation</h2>
<div class="table-wrap" id="physical"></div>
</section>

<section class="panel">
<h2>Engineering Findings</h2>

<div class="filters">
<select id="severityFilter">
<option value="ALL">All Severities</option>
<option value="CRITICAL">Critical</option>
<option value="HIGH">High</option>
<option value="INFO">Information</option>
<option value="PASS">Pass</option>
</select>

<input id="search" placeholder="Search findings...">
</div>

<div class="table-wrap" id="findings"></div>
</section>

<section class="panel">
<h2>Optimization Action Plan</h2>

<div class="filters">
<select id="priorityFilter">
<option value="ALL">All Priorities</option>
<option value="P0">P0 — Critical</option>
<option value="P1">P1 — High</option>
<option value="P2">P2 — Verification</option>
</select>
</div>

<div class="table-wrap" id="actions"></div>
</section>

<section class="panel">
<h2>Data Provenance and Limitations</h2>
<div class="table-wrap" id="provenance"></div>
</section>

</main>

<footer>
VLSI Physical Design Intelligence |
Independent synthetic-data portfolio project |
Deterministic rule-based analysis
</footer>

<script id="dashboard-data" type="application/json">
__DASHBOARD_DATA__
</script>

<script>
const reports = JSON.parse(
    document.getElementById("dashboard-data").textContent
);

const el = id => document.getElementById(id);

const esc = value => String(value ?? "—")
    .replace(/&/g,"&amp;")
    .replace(/</g,"&lt;")
    .replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;")
    .replace(/'/g,"&#39;");

const colors = {
    CRITICAL: "#f87171",
    HIGH: "#fb923c",
    INFO: "#38bdf8",
    PASS: "#34d399"
};

function table(headers, rows) {
    return `<table>
    <thead><tr>
    ${headers.map(h=>`<th>${esc(h)}</th>`).join("")}
    </tr></thead>
    <tbody>
    ${rows.map(row=>`<tr>${
        row.map(c=>`<td>${c}</td>`).join("")
    }</tr>`).join("")}
    </tbody></table>`;
}

function status(value) {
    return `<strong class="${esc(value)}">
    ${esc(value)}</strong>`;
}

function details(title, content) {
    return `<details>
    <summary>${esc(title)}</summary>
    <p>${esc(content)}</p>
    </details>`;
}

function bar(label,value,max,color,unit="") {
    const width = Math.max(
        0, Math.min(100, value/max*100)
    );

    return `<div class="bar-label">
    <span>${esc(label)}</span>
    <strong>${esc(value)}${esc(unit)}</strong>
    </div>
    <div class="bar-track">
    <div class="bar-fill"
    style="width:${width}%;background:${color}">
    </div></div>`;
}

function kpi(label,value,note,color="") {
    return `<div class="kpi">
    <div class="kpi-label">${esc(label)}</div>
    <div class="kpi-value" style="color:${color}">
    ${esc(value)}</div>
    <div class="kpi-note">${esc(note)}</div>
    </div>`;
}

function current() {
    return reports[Number(el("runSelect").value)];
}

reports.forEach((item,index)=>{
    const option = document.createElement("option");
    option.value = index;
    option.textContent = item.report.run_id.toUpperCase();
    el("runSelect").appendChild(option);
});

function renderFindings() {
    const r = current().report;
    const filter = el("severityFilter").value;
    const search = el("search").value.toLowerCase();

    const rows = r.observations.filter(f =>
        (filter==="ALL" || f.severity===filter) &&
        JSON.stringify(f).toLowerCase().includes(search)
    );

    el("findings").innerHTML = table(
        ["Finding","Category","Severity","Priority",
         "Status","Evidence","Recommendations"],
        rows.map(f=>[
            esc(f.title),
            esc(f.category),
            status(f.severity),
            status(f.priority ?? "—"),
            esc(f.status),
            details("View evidence",
                JSON.stringify(f.evidence,null,2)),
            details("View recommendations",
                f.recommendations.join("\n"))
        ])
    );
}

function renderActions() {
    const filter = el("priorityFilter").value;

    const rows = current().readiness.actions.filter(a =>
        filter==="ALL" || a.priority===filter
    );

    el("actions").innerHTML = table(
        ["Priority","Action","Suggested Owner",
         "Status","Investigation","Acceptance Criteria"],
        rows.map(a=>[
            status(a.priority),
            esc(a.title),
            esc(a.suggested_owner),
            esc(a.status),
            details("Investigation steps",
                a.investigation_steps.join("\n")),
            details("Acceptance criteria",
                a.acceptance_criteria.join("\n"))
        ])
    );
}

function render() {
    const {report:r,readiness:a} = current();
    const m = r.design_metrics;

    el("readiness").textContent = a.readiness_status;

    el("kpis").innerHTML = [
        kpi("Setup WNS",m.setup_wns_ps+" ps",
            m.setup_status,
            m.setup_wns_ps<0?colors.CRITICAL:colors.PASS),
        kpi("Hold WNS",m.hold_wns_ps+" ps",
            m.hold_status,
            m.hold_wns_ps<0?colors.CRITICAL:colors.PASS),
        kpi("Placement Density",
            m.placement_density_percent+"%","Synthetic run"),
        kpi("Total Power",m.total_power_mw+" mW",
            "Budget not verified"),
        kpi("Router DRC",m.router_drc_violations,
            "Router-level metric"),
        kpi("Open Findings",r.total_open_findings,
            a.total_actions+" total actions"),
        kpi("Total Instances",
            m.total_instances.toLocaleString(),
            m.macros+" macros"),
        kpi("Clock Domains",m.clock_count,
            "Multi-clock analysis")
    ].join("");

    el("severityChart").innerHTML =
        Object.entries(r.severity_counts)
        .map(([name,value])=>
            bar(name,value,r.total_observations,colors[name])
        ).join("");

    el("powerChart").innerHTML =
        ["internal","switching","leakage"]
        .map((name,i)=>
            bar(name,m[name+"_power_mw"],
                m.total_power_mw||1,
                ["#38bdf8","#818cf8","#34d399"][i],
                " mW")
        ).join("");

    el("comparison").innerHTML = table(
        ["Run","Density (%)","Setup WNS (ps)",
         "Hold WNS (ps)","Power (mW)","DRC",
         "Critical","Readiness"],
        reports.map(item=>{
            const x=item.report.design_metrics;
            return [
                esc(item.report.run_id),
                esc(x.placement_density_percent),
                esc(x.setup_wns_ps),
                esc(x.hold_wns_ps),
                esc(x.total_power_mw),
                esc(x.router_drc_violations),
                esc(item.report.severity_counts.CRITICAL),
                esc(item.readiness.readiness_status)
            ];
        })
    );

    el("densityChart").innerHTML = reports.map(item=>
        bar(item.report.run_id,
            item.report.design_metrics.placement_density_percent,
            100,"#38bdf8","%")
    ).join("");

    const maxPower=Math.max(1,...reports.map(item=>
        item.report.design_metrics.total_power_mw
    ));

    el("powerComparison").innerHTML = reports.map(item=>
        bar(item.report.run_id,
            item.report.design_metrics.total_power_mw,
            maxPower,"#818cf8"," mW")
    ).join("");

    el("timing").innerHTML = table(
        ["Mode","WNS (ps)","TNS (ns)",
         "Violating Paths","Total Paths","Status"],
        ["setup","hold"].map(mode=>[
            esc(mode.toUpperCase()),
            esc(m[mode+"_wns_ps"]),
            esc(m[mode+"_tns_ns"]),
            esc(m[mode+"_violating_paths"]),
            esc(m[mode+"_total_paths"]),
            status(m[mode+"_status"])
        ])
    );

    el("clocks").innerHTML = table(
        ["Clock","Period (ns)","Frequency (MHz)",
         "Skew (ps)","Skew Ratio (%)","Latency (ns)"],
        m.clocks.map(c=>[
            esc(c.name),esc(c.period_ns),
            esc(c.frequency_mhz),esc(c.skew_ps),
            esc(c.skew_percent),esc(c.latency_ns)
        ])
    );

    el("physical").innerHTML = table(
        ["Metric","Value"],
        [
            ["Routing Overflow (%)",
             esc(m.routing_overflow_percent)],
            ["Router DRC Violations",
             esc(m.router_drc_violations)],
            ["Unplaced Instances",
             esc(m.unplaced_instances)],
            ["Independent Signoff","NOT VERIFIED"]
        ]
    );

    el("provenance").innerHTML = table(
        ["Property","Value"],
        [
            ["Data Origin","SYNTHETIC"],
            ["Signoff Status","NOT VERIFIED"],
            ["Actual LLM Inference","False"],
            ["Automatic ECO Execution","False"],
            ...Object.entries(r.source_provenance)
                .map(([k,v])=>[esc(k),esc(v)])
        ]
    );

    renderFindings();
    renderActions();
}

el("runSelect").addEventListener("change",render);
el("severityFilter").addEventListener("change",renderFindings);
el("search").addEventListener("input",renderFindings);
el("priorityFilter").addEventListener("change",renderActions);

render();
</script>

</body>
</html>
"""


def main():

    rules = load_rules()
    reports = []

    files = sorted(
        (ROOT / "sample_data").glob("*.json")
    )

    if not files:
        raise SystemExit("No synthetic input files found")

    for path in files:

        with path.open() as file:
            data = json.load(file)

        report = build_unified_intelligence(data, rules)
        readiness = build_readiness(report)

        reports.append({
            "report": report,
            "readiness": readiness
        })

    payload = json.dumps(
        reports,
        allow_nan=False,
        ensure_ascii=True
    ).replace("<", "\\u003c")

    html = TEMPLATE.replace(
        "__DASHBOARD_DATA__", payload
    )

    output_dir = ROOT / "output" / "html"
    output_dir.mkdir(parents=True, exist_ok=True)

    destination = output_dir / "index.html"

    with destination.open("x", encoding="utf-8") as file:
        file.write(html)

    generated = destination.read_text(encoding="utf-8")

    start = '<script id="dashboard-data" type="application/json">'
    embedded = generated.split(start, 1)[1].split(
        "</script>", 1
    )[0]

    verified = json.loads(embedded)

    assert verified == reports

    print("===== HTML DASHBOARD GENERATION =====")
    print("Processed Designs:", len(verified))
    print("Embedded Observations:", sum(
        x["report"]["total_observations"]
        for x in verified
    ))
    print("Embedded Actions:", sum(
        x["readiness"]["total_actions"]
        for x in verified
    ))
    print("External JavaScript Libraries: 0")
    print("Embedded Data Validation: PASS")
    print("HTML DASHBOARD GENERATION: PASS")
    print("Dashboard:", destination)


if __name__ == "__main__":
    main()
