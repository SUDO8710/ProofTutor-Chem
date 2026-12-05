import json
import os
import uuid
import streamlit as st
from langgraph.checkpoint.memory import MemorySaver

from core.curriculum import CHEMISTRY_DAG, NODE_ORDER, DIAGNOSTIC_QUESTIONS
from core.state import TutorState
from graph.tutor_graph import build_tutor_graph, MODALITIES
from ui.components import build_dag_dot, build_receipt_html

st.set_page_config(page_title="ProofTutor — Chemistry Mastery Studio", layout="wide")


def _get_default_api_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "")


def make_fresh_state() -> TutorState:
    return {
        "session_id": str(uuid.uuid4())[:8],
        "phase": "DIAGNOSTIC",
        "action": "chat",
        "language": "English",
        "complexity_level": "High School Standard",
        "modality": MODALITIES[0],
        "current_node_id": NODE_ORDER[0],
        "hint_level": 0,
        "user_input": "",
        "verification_prompt": "",
        "last_rubric": None,
        "nodes": {
            nid: {
                "status": "ACTIVE" if i == 0 else "LOCKED",
                "diagnostic_passed": False,
                "verification_score": 0,
                "misconceptions_resolved": [],
                "active_misconception": None,
            }
            for i, nid in enumerate(NODE_ORDER)
        },
        "chat_history": [],
        "telemetry": {
            "turns_taken": 0,
            "hints_used": 0,
            "modality_switches": 0,
            "gates_attempted": 0,
            "gates_passed": 0,
        },
    }


def make_struggling_demo_state() -> TutorState:
    """Pre-loaded state for live hackathon judging: stuck on Limiting Reactant."""
    state = make_fresh_state()
    state["phase"] = "TUTORING"
    state["current_node_id"] = "node_4_limiting"
    state["hint_level"] = 1
    for nid in ["node_1_moles", "node_2_balancing", "node_3_mole_ratios"]:
        state["nodes"][nid]["status"] = "VERIFIED"
        state["nodes"][nid]["diagnostic_passed"] = True
        state["nodes"][nid]["verification_score"] = 3
    state["nodes"]["node_1_moles"]["misconceptions_resolved"] = [
        "ignored_subscripts: Treated O2 as 16 g/mol instead of 32 g/mol"
    ]
    state["nodes"]["node_4_limiting"]["status"] = "MISCONCEPTION_FLAGGED"
    state["nodes"]["node_4_limiting"]["active_misconception"] = (
        "smaller_mass_is_limiting: Assumed 4 g of H2 runs out first simply because 4 g < 32 g."
    )
    state["telemetry"] = {
        "turns_taken": 3,
        "hints_used": 1,
        "modality_switches": 0,
        "gates_attempted": 2,
        "gates_passed": 2,
    }
    state["chat_history"] = [
        {"role": "assistant", "content": CHEMISTRY_DAG["node_4_limiting"].starter_problem},
        {"role": "user", "content": "Hydrogen runs out first because 4 grams is way smaller than 32 grams!"},
        {
            "role": "assistant",
            "content": (
                "I see why 4 g vs 32 g makes $H_2$ look smaller—but chemical reactions count **molecules (moles)**, "
                "not raw grams! Before deciding which runs out first, how many **moles** are in 4 g of $H_2$ "
                "(molar mass 2 g/mol) versus 32 g of $O_2$ (molar mass 32 g/mol)?"
            ),
        },
    ]
    return state


if "tutor_state" not in st.session_state:
    st.session_state.tutor_state = make_fresh_state()
if "checkpointer" not in st.session_state:
    st.session_state.checkpointer = MemorySaver()

state: TutorState = st.session_state.tutor_state





# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.title("ProofTutor Controls")
    server_api_key = _get_default_api_key()
    if server_api_key:
        api_key = server_api_key
        st.caption("API Key loaded securely from server secrets.")
    else:
        api_key = st.text_input("Gemini API Key", type="password")
    state["language"] = st.selectbox(
        "Tutor Language",
        ["English", "Hinglish", "Hindi", "Bengali", "Tamil"],
        index=["English", "Hinglish", "Hindi", "Bengali", "Tamil"].index(state["language"]),
    )
    state["complexity_level"] = st.select_slider(
        "Explanation Level",
        options=["ELI14 / Intuitive", "High School Standard", "AP / JEE Exam-Ready"],
        value=state["complexity_level"],
    )
    state["modality"] = st.selectbox(
        "Preferred Modality",
        MODALITIES,
        index=MODALITIES.index(state["modality"]) if state["modality"] in MODALITIES else 0,
    )

    st.divider()
    st.subheader("Hackathon Demo Tools")
    if st.button("Load Struggling Student Demo", use_container_width=True):
        st.session_state.tutor_state = make_struggling_demo_state()
        st.rerun()
    if st.button("Reset Session", use_container_width=True):
        st.session_state.tutor_state = make_fresh_state()
        st.rerun()

with st.spinner("Tutor is evaluating your reasoning..."):
        try:
            updated = graph.invoke(state, config=config)
        except Exception as e:
            st.error(f"Evaluation interrupted: {e}")
            return



    
    st.divider()
    st.subheader("Session Persistence")
    st.download_button(
        "Export Session JSON",
        data=json.dumps(state, indent=2),
        file_name=f"prooftutor_{state['session_id']}.json",
        mime="application/json",
        use_container_width=True,
    )
    uploaded = st.file_uploader("Resume from JSON", type=["json"])
    if uploaded is not None:
        if st.button("Load Uploaded Session", use_container_width=True):
            st.session_state.tutor_state = json.load(uploaded)
            st.rerun()


