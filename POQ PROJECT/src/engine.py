import json
import os
from typing import Dict, List
from .models import User, Item, Submission
from .projects import project_paths
from .ledger import append_event
from .consensus import validate_stake, decide
from .incentives import settle
from .config import MIN_VALID_SUBMISSIONS, CONFIDENCE_THRESHOLD

USERS_PATH = "data/users.json"

def load_users() -> Dict[str, User]:
    with open(USERS_PATH, "r", encoding="utf-8") as f:
        users_list = json.load(f)
    return {u["user_id"]: User(**u) for u in users_list}

def save_users(users: Dict[str, User]) -> None:
    with open(USERS_PATH, "w", encoding="utf-8") as f:
        json.dump([u.to_dict() for u in users.values()], f, indent=2)

def load_items(items_path: str) -> List[Item]:
    with open(items_path, "r", encoding="utf-8") as f:
        items_list = json.load(f)
    return [Item(**it) for it in items_list]

def load_submissions(submissions_path: str) -> Dict[str, List[Submission]]:
    with open(submissions_path, "r", encoding="utf-8") as f:
        batches = json.load(f)

    out: Dict[str, List[Submission]] = {}
    for b in batches:
        item_id = b["item_id"]
        out[item_id] = [
            Submission(item_id=item_id, user_id=s["user_id"], label=s["label"], stake=s["stake"])
            for s in b["submissions"]
        ]
    return out

def write_json(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)

def run_batch(project_id: str) -> None:
    paths = project_paths(project_id)
    os.makedirs(os.path.dirname(paths["ledger"]), exist_ok=True)

    users = load_users()
    items = load_items(paths["items"])
    subs_by_item = load_submissions(paths["submissions"])

    final_results = {}
    needs_more_signal = {}

    append_event(paths["ledger"], "BATCH_STARTED", {"project_id": project_id, "items_count": len(items)})

    for it in items:
        item_id = it.item_id
        raw = subs_by_item.get(item_id, [])

        if not raw:
            append_event(paths["ledger"], "ITEM_SKIPPED", {"project_id": project_id, "item_id": item_id, "reason": "No submissions"})
            continue

        valid: List[Submission] = []
        rejected: List[dict] = []

        for s in raw:
            if s.user_id not in users:
                rejected.append({**s.to_dict(), "reason": "Unknown user_id"})
                continue
            try:
                validate_stake(s.stake, users[s.user_id].reputation)
                valid.append(s)
            except ValueError as e:
                rejected.append({**s.to_dict(), "reason": str(e)})

        append_event(paths["ledger"], "SUBMISSIONS", {"project_id": project_id, "item_id": item_id, "submissions": [s.to_dict() for s in raw]})
        if rejected:
            append_event(paths["ledger"], "SUBMISSION_REJECTED", {"project_id": project_id, "item_id": item_id, "rejected": rejected})

        if len(valid) < MIN_VALID_SUBMISSIONS:
            append_event(paths["ledger"], "HUMAN_REVIEW_SUGGESTED", {
                "project_id": project_id,
                "item_id": item_id,
                "reason": "not_enough_valid_submissions",
                "valid_count": len(valid),
                "rejected_count": len(rejected)
            })
            needs_more_signal[item_id] = {
                "label": None,
                "confidence": 0.0,
                "stake_by_label": {},
                "reason": "not_enough_valid_submissions",
                "suggestion": "collect_more_submissions"
            }
            continue

        decision = decide(valid)
        append_event(paths["ledger"], "DECISION", {**decision.to_dict(), "project_id": project_id})

        record = {
            "label": decision.accepted_label,
            "confidence": round(decision.confidence, 4),
            "stake_by_label": decision.stake_by_label
        }

        # Low confidence => do NOT settle; push to needs_more_signal
        if decision.confidence < CONFIDENCE_THRESHOLD:
            append_event(paths["ledger"], "HUMAN_REVIEW_SUGGESTED", {
                "project_id": project_id,
                "item_id": item_id,
                "reason": "confidence_below_threshold",
                "confidence": decision.confidence,
                "threshold": CONFIDENCE_THRESHOLD
            })
            needs_more_signal[item_id] = {
                **record,
                "reason": "confidence_below_threshold",
                "threshold": CONFIDENCE_THRESHOLD,
                "suggestion": "collect_more_submissions"
            }
            continue

        # Confident => settle + publish to results.json
        payouts = settle(valid, decision, users)
        append_event(paths["ledger"], "SETTLEMENT", {"project_id": project_id, "item_id": item_id, "payouts": payouts})
        final_results[item_id] = record

    write_json(paths["results"], final_results)
    write_json(paths["needs_more_signal"], needs_more_signal)

    append_event(paths["ledger"], "RESULTS_WRITTEN", {
        "project_id": project_id,
        "results_path": paths["results"],
        "needs_more_signal_path": paths["needs_more_signal"],
        "final_count": len(final_results),
        "needs_more_signal_count": len(needs_more_signal)
    })

    save_users(users)
    append_event(paths["ledger"], "BATCH_COMPLETED", {"project_id": project_id})
