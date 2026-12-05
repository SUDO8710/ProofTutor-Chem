from copy import deepcopy
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from core.curriculum import CHEMISTRY_DAG, NODE_ORDER
from core.state import TutorState, MisconceptionAnalysis, ProofEvaluation
from core.llm_client import invoke_text_with_fallback, invoke_structured_with_fallback

MODALITIES = ["Everyday Analogy (Cooking/Sandwiches)", "Step-by-Step Math", "Visual Particle Model"]


def _format_recent_history(history: list, max_turns: int = 6) -> str:
    recent = history[-max_turns:]
    return "\n".join(f"{m['role'].upper()}: {m['content']}" for m in recent)


def build_tutor_graph(api_key: str, checkpointer: MemorySaver):
    def route_entry(state: TutorState) -> str:
        if state["action"] == "switch_modality":
            return "socratic_tutor"
        if state["action"] == "start_gate":
            return "generate_verification_gate"
        if state["phase"] == "VERIFICATION":
            return "evaluate_proof"
        return "diagnose_misconception"

    def diagnose_misconception(state: TutorState) -> dict:
        node = CHEMISTRY_DAG[state["current_node_id"]]
        nodes = deepcopy(state["nodes"])
        telemetry = deepcopy(state["telemetry"])
        telemetry["turns_taken"] += 1

        history = list(state["chat_history"])
        history.append({"role": "user", "content": state["user_input"]})

        catalog_str = "\n".join(f"- {k}: {v}" for k, v in node.common_misconceptions.items())
        prompt = [
            SystemMessage(
                content=(
                    "You are a strict High School Chemistry misconception classifier. "
                    "Analyze the student's latest answer against the learning objective and misconception catalog. "
                    "Set ready_for_verification_gate=True ONLY if the student solved the practice problem accurately "
                    "with sound reasoning."
                )
            ),
            HumanMessage(
                content=(
                    f"Topic: {node.title}\nObjective: {node.objective}\n"
                    f"Known Misconceptions:\n{catalog_str}\n\n"
                    f"Recent Conversation:\n{_format_recent_history(history)}\n\n"
                    f"Latest Student Answer: {state['user_input']}"
                )
            ),
        ]

        analysis = invoke_structured_with_fallback(api_key, MisconceptionAnalysis, prompt, prefer_lite=True)
        node_prog = nodes[state["current_node_id"]]
        hint_level = state["hint_level"]

        if analysis.ready_for_verification_gate:
            if node_prog["active_misconception"] and node_prog["active_misconception"] not in node_prog["misconceptions_resolved"]:
                node_prog["misconceptions_resolved"].append(node_prog["active_misconception"])
            node_prog["active_misconception"] = None
            node_prog["status"] = "ACTIVE"
        elif analysis.misconception_tag != "none" or not analysis.understood_current_step:
            tag = analysis.misconception_tag if analysis.misconception_tag != "none" else "conceptual_gap"
            node_prog["active_misconception"] = f"{tag}: {analysis.misconception_summary}".strip(": ")
            node_prog["status"] = "MISCONCEPTION_FLAGGED"
            hint_level = min(3, hint_level + 1)
            telemetry["hints_used"] += 1
        else:
            node_prog["status"] = "ACTIVE"

        return {
            "nodes": nodes,
            "hint_level": hint_level,
            "chat_history": history,
            "telemetry": telemetry,
            "phase": "VERIFICATION" if analysis.ready_for_verification_gate else "TUTORING",
        }

    def route_after_diagnosis(state: TutorState) -> str:
        if state["phase"] == "VERIFICATION":
            return "generate_verification_gate"
        return "socratic_tutor"

    def socratic_tutor(state: TutorState) -> dict:
        node = CHEMISTRY_DAG[state["current_node_id"]]
        telemetry = deepcopy(state["telemetry"])
        history = list(state["chat_history"])
        modality = state["modality"]

        if state["action"] == "switch_modality":
            idx = MODALITIES.index(modality) if modality in MODALITIES else 0
            modality = MODALITIES[(idx + 1) % len(MODALITIES)]
            telemetry["modality_switches"] += 1
            history.append({"role": "user", "content": f"[Requested new explanation style: {modality}]"})

        hint_rules = {
            0: "Ask a guiding question to probe their starting intuition.",
            1: "Tier 1 Hint: Give a gentle conceptual nudge pointing to the flaw without solving it.",
            2: "Tier 2 Hint: Reframe using a concrete real-world analogy (e.g., making sandwiches/recipes).",
            3: "Tier 3 Hint: Show the first half of the setup only, and ask the student to complete the final step.",
        }
        active_gap = state["nodes"][state["current_node_id"]]["active_misconception"] or "None detected"

        messages = [
            SystemMessage(
                content=(
                    f"You are ProofTutor, a Socratic High School Chemistry tutor.\n"
                    f"Language: {state['language']} (use natural local idioms if non-English/Hinglish).\n"
                    f"Level: {state['complexity_level']}.\n"
                    f"Teaching Modality: {modality}.\n"
                    f"Hint Rule: {hint_rules.get(state['hint_level'], hint_rules[3])}\n\n"
                    "STRICT PEDAGOGICAL RULES:\n"
                    "1. Never dump the complete final answer.\n"
                    "2. Keep replies under 130 words and end with ONE focused question.\n"
                    "3. Directly address the active misconception if present."
                )
            ),
            HumanMessage(
                content=(
                    f"Current Node: {node.title} ({node.objective})\n"
                    f"Active Misconception: {active_gap}\n"
                    f"Conversation so far:\n{_format_recent_history(history)}"
                )
            ),
        ]

        reply = invoke_text_with_fallback(api_key, messages, temperature=0.4)
        history.append({"role": "assistant", "content": reply})

        return {
            "modality": modality,
            "chat_history": history,
            "telemetry": telemetry,
            "action": "chat",
        }

    def generate_verification_gate(state: TutorState) -> dict:
        node = CHEMISTRY_DAG[state["current_node_id"]]
        history = list(state["chat_history"])

        messages = [
            SystemMessage(
                content=(
                    f"Generate a concise Proof-of-Learning Verification Gate in {state['language']} "
                    f"at {state['complexity_level']} level. Ask a fresh transfer problem or Feynman teach-back "
                    "that proves true understanding (not memorization). Keep it under 90 words."
                )
            ),
            HumanMessage(
                content=(
                    f"Topic: {node.title}\nObjective: {node.objective}\n"
                    f"Reference Seed: {node.verification_seed}"
                )
            ),
        ]

        gate_question = invoke_text_with_fallback(api_key, messages, temperature=0.35)
        formatted = f"### Proof-of-Learning Gate: {node.title}\n\n{gate_question}\n\n*Explain your reasoning clearly to unlock the next node.*"
        history.append({"role": "assistant", "content": formatted})

        return {
            "phase": "VERIFICATION",
            "verification_prompt": gate_question,
            "chat_history": history,
            "action": "chat",
        }

    def evaluate_proof(state: TutorState) -> dict:
        node = CHEMISTRY_DAG[state["current_node_id"]]
        nodes = deepcopy(state["nodes"])
        telemetry = deepcopy(state["telemetry"])
        history = list(state["chat_history"])

        telemetry["turns_taken"] += 1
        telemetry["gates_attempted"] += 1
        history.append({"role": "user", "content": state["user_input"]})

        messages = [
            SystemMessage(
                content=(
                    "You are a strict High School Chemistry Mastery Evaluator. "
                    "Grade the learner's Proof-of-Learning submission on 3 binary criteria "
                    "(conceptual_accuracy, stoichiometric_rigor, transfer_clarity). "
                    f"Write feedback in {state['language']}."
                )
            ),
            HumanMessage(
                content=(
                    f"Topic: {node.title}\nObjective: {node.objective}\n"
                    f"Verification Prompt: {state['verification_prompt']}\n"
                    f"Student Submission: {state['user_input']}"
                )
            ),
        ]

        result = invoke_structured_with_fallback(api_key, ProofEvaluation, messages, prefer_lite=False)
        total_score = result.conceptual_accuracy + result.stoichiometric_rigor + result.transfer_clarity
        passed = result.passed and total_score >= 2

        node_prog = nodes[state["current_node_id"]]
        node_prog["verification_score"] = total_score

        if passed:
            telemetry["gates_passed"] += 1
            if node_prog["active_misconception"] and node_prog["active_misconception"] not in node_prog["misconceptions_resolved"]:
                node_prog["misconceptions_resolved"].append(node_prog["active_misconception"])
            node_prog["active_misconception"] = None
            node_prog["status"] = "VERIFIED"

            curr_idx = NODE_ORDER.index(state["current_node_id"])
            if curr_idx + 1 < len(NODE_ORDER):
                next_id = NODE_ORDER[curr_idx + 1]
                nodes[next_id]["status"] = "ACTIVE"
                next_node = CHEMISTRY_DAG[next_id]
                msg = (
                    f"**Verified ({total_score}/3)!** {result.feedback}\n\n"
                    f"---\n**Unlocked Next Node: {next_node.title}**\n\n{next_node.starter_problem}"
                )
                history.append({"role": "assistant", "content": msg})
                return {
                    "nodes": nodes,
                    "current_node_id": next_id,
                    "phase": "TUTORING",
                    "hint_level": 0,
                    "verification_prompt": "",
                    "last_rubric": result.model_dump(),
                    "chat_history": history,
                    "telemetry": telemetry,
                }
            else:
                msg = (
                    f"**Mastery Complete ({total_score}/3)!** {result.feedback}\n\n"
                    "You have verified every node in **Stoichiometry & Limiting Reactants**. "
                    "Download your **Proof-of-Learning Receipt** from the right panel."
                )
                history.append({"role": "assistant", "content": msg})
                return {
                    "nodes": nodes,
                    "phase": "COMPLETED",
                    "hint_level": 0,
                    "last_rubric": result.model_dump(),
                    "chat_history": history,
                    "telemetry": telemetry,
                }
        else:
            node_prog["status"] = "MISCONCEPTION_FLAGGED"
            if result.remaining_gap != "none":
                node_prog["active_misconception"] = result.remaining_gap
            msg = (
                f"**Not Verified Yet ({total_score}/3).** {result.feedback}\n\n"
                "Let's close this gap before retrying the gate. What part felt trickiest?"
            )
            history.append({"role": "assistant", "content": msg})
            return {
                "nodes": nodes,
                "phase": "TUTORING",
                "hint_level": min(3, state["hint_level"] + 1),
                "last_rubric": result.model_dump(),
                "chat_history": history,
                "telemetry": telemetry,
            }

    workflow = StateGraph(TutorState)
    workflow.add_node("diagnose_misconception", diagnose_misconception)
    workflow.add_node("socratic_tutor", socratic_tutor)
    workflow.add_node("generate_verification_gate", generate_verification_gate)
    workflow.add_node("evaluate_proof", evaluate_proof)

    workflow.set_conditional_entry_point(
        route_entry,
        {
            "diagnose_misconception": "diagnose_misconception",
            "socratic_tutor": "socratic_tutor",
            "generate_verification_gate": "generate_verification_gate",
            "evaluate_proof": "evaluate_proof",
        },
    )
    workflow.add_conditional_edges(
        "diagnose_misconception",
        route_after_diagnosis,
        {
            "generate_verification_gate": "generate_verification_gate",
            "socratic_tutor": "socratic_tutor",
        },
    )
    workflow.add_edge("socratic_tutor", END)
    workflow.add_edge("generate_verification_gate", END)
    workflow.add_edge("evaluate_proof", END)

    return workflow.compile(checkpointer=checkpointer)
