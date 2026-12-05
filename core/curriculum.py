from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class CurriculumNode:
    id: str
    title: str
    short_label: str
    objective: str
    prerequisites: List[str]
    common_misconceptions: Dict[str, str]
    starter_problem: str
    verification_seed: str


CHEMISTRY_DAG: Dict[str, CurriculumNode] = {
    "node_1_moles": CurriculumNode(
        id="node_1_moles",
        title="Moles & Molar Mass",
        short_label=r"1. Moles &\nMolar Mass",
        objective="Convert between mass in grams and moles using molecular molar mass.",
        prerequisites=[],
        common_misconceptions={
            "atomic_number_as_mass": "Used atomic number instead of atomic mass from the periodic table.",
            "ignored_subscripts": "Forgot to multiply atomic mass by subscripts (e.g., treating O2 as 16 g/mol instead of 32 g/mol).",
            "inverted_conversion": "Multiplied grams by molar mass instead of dividing grams by molar mass.",
        },
        starter_problem=(
            r"You have **36 grams of water ($H_2O$)**. "
            r"Given $H \approx 1\text{ g/mol}$ and $O \approx 16\text{ g/mol}$, "
            r"how many moles of water do you have? Show your thinking."
        ),
        verification_seed="Convert 88 g of CO2 (C=12, O=16) to moles and explain why you divide rather than multiply.",
    ),
    "node_2_balancing": CurriculumNode(
        id="node_2_balancing",
        title="Balancing Chemical Equations",
        short_label=r"2. Balancing\nEquations",
        objective="Apply conservation of mass by adjusting stoichiometric coefficients only.",
        prerequisites=["node_1_moles"],
        common_misconceptions={
            "changed_subscripts": "Altered chemical subscripts instead of coefficients, changing the identity of the molecule.",
            "missed_coefficient_distribution": "Forgot that a coefficient multiplies every atom inside the formula.",
        },
        starter_problem=(
            "Balance this combustion-style reaction without changing the chemical formulas:\n\n"
            r"$$\_\,H_2 + \_\,O_2 \rightarrow \_\,H_2O$$" + "\n\n"
            "What coefficients go in the blanks, and why can't we just write $H_2O_2$?"
        ),
        verification_seed="Balance Fe + O2 -> Fe2O3 and explain in your own words why subscripts stay locked.",
    ),
    "node_3_mole_ratios": CurriculumNode(
        id="node_3_mole_ratios",
        title="Mole-to-Mole Ratios",
        short_label=r"3. Mole-to-Mole\nRatios",
        objective="Use balanced coefficients to predict moles of product from moles of reactant.",
        prerequisites=["node_2_balancing"],
        common_misconceptions={
            "gram_ratio_confusion": "Applied coefficients directly to grams instead of moles.",
            "inverted_ratio": "Flipped the target-to-given mole ratio fraction.",
        },
        starter_problem=(
            r"Using the balanced equation $N_2 + 3H_2 \rightarrow 2NH_3$, "
            r"if you react **6 moles of $H_2$** with plenty of $N_2$, "
            r"how many moles of ammonia ($NH_3$) are produced?"
        ),
        verification_seed="For 2H2 + O2 -> 2H2O, explain why 5 moles of O2 produce 10 moles of H2O, and why the same 1:2 shortcut fails if given in grams.",
    ),
    "node_4_limiting": CurriculumNode(
        id="node_4_limiting",
        title="Limiting Reactant & Yield",
        short_label=r"4. Limiting\nReactant",
        objective="Identify which reactant runs out first using moles and stoichiometric coefficients.",
        prerequisites=["node_3_mole_ratios"],
        common_misconceptions={
            "smaller_mass_is_limiting": "Assumed the reactant with fewer grams is automatically the limiting reactant.",
            "ignored_coefficients_in_comparison": "Compared raw moles directly without dividing by balanced coefficients.",
        },
        starter_problem=(
            r"Consider $2H_2 + O_2 \rightarrow 2H_2O$. "
            r"You mix **4 grams of $H_2$** (molar mass $2\text{ g/mol}$) with **32 grams of $O_2$** (molar mass $32\text{ g/mol}$)." + "\n\n"
            "Which reactant runs out first—or do they both run out together? Explain your reasoning."
        ),
        verification_seed="In N2 + 3H2 -> 2NH3, you have 2 moles N2 and 4 moles H2. Identify the limiting reactant and explain to a classmate why 2 moles N2 is NOT the limiting reactant even though 2 < 4.",
    ),
}

NODE_ORDER = [
    "node_1_moles",
    "node_2_balancing",
    "node_3_mole_ratios",
    "node_4_limiting",
]

DIAGNOSTIC_QUESTIONS = [
    {
        "node_id": "node_1_moles",
        "question": "1. What is the molar mass of $O_2$ if one oxygen atom has an atomic mass of 16 g/mol?",
        "options": ["8 g/mol", "16 g/mol", "32 g/mol", "Not sure"],
        "correct": "32 g/mol",
    },
    {
        "node_id": "node_2_balancing",
        "question": r"2. To balance $H_2 + O_2 \rightarrow H_2O$, which action is chemically valid?",
        "options": [
            "Change $H_2O$ to $H_2O_2$",
            "Place coefficients in front of $H_2$ and $H_2O$",
            "Remove one $O$ from $O_2$",
            "Not sure",
        ],
        "correct": "Place coefficients in front of $H_2$ and $H_2O$",
    },
    {
        "node_id": "node_4_limiting",
        "question": "3. If you mix 10 g of Reactant A and 50 g of Reactant B, is Reactant A guaranteed to run out first?",
        "options": [
            "Yes, smaller mass always runs out first",
            "No, it depends on molar masses and balanced coefficients",
            "Only if the reaction is exothermic",
            "Not sure",
        ],
        "correct": "No, it depends on molar masses and balanced coefficients",
    },
]
