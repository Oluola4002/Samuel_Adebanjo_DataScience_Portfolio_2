"""Vercel & local Flask web dashboard for Course Completion Funnel Analysis."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from flask import Flask, abort, jsonify, render_template_string, request, send_from_directory

ROOT_DIR = Path(__file__).resolve().parent
CAPSTONE_DIR = ROOT_DIR / "Capstone_Project_Course_Completion_Funnel_Analysis"
SRC_DIR = CAPSTONE_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from funnel_analysis.rule_engine import rank_activities_core  # noqa: E402

VALID_DATASETS = ("full", "sample")
ALLOWED_FIGURES = {
    "01_overall_funnel_and_denominators.png",
    "02_module_and_intake_segmentation.png",
    "03_learner_demographics_and_dropout_timing.png",
    "04_vle_activity_lift_and_assistant.png",
}

app = Flask(__name__)


def _load_summary(dataset: str) -> dict[str, Any]:
    if dataset not in VALID_DATASETS:
        abort(404, description="Unknown dataset")
    summary_path = CAPSTONE_DIR / "reports" / dataset / "funnel_summary.json"
    if not summary_path.exists():
        abort(404, description=f"Summary not found for dataset={dataset}")
    return json.loads(summary_path.read_text(encoding="utf-8"))


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Course Completion Funnel Analysis & AI Funnel Assistant</title>
  <style>
    :root {
      --bg: #0b1220;
      --card: #111a2e;
      --card-2: #16233d;
      --border: #253453;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --emerald: #10b981;
      --amber: #f59e0b;
      --coral: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: linear-gradient(180deg, #0b1220 0%, #0f172a 100%);
      color: var(--text);
      line-height: 1.5;
    }
    .container { max-width: 1200px; margin: 0 auto; padding: 28px 20px 60px; }
    header {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      gap: 16px; border-bottom: 1px solid var(--border); padding-bottom: 20px; margin-bottom: 24px;
    }
    h1 { margin: 0; font-size: 1.7rem; letter-spacing: -0.02em; }
    .subtitle { color: var(--muted); font-size: 0.95rem; margin-top: 4px; }
    .pill-row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
    .btn {
      background: var(--card-2); color: var(--text); border: 1px solid var(--border);
      padding: 8px 14px; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 0.88rem;
      transition: all 0.15s ease;
    }
    .btn:hover { border-color: var(--accent); }
    .btn.active { background: var(--accent); color: #082f49; border-color: var(--accent); }
    .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 24px; }
    .kpi {
      background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px;
    }
    .kpi-label { color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; }
    .kpi-val { font-size: 1.6rem; font-weight: 700; margin: 6px 0 2px; }
    .kpi-sub { font-size: 0.82rem; color: var(--muted); }
    .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 18px; margin-bottom: 22px; }
    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px;
      margin-bottom: 20px;
    }
    .card h2 { margin: 0 0 12px; font-size: 1.12rem; display: flex; justify-content: space-between; align-items: center; }
    .stage-row { margin-bottom: 11px; }
    .stage-meta { display: flex; justify-content: space-between; font-size: 0.88rem; margin-bottom: 4px; }
    .bar-bg { background: #1e293b; border-radius: 999px; height: 14px; overflow: hidden; }
    .bar-fill { height: 100%; background: linear-gradient(90deg, #0284c7, #10b981); border-radius: 999px; transition: width 0.3s ease; }
    table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
    th, td { padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }
    th { color: var(--muted); font-weight: 600; font-size: 0.78rem; text-transform: uppercase; }
    .num { text-align: right; font-variant-numeric: tabular-nums; }
    .badge {
      display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.75rem; font-weight: 600;
      background: rgba(56, 189, 248, 0.14); color: var(--accent); border: 1px solid rgba(56, 189, 248, 0.35);
    }
    .badge.warn { background: rgba(245, 158, 11, 0.14); color: var(--amber); border-color: rgba(245, 158, 11, 0.35); }
    .badge.good { background: rgba(16, 185, 129, 0.14); color: var(--emerald); border-color: rgba(16, 185, 129, 0.35); }
    .controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-bottom: 14px; }
    label { display: block; font-size: 0.78rem; color: var(--muted); margin-bottom: 4px; }
    select, input[type="number"] {
      width: 100%; background: var(--card-2); color: var(--text); border: 1px solid var(--border);
      padding: 8px 10px; border-radius: 8px; font-size: 0.88rem;
    }
    .prereqs { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; margin-bottom: 14px; font-size: 0.85rem; }
    .rec-item { background: var(--card-2); border: 1px solid var(--border); border-radius: 10px; padding: 12px; margin-bottom: 10px; }
    .rec-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-weight: 600; }
    .rule-chips { display: flex; gap: 6px; flex-wrap: wrap; margin: 6px 0; }
    .gallery { display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 16px; }
    .gallery img { width: 100%; border-radius: 8px; border: 1px solid var(--border); background: #fff; }
    .tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
    @media (max-width: 640px) { .grid-2, .gallery { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1>Course Completion Funnel Analysis</h1>
      <div class="subtitle">OULAD Learning Analytics · Consistent Denominators, Cohort Windows & Hybrid AI Funnel Assistant</div>
    </div>
    <div class="pill-row">
      <button class="btn active" id="btn-full" onclick="switchDataset('full')">Full OULAD (32,593)</button>
      <button class="btn" id="btn-sample" onclick="switchDataset('sample')">Stratified Sample (880)</button>
      <a class="btn" href="https://github.com/Oluola4002/Samuel_Adebanjo_DataScience_Portfolio_2/tree/main/Capstone_Project_Course_Completion_Funnel_Analysis" target="_blank" style="text-decoration:none;">GitHub Repo ↗</a>
    </div>
  </header>

  <section class="kpis" id="kpi-strip"></section>

  <div class="grid-2">
    <section class="card">
      <h2>6-Stage Conversion Funnel <span class="badge" id="cohort-badge"></span></h2>
      <div id="funnel-bars"></div>
    </section>

    <section class="card">
      <h2>Denominator &amp; Window Sensitivity <span class="badge good">Main Challenge</span></h2>
      <div style="overflow-x:auto;">
        <table>
          <thead>
            <tr>
              <th>Specification</th>
              <th class="num">n</th>
              <th class="num">Activated</th>
              <th class="num">Early</th>
              <th class="num">Mid</th>
              <th class="num">Completed</th>
            </tr>
          </thead>
          <tbody id="sensitivity-body"></tbody>
        </table>
      </div>
      <div class="kpi-sub" id="audit-line" style="margin-top:12px;"></div>
    </section>
  </div>

  <section class="card">
    <h2>Segmentation &amp; VLE Engagement Lift</h2>
    <div class="tabs">
      <button class="btn active" onclick="renderSegmentTab('module_segments', this)">Course Modules (AAA–GGG)</button>
      <button class="btn" onclick="renderSegmentTab('intake_segments', this)">Intake Cohort (B vs J)</button>
      <button class="btn" onclick="renderSegmentTab('education_segments', this)">Prior Education</button>
      <button class="btn" onclick="renderSegmentTab('vle_activity_lift', this)">VLE Activity Lift</button>
    </div>
    <div style="overflow-x:auto;" id="segment-table-wrap"></div>
  </section>

  <section class="card">
    <h2>Hybrid AI Funnel Assistant (Interactive Rule Engine + Baseline Validation)</h2>
    <div class="controls">
      <div>
        <label for="pref">Learner Preferred Activity</label>
        <select id="pref">
          <option value="oucontent" selected>oucontent (Interactive Content)</option>
          <option value="quiz">quiz (Formative Quizzes)</option>
          <option value="forumng">forumng (Peer Forums)</option>
          <option value="resource">resource (Course Files)</option>
          <option value="subpage">subpage (Guided Pages)</option>
        </select>
      </div>
      <div>
        <label for="prev_score">Previous Assessment Score (0–100)</label>
        <input type="number" id="prev_score" value="36" min="0" max="100" step="1" />
      </div>
      <div>
        <label for="prior_attempts">Prior Module Attempts</label>
        <select id="prior_attempts">
          <option value="0">0 (First attempt)</option>
          <option value="1" selected>1 repeat</option>
          <option value="2">2+ repeats</option>
        </select>
      </div>
      <div style="display:flex; align-items:flex-end;">
        <button class="btn active" style="width:100%;" onclick="runAssistant()">Rank Interventions</button>
      </div>
    </div>
    <div class="prereqs">
      <span style="color:var(--muted); font-weight:600;">Satisfied Prerequisites:</span>
      <label style="display:inline-flex; gap:5px; align-items:center; margin:0; color:var(--text);">
        <input type="checkbox" class="prereq-cb" value="enrolled" checked /> enrolled
      </label>
      <label style="display:inline-flex; gap:5px; align-items:center; margin:0; color:var(--text);">
        <input type="checkbox" class="prereq-cb" value="vle_activated" checked /> vle_activated
      </label>
      <label style="display:inline-flex; gap:5px; align-items:center; margin:0; color:var(--text);">
        <input type="checkbox" class="prereq-cb" value="early_assessment_attempted" /> early_assessment_attempted
      </label>
      <label style="display:inline-flex; gap:5px; align-items:center; margin:0; color:var(--text);">
        <input type="checkbox" class="prereq-cb" value="mid_retained" /> mid_retained
      </label>
    </div>

    <div class="grid-2" style="margin-bottom:0;">
      <div id="assistant-recs"></div>
      <div>
        <h3 style="margin:0 0 8px; font-size:0.98rem;">Testable A/B Hypotheses</h3>
        <div id="assistant-hyps"></div>
        <h3 style="margin:14px 0 8px; font-size:0.98rem;">API-Integrated Baseline Check &amp; Uncertainty</h3>
        <div id="api-check" class="rec-item"></div>
      </div>
    </div>
  </section>

  <section class="card">
    <h2>Matplotlib Diagnostic Report Figures</h2>
    <div class="gallery" id="figure-gallery"></div>
  </section>
</div>

<script>
let currentDataset = "full";
let currentSummary = null;
let currentSegTab = "module_segments";

async function switchDataset(ds) {
  currentDataset = ds;
  document.getElementById("btn-full").classList.toggle("active", ds === "full");
  document.getElementById("btn-sample").classList.toggle("active", ds === "sample");
  const resp = await fetch(`/api/summary?dataset=${ds}`);
  currentSummary = await resp.json();
  renderAll();
  await runAssistant();
}

function renderAll() {
  const s = currentSummary;
  const stages = s.stages;
  const finalSt = stages[stages.length - 1];
  const transitions = stages.filter(x => x.stage_order > 1);
  const worst = transitions.reduce((a, b) => b.drop_off_pct_of_prev > a.drop_off_pct_of_prev ? b : a, transitions[0]);

  document.getElementById("cohort-badge").textContent = `${s.config.cohort_scope} · ${s.config.window_mode}`;
  document.getElementById("kpi-strip").innerHTML = `
    <div class="kpi">
      <div class="kpi-label">Active-at-Start Cohort</div>
      <div class="kpi-val">${finalSt.cohort_size.toLocaleString()}</div>
      <div class="kpi-sub">Total registrations: ${s.audit.total_enrollments.toLocaleString()}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Course Completion</div>
      <div class="kpi-val" style="color:var(--emerald)">${(finalSt.top_of_funnel_rate * 100).toFixed(1)}%</div>
      <div class="kpi-sub">95% Wilson CI: ${(finalSt.top_ci_low*100).toFixed(1)}%–${(finalSt.top_ci_high*100).toFixed(1)}%</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Steepest Drop-Off</div>
      <div class="kpi-val" style="color:var(--coral)">-${(worst.drop_off_pct_of_prev * 100).toFixed(1)}%</div>
      <div class="kpi-sub">${worst.stage_label} (${worst.drop_off_count.toLocaleString()} lost)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Denominator Traps Audited</div>
      <div class="kpi-val" style="color:var(--amber)">${s.audit.pre_start_unregistrations.toLocaleString()}</div>
      <div class="kpi-sub">Pre-start drops · ${s.audit.out_of_order_milestone_learners.toLocaleString()} out-of-order gated</div>
    </div>
  `;

  document.getElementById("funnel-bars").innerHTML = stages.map(st => `
    <div class="stage-row">
      <div class="stage-meta">
        <span><strong>${st.stage_label}</strong></span>
        <span>${(st.top_of_funnel_rate*100).toFixed(1)}% (${st.count.toLocaleString()}) · step ${(st.step_to_step_rate*100).toFixed(1)}%</span>
      </div>
      <div class="bar-bg"><div class="bar-fill" style="width:${(st.top_of_funnel_rate*100).toFixed(1)}%"></div></div>
    </div>
  `).join("");

  document.getElementById("sensitivity-body").innerHTML = (s.sensitivity || []).map(row => `
    <tr>
      <td>${row.specification}</td>
      <td class="num">${Number(row.denominator_n).toLocaleString()}</td>
      <td class="num">${row.activated_rate}%</td>
      <td class="num">${row.early_engaged_rate}%</td>
      <td class="num">${row.mid_retained_rate}%</td>
      <td class="num"><strong>${row.completed_rate}%</strong></td>
    </tr>
  `).join("");

  document.getElementById("audit-line").textContent =
    `Audit: ${s.audit.unique_students.toLocaleString()} unique students across ${s.audit.total_enrollments.toLocaleString()} enrollments (${s.audit.multi_course_enrollments.toLocaleString()} multi-course), ${s.audit.banked_assessment_rows.toLocaleString()} banked assessment rows excluded from active milestones.`;

  renderSegmentTab(currentSegTab);

  const figs = [
    ["01_overall_funnel_and_denominators.png", "Overall Funnel & Denominator Sensitivity"],
    ["02_module_and_intake_segmentation.png", "Module & Intake Cohort Segmentation"],
    ["03_learner_demographics_and_dropout_timing.png", "Prior Education & Withdrawal Timing"],
    ["04_vle_activity_lift_and_assistant.png", "VLE Activity Lift & Rule Engine Ranking"]
  ];
  document.getElementById("figure-gallery").innerHTML = figs.map(([f, title]) => `
    <div>
      <div style="font-size:0.86rem; color:var(--muted); margin-bottom:6px;">${title}</div>
      <img src="/figures/${currentDataset}/${f}" alt="${title}" loading="lazy" />
    </div>
  `).join("");
}

function renderSegmentTab(tabKey, btnEl) {
  currentSegTab = tabKey;
  if (btnEl) {
    btnEl.parentElement.querySelectorAll(".btn").forEach(b => b.classList.remove("active"));
    btnEl.classList.add("active");
  }
  const wrap = document.getElementById("segment-table-wrap");
  if (tabKey === "vle_activity_lift") {
    const rows = currentSummary.vle_activity_lift || [];
    wrap.innerHTML = `<table><thead><tr><th>Activity Type</th><th class="num">Completer Mean Clicks</th><th class="num">Early Dropout Clicks</th><th class="num">Completer Usage %</th><th class="num">Click Lift</th></tr></thead><tbody>` +
      rows.map(r => `<tr><td><strong>${r.activity_type}</strong></td><td class="num">${r.completer_mean_clicks}</td><td class="num">${r.early_dropout_mean_clicks}</td><td class="num">${(r.completer_usage_rate*100).toFixed(1)}%</td><td class="num"><span class="badge good">${r.click_lift_ratio}x</span></td></tr>`).join("") +
      `</tbody></table>`;
    return;
  }
  const rows = currentSummary[tabKey] || [];
  wrap.innerHTML = `<table><thead><tr><th>Segment</th><th class="num">n</th><th class="num">Activated</th><th class="num">Early</th><th class="num">Mid</th><th class="num">Completed (95% CI)</th><th>Biggest Drop</th></tr></thead><tbody>` +
    rows.map(r => `
      <tr>
        <td><strong>${r.segment_value}</strong> ${r.low_sample_warning ? '<span class="badge warn">Low n</span>' : ''}</td>
        <td class="num">${r.cohort_size.toLocaleString()}</td>
        <td class="num">${(r.stage_top_rates.activated*100).toFixed(1)}%</td>
        <td class="num">${(r.stage_top_rates.early_engaged*100).toFixed(1)}%</td>
        <td class="num">${(r.stage_top_rates.mid_retained*100).toFixed(1)}%</td>
        <td class="num"><strong>${(r.completion_rate*100).toFixed(1)}%</strong> (${(r.completion_ci_low*100).toFixed(1)}–${(r.completion_ci_high*100).toFixed(1)}%)</td>
        <td>${r.biggest_drop_transition} (-${(r.biggest_drop_pct*100).toFixed(1)}%)</td>
      </tr>
    `).join("") + `</tbody></table>`;
}

async function runAssistant() {
  const pref = document.getElementById("pref").value;
  const prevScore = document.getElementById("prev_score").value;
  const priorAttempts = document.getElementById("prior_attempts").value;
  const prereqs = Array.from(document.querySelectorAll(".prereq-cb:checked")).map(cb => cb.value);

  const resp = await fetch("/api/assistant", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      dataset: currentDataset,
      learner_preference: pref,
      previous_score: prevScore === "" ? null : Number(prevScore),
      prior_attempts: Number(priorAttempts),
      satisfied_prereqs: prereqs
    })
  });
  const data = await resp.json();

  document.getElementById("assistant-recs").innerHTML = data.ranked_recommendations.map(rec => `
    <div class="rec-item">
      <div class="rec-head">
        <span>#${rec.rank} ${rec.title}</span>
        <span class="badge good">Score ${rec.score.toFixed(2)}</span>
      </div>
      <div class="kpi-sub">Type: <code>${rec.activity_type}</code> · Target: <code>${rec.target_stage}</code></div>
      <div class="rule-chips">
        ${rec.triggered_rules.map(t => `<span class="badge ${t.weight_delta < 0 ? 'warn' : ''}">${t.rule_id} (${t.weight_delta >= 0 ? '+' : ''}${t.weight_delta.toFixed(2)})</span>`).join("")}
      </div>
      <div class="kpi-sub">${rec.rationale}</div>
    </div>
  `).join("");

  document.getElementById("assistant-hyps").innerHTML = (currentSummary.assistant.hypotheses || []).map(h => `
    <div class="rec-item">
      <div><strong>${h.hypothesis_id}</strong> [${h.target_segment}]</div>
      <div class="kpi-sub">${h.intervention}</div>
      <div class="kpi-sub">Baseline ${(h.baseline_rate*100).toFixed(1)}% · Target +${h.expected_lift_pp}pp · Est. n=${h.required_sample_per_arm.toLocaleString()}/arm</div>
    </div>
  `).join("");

  const comp = currentSummary.assistant.api_comparison;
  if (comp) {
    document.getElementById("api-check").innerHTML = `
      <div><strong>Provider:</strong> ${comp.provider} (${comp.model}) · <span class="badge good">Agreement ${comp.numerical_agreement_score.toFixed(2)}</span></div>
      <p style="margin:8px 0; font-size:0.86rem;">${comp.api_summary}</p>
      <div class="kpi-sub">Uncertainty: ${(comp.uncertainty_flags || []).join(" | ")}</div>
    `;
  }
}

switchDataset("full");
</script>
</body>
</html>
"""


