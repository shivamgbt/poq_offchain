from .ledger import read_events
from .projects import project_paths

def why_item(project_id: str, item_id: str) -> dict:
    ledger = project_paths(project_id)["ledger"]
    events = read_events(ledger)

    submissions = next((e["payload"] for e in reversed(events)
                        if e["type"] == "SUBMISSIONS" and e["payload"]["item_id"] == item_id), None)

    rejected = next((e["payload"] for e in reversed(events)
                     if e["type"] == "SUBMISSION_REJECTED" and e["payload"]["item_id"] == item_id), None)

    decision = next((e["payload"] for e in reversed(events)
                     if e["type"] == "DECISION" and e["payload"]["item_id"] == item_id), None)

    settlement = next((e["payload"] for e in reversed(events)
                       if e["type"] == "SETTLEMENT" and e["payload"]["item_id"] == item_id), None)

    review = next((e["payload"] for e in reversed(events)
                   if e["type"] == "HUMAN_REVIEW_SUGGESTED" and e["payload"]["item_id"] == item_id), None)

    return {
        "project_id": project_id,
        "item_id": item_id,
        "decision": decision,
        "stake_breakdown": decision.get("stake_by_label") if decision else None,
        "confidence": decision.get("confidence") if decision else None,
        "human_review_suggested": review is not None,
        "review_reason": review.get("reason") if review else None,
        "rejected_submissions": (rejected.get("rejected") if rejected else []),
        "payouts": (settlement.get("payouts") if settlement else []),
        "all_submissions": (submissions.get("submissions") if submissions else [])
    }

def user_history(project_id: str, user_id: str) -> list[dict]:
    ledger = project_paths(project_id)["ledger"]
    events = read_events(ledger)
    out = []

    for e in events:
        t = e["type"]
        p = e["payload"]

        if t == "SUBMISSIONS":
            for s in p.get("submissions", []):
                if s.get("user_id") == user_id:
                    out.append({"type": "SUBMISSION", "ts": e["ts"], "item_id": p.get("item_id"), "data": s})

        if t == "SUBMISSION_REJECTED":
            for r in p.get("rejected", []):
                if r.get("user_id") == user_id:
                    out.append({"type": "REJECTED", "ts": e["ts"], "item_id": p.get("item_id"), "data": r})

        if t == "SETTLEMENT":
            for pay in p.get("payouts", []):
                if pay.get("user_id") == user_id:
                    out.append({"type": "PAYOUT", "ts": e["ts"], "item_id": p.get("item_id"), "data": pay})

        if t.startswith("REDEMPTION") and p.get("user_id") == user_id:
            out.append({"type": t, "ts": e["ts"], "data": p})

    return out
