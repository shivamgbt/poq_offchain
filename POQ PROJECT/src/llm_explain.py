import os
from typing import Dict, Any, Optional, List

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage


# --- Project "rules context" (keep synced with src/config.py) ---
PROJECT_RULES = """\
PoQ Engine (Off-chain) - Project Rules
- Inputs: users.json, items.json, submissions.json (batch mode: collect submissions first, then run consensus once)
- Stake validation:
  * If reputation >= 85.0 => min stake = 7
  * Else => min stake = 5
  * max stake = 10
- Consensus: stake-weighted (sum stake per label; highest total stake wins)
- Confidence: winning_stake / total_stake
- Decision finalization:
  * If confidence >= 0.60 and valid submissions >= 3 => FINAL, settle rewards/penalties
  * If confidence < 0.60 OR not enough valid submissions => PENDING (human review suggested), do NOT settle
- Incentives (only for valid submissions and only when FINAL):
  * WIN: token reward = stake * (1.0 + (stake/10)*0.5), reputation +0.3
  * LOSE: token slashed = -stake, reputation -0.8
- Ledger: append-only audit trail (SUBMISSIONS, SUBMISSION_REJECTED, DECISION, SETTLEMENT, HUMAN_REVIEW_SUGGESTED, etc.)
"""


def _status(why: Dict[str, Any]) -> str:
    # In your current query.py, human_review_suggested True implies pending
    return "PENDING" if why.get("human_review_suggested") else "FINAL"


def _safe_len(x) -> int:
    try:
        return len(x)
    except Exception:
        return 0


def format_result_card(why: Dict[str, Any]) -> str:
    """
    Deterministic (non-LLM) pretty output for an item.
    """
    decision = why.get("decision") or {}
    payouts = why.get("payouts") or []
    rejected = why.get("rejected_submissions") or []
    status = _status(why)

    accepted_label = decision.get("accepted_label")
    confidence = decision.get("confidence")
    stake_by_label = decision.get("stake_by_label") or {}
    total_stake = decision.get("total_stake")

    lines = []
    lines.append(f"Item: {why.get('item_id')} | Project: {why.get('project_id')}")
    lines.append(f"Status: {status}")

    if accepted_label is None:
        # No decision exists
        lines.append("Decision: (none) — likely no submissions or not enough valid submissions.")
    else:
        lines.append(f"Decision: {accepted_label}")
        lines.append(f"Stake totals: {stake_by_label}  (total={total_stake})")
        if confidence is not None:
            lines.append(f"Confidence: {round(float(confidence), 4)}  (winning_stake / total_stake)")

    if why.get("human_review_suggested"):
        lines.append(f"Review reason: {why.get('review_reason')}")

    if rejected:
        lines.append(f"Rejected submissions: {_safe_len(rejected)}")
        for r in rejected[:10]:
            lines.append(f"  - {r.get('user_id')} {r.get('label')} stake={r.get('stake')} | {r.get('reason')}")
        if len(rejected) > 10:
            lines.append(f"  ... {len(rejected)-10} more")

    if payouts:
        lines.append(f"Payouts: {_safe_len(payouts)}")
        for p in payouts[:10]:
            lines.append(
                f"  - {p.get('user_id')}: {p.get('outcome')} "
                f"(label={p.get('label')}, stake={p.get('stake')}) "
                f"token_delta={p.get('token_delta')} rep_delta={p.get('rep_delta')}"
            )
        if len(payouts) > 10:
            lines.append(f"  ... {len(payouts)-10} more")
    else:
        # If FINAL but no payouts, mention it
        if status == "FINAL" and accepted_label is not None:
            lines.append("Payouts: none found in ledger (did you run batch after submissions?)")
        elif status == "PENDING":
            lines.append("Payouts: not settled (pending / needs more signal).")

    return "\n".join(lines)


def _get_llm(model: str) -> ChatOpenAI:
    api_key = os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("GROQ_BASE_URL") or os.getenv("OPENAI_BASE_URL")

    if not api_key:
        raise RuntimeError("Missing GROQ_API_KEY (or OPENAI_API_KEY) in environment.")

    return ChatOpenAI(
        model=model,
        temperature=0.2,
        api_key=api_key,
        base_url=base_url,
    )


def answer_item_question(
    why: Dict[str, Any],
    question: str,
    model: str = "llama-3.1-8b-instant",
) -> str:
    """
    Free-text Q&A grounded on THIS project's rules + THIS item's ledger-derived facts.
    """
    llm = _get_llm(model)

    decision = why.get("decision") or {}
    payload = {
        "project_rules": PROJECT_RULES,
        "item_facts": {
            "project_id": why.get("project_id"),
            "item_id": why.get("item_id"),
            "status": _status(why),
            "decision": decision,
            "rejected_submissions": why.get("rejected_submissions") or [],
            "payouts": why.get("payouts") or [],
            "all_submissions": why.get("all_submissions") or [],
            "review_reason": why.get("review_reason"),
        },
        "deterministic_result_card": format_result_card(why),
    }

    system = SystemMessage(content=(
        "You are the assistant for THIS PoQ project. You must answer using ONLY:\n"
        "1) the project's rules, and\n"
        "2) the item's facts and ledger-derived data provided.\n"
        "Do NOT invent image content.\n"
        "\n"
        "When user asks for 'result'/'summary'/'show me output', output the deterministic_result_card exactly.\n"
        "When user asks 'why', explain: stake totals -> winning label -> confidence -> FINAL/PENDING -> rejected/payouts.\n"
        "When user asks about rewards, summarize payouts.\n"
        "Keep answers clear and complete."
    ))

    user = HumanMessage(content=(
        f"User question: {question}\n\n"
        f"DATA (do not invent beyond this):\n{payload}"
    ))

    return llm.invoke([system, user]).content


def answer_general_question(
    question: str,
    model: str = "llama-3.1-8b-instant",
) -> str:
    """
    General project Q&A (rules + how system works).
    """
    llm = _get_llm(model)

    system = SystemMessage(content=(
        "You are the assistant for THIS PoQ project.\n"
        "Use ONLY the project rules context provided. Keep it practical.\n"
        "If the user asks about a specific item result, ask them for an item id like img_001."
    ))

    user = HumanMessage(content=(
        f"Question: {question}\n\n"
        f"Project rules:\n{PROJECT_RULES}"
    ))

    return llm.invoke([system, user]).content