@app.get("/")
def home() -> str:
    return render_template_string(HTML_TEMPLATE)


@app.get("/api/health")
def health() -> Any:
    return jsonify({"status": "ok", "service": "course-completion-funnel-analysis"})


@app.get("/api/summary")
def api_summary() -> Any:
    dataset = request.args.get("dataset", "full")
    return jsonify(_load_summary(dataset))


@app.route("/api/assistant", methods=["GET", "POST"])
def api_assistant() -> Any:
    payload = request.get_json(silent=True) or {} if request.method == "POST" else request.args
    dataset = str(payload.get("dataset", "full"))
    summary = _load_summary(dataset)

    stage_drop_map = {
        st["stage_key"]: float(st["drop_off_pct_of_prev"]) for st in summary["stages"]
    }
    lift_map = {
        row["activity_type"]: float(row["click_lift_ratio"])
        for row in summary.get("vle_activity_lift", [])
    }

    learner_pref = str(payload.get("learner_preference", "oucontent"))
    raw_score = payload.get("previous_score", 36.0)
    previous_score = None if raw_score in (None, "") else float(raw_score)
    prior_attempts = int(payload.get("prior_attempts", 1))
    prereq_raw = payload.get("satisfied_prereqs", ["enrolled", "vle_activated"])
    if isinstance(prereq_raw, str):
        prereqs = {p.strip() for p in prereq_raw.split(",") if p.strip()}
    else:
        prereqs = {str(p) for p in prereq_raw}

    recs = rank_activities_core(
        stage_drop_map=stage_drop_map,
        lift_map=lift_map,
        learner_preference=learner_pref,
        satisfied_prereqs=prereqs,
        previous_score=previous_score,
        prior_attempts=prior_attempts,
    )
    return jsonify(
        {
            "dataset": dataset,
            "ranked_recommendations": [r.to_dict() for r in recs],
        }
    )


@app.get("/figures/<dataset>/<filename>")
def serve_figure(dataset: str, filename: str) -> Any:
    if dataset not in VALID_DATASETS or filename not in ALLOWED_FIGURES:
        abort(404)
    fig_dir = CAPSTONE_DIR / "reports" / dataset / "figures"
    return send_from_directory(fig_dir, filename)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