def run_graph_turn(action: str = "chat", user_text: str = ""):
    if not api_key:
        st.error("Please enter your Gemini API Key in the sidebar or Streamlit Secrets.")
        return
    graph = build_tutor_graph(api_key, st.session_state.checkpointer)
    state["action"] = action
    state["user_input"] = user_text
    config = {"configurable": {"thread_id": state["session_id"]}}
    with st.spinner("Tutor is evaluating your reasoning..."):
        updated = graph.invoke(state, config=config)
    st.session_state.tutor_state = updated
    st.rerun()


# --- MAIN SPLIT-SCREEN WORKSPACE ---
st.title("ProofTutor — High School Chemistry Mastery Studio")
st.caption("Closed-Loop AI Tutor: No moving on until you prove you actually learned.")

left_col, right_col = st.columns([1.45, 1.0], gap="large")

with left_col:
    if state["phase"] == "DIAGNOSTIC":
        st.subheader("Step 1: 60-Second Micro-Diagnostic")
        st.write("Answer 3 quick questions so ProofTutor maps your starting point on Stoichiometry.")
        answers = {}
        with st.form("diagnostic_form"):
            for i, q in enumerate(DIAGNOSTIC_QUESTIONS):
                answers[q["node_id"]] = st.radio(q["question"], q["options"], key=f"diag_{i}")
            submitted = st.form_submit_button("Start Personalized Tutoring", type="primary")

        if submitted:
            first_gap = None
            for q in DIAGNOSTIC_QUESTIONS:
                nid = q["node_id"]
                passed = answers[nid] == q["correct"]
                state["nodes"][nid]["diagnostic_passed"] = passed
                if passed and first_gap is None and nid != "node_4_limiting":
                    state["nodes"][nid]["status"] = "VERIFIED"
                    state["nodes"][nid]["verification_score"] = 3
                elif first_gap is None:
                    first_gap = nid
            start_node = first_gap or "node_1_moles"
            state["current_node_id"] = start_node
            state["nodes"][start_node]["status"] = "ACTIVE"
            state["phase"] = "TUTORING"
            state["chat_history"] = [
                {
                    "role": "assistant",
                    "content": (
                        f"Diagnostic complete! We are starting at **{CHEMISTRY_DAG[start_node].title}**.\n\n"
                        f"{CHEMISTRY_DAG[start_node].starter_problem}"
                    ),
                }
            ]
            st.rerun()

    else:
        curr_node = CHEMISTRY_DAG[state["current_node_id"]]
        phase_badge = "PROOF-OF-LEARNING GATE" if state["phase"] == "VERIFICATION" else state["phase"]
        st.subheader(f"Active Workspace — {curr_node.title} ({phase_badge})")

        active_gap = state["nodes"][state["current_node_id"]]["active_misconception"]
        if active_gap:
            st.warning(f"**Misconception Detected:** {active_gap}")

        for msg in state["chat_history"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        if state["phase"] != "COMPLETED":
            btn1, btn2 = st.columns(2)
            with btn1:
                if st.button("I'm Still Lost (Switch Analogy)", use_container_width=True):
                    run_graph_turn(action="switch_modality")
            with btn2:
                if state["phase"] == "TUTORING":
                    if st.button("Ready to Prove It (Take Gate)", type="primary", use_container_width=True):
                        run_graph_turn(action="start_gate")

            placeholder = (
                "Write your explanation for the Proof-of-Learning Gate..."
                if state["phase"] == "VERIFICATION"
                else "Type your answer or reasoning..."
            )
            if user_msg := st.chat_input(placeholder):
                run_graph_turn(action="chat", user_text=user_msg)

with right_col:
    st.subheader("Live Prerequisite Proof Graph")
    st.graphviz_chart(build_dag_dot(state), use_container_width=True)

    verified = sum(1 for n in state["nodes"].values() if n["status"] == "VERIFIED")
    resolved = sum(len(n["misconceptions_resolved"]) for n in state["nodes"].values())
    m1, m2, m3 = st.columns(3)
    m1.metric("Verified", f"{verified}/{len(NODE_ORDER)}")
    m2.metric("Gaps Fixed", resolved)
    m3.metric("Hints Used", state["telemetry"]["hints_used"])

    if state["last_rubric"]:
        with st.expander("Latest Gate Rubric Breakdown", expanded=True):
            r = state["last_rubric"]
            st.write(f"- **Conceptual Accuracy:** {r['conceptual_accuracy']}/1")
            st.write(f"- **Stoichiometric Rigor:** {r['stoichiometric_rigor']}/1")
            st.write(f"- **Transfer Clarity:** {r['transfer_clarity']}/1")

    with st.expander("Misconception Resolution Log", expanded=False):
        any_logged = False
        for nid in NODE_ORDER:
            for item in state["nodes"][nid]["misconceptions_resolved"]:
                any_logged = True
                st.success(f"**{CHEMISTRY_DAG[nid].title}:** {item}")
        if not any_logged:
            st.caption("Resolved misconceptions will appear here once verified.")

    st.download_button(
        "Download Proof-of-Learning Receipt (HTML)",
        data=build_receipt_html(state),
        file_name=f"prooftutor_receipt_{state['session_id']}.html",
        mime="text/html",
        use_container_width=True,
    )
