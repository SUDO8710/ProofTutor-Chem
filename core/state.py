from typing import Dict, List, Literal, Optional, TypedDict
from pydantic import BaseModel, Field


class MisconceptionAnalysis(BaseModel):
    understood_current_step: bool = Field(
        description="True if the learner demonstrated correct understanding of the current step."
    )
    ready_for_verification_gate: bool = Field(
        description="True only if the learner has solved the core concept well enough to take the Proof-of-Learning Gate."
    )
    misconception_tag: str = Field(
        description="Short snake_case tag from the node's misconception catalog, or 'none' if no misconception."
    )
    misconception_summary: str = Field(
        description="One concise sentence explaining what the learner confused, or empty string if none."
    )


class ProofEvaluation(BaseModel):
    passed: bool = Field(
        description="True only if total score >= 2 out of 3 and there are no major conceptual errors."
    )
    conceptual_accuracy: int = Field(ge=0, le=1, description="1 if core chemistry principle is accurate, else 0.")
    stoichiometric_rigor: int = Field(ge=0, le=1, description="1 if math/coefficients/units are sound, else 0.")
    transfer_clarity: int = Field(ge=0, le=1, description="1 if learner explained the 'why' clearly, else 0.")
    feedback: str = Field(
        description="Direct, encouraging rubric feedback in the learner's chosen language."
    )
    remaining_gap: str = Field(
        description="Specific misconception still present if failed, or 'none' if passed."
    )


class NodeProgress(TypedDict):
    status: Literal["LOCKED", "ACTIVE", "MISCONCEPTION_FLAGGED", "VERIFIED"]
    diagnostic_passed: bool
    verification_score: int
    misconceptions_resolved: List[str]
    active_misconception: Optional[str]


class Telemetry(TypedDict):
    turns_taken: int
    hints_used: int
    modality_switches: int
    gates_attempted: int
    gates_passed: int


class TutorState(TypedDict):
    session_id: str
    phase: Literal["DIAGNOSTIC", "TUTORING", "VERIFICATION", "COMPLETED"]
    action: Literal["chat", "switch_modality", "start_gate"]
    language: str
    complexity_level: str
    modality: str
    current_node_id: str
    hint_level: int
    user_input: str
    verification_prompt: str
    last_rubric: Optional[Dict]
    nodes: Dict[str, NodeProgress]
    chat_history: List[Dict[str, str]]
    telemetry: Telemetry
