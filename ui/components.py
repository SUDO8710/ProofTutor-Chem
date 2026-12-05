from datetime import datetime
from core.curriculum import CHEMISTRY_DAG, NODE_ORDER
from core.state import TutorState


def build_dag_dot(state: TutorState) -> str:
    colors = {
        "VERIFIED": ("#d1fae5", "#059669", "#065f46"),
        "ACTIVE": ("#dbeafe", "#2563eb", "#1e40af"),
        "MISCONCEPTION_FLAGGED": ("#fef3c7", "#d97706", "#92400e"),
        "LOCKED": ("#f3f4f6", "#9ca3af", "#4b5563"),
    }
    lines = [
        'digraph G {',
        '  rankdir=TB;',
        '  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, penwidth=2];',
        '  edge [color="#6b7280", penwidth=1.5];',
    ]
    for nid in NODE_ORDER:
        node = CHEMISTRY_DAG[nid]
        prog = state["nodes"][nid]
        fill, border, font = colors[prog["status"]]
        badge = {
            "VERIFIED": "[VERIFIED]",
            "ACTIVE": "[ACTIVE]",
            "MISCONCEPTION_FLAGGED": "[GAP DETECTED]",
            "LOCKED": "[LOCKED]",
        }[prog["status"]]
        lines.append(
            f'  "{nid}" [label="{node.short_label}\\n{badge}", '
            f'fillcolor="{fill}", color="{border}", fontcolor="{font}"];'
        )
        for pre in node.prerequisites:
            lines.append(f'  "{pre}" -> "{nid}";')
    lines.append("}")
    return "\n".join(lines)


def build_receipt_html(state: TutorState) -> str:
    verified_count = sum(1 for n in state["nodes"].values() if n["status"] == "VERIFIED")
    resolved_items = []
    for nid in NODE_ORDER:
        for m in state["nodes"][nid]["misconceptions_resolved"]:
            resolved_items.append(f"<li><strong>{CHEMISTRY_DAG[nid].title}:</strong> {m}</li>")
    resolved_html = "".join(resolved_items) or "<li>No misconceptions recorded yet.</li>"

    rows = []
    for nid in NODE_ORDER:
        prog = state["nodes"][nid]
        rows.append(
            f"<tr><td>{CHEMISTRY_DAG[nid].title}</td>"
            f"<td>{prog['status']}</td>"
            f"<td>{prog['verification_score']}/3</td></tr>"
        )

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<title>ProofTutor Mastery Receipt</title>
<style>
  body {{ font-family: system-ui, sans-serif; background: #f8fafc; padding: 24px; color: #0f172a; }}
  .card {{ max-width: 680px; margin: auto; background: #ffffff; border: 1px solid #cbd5e1; border-radius: 12px; padding: 24px; }}
  h1 {{ margin-top: 0; font-size: 22px; color: #1e3a8a; }}
  .meta {{ font-size: 13px; color: #475569; margin-bottom: 16px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
  th, td {{ border-bottom: 1px solid #e2e8f0; text-align: left; padding: 8px; font-size: 14px; }}
  th {{ background: #f1f5f9; }}
</style>
</head>
<body>
  <div class="card">
    <h1>Proof-of-Learning Receipt — High School Chemistry</h1>
    <div class="meta">
      Subject: Stoichiometry &amp; Limiting Reactants | Session: {state['session_id']} |
      Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Language: {state['language']}
    </div>
    <p><strong>Verified Mastery:</strong> {verified_count} / {len(NODE_ORDER)} Prerequisite Nodes</p>
    <table>
      <thead><tr><th>Concept Node</th><th>Status</th><th>Gate Rubric</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table>
    <h3>Misconceptions Caught &amp; Resolved</h3>
    <ul>{resolved_html}</ul>
    <h3>Session Telemetry</h3>
    <p>Turns: {state['telemetry']['turns_taken']} | Hints Escalated: {state['telemetry']['hints_used']} |
       Modality Switches: {state['telemetry']['modality_switches']}</p>
  </div>
</body>
</html>"""
