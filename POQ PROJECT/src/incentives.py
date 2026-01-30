from typing import Dict, List
from .models import Submission, Decision, User
from .config import REP_INC_CORRECT, REP_DEC_INCORRECT, reward_multiplier

def settle(valid_submissions: List[Submission], decision: Decision, users: Dict[str, User]) -> List[dict]:
    payouts: List[dict] = []

    for s in valid_submissions:
        u = users[s.user_id]
        if s.label == decision.accepted_label:
            token_delta = s.stake * reward_multiplier(s.stake)
            rep_delta = REP_INC_CORRECT
            outcome = "WIN"
        else:
            token_delta = -float(s.stake)
            rep_delta = -REP_DEC_INCORRECT
            outcome = "LOSE"

        token_delta = round(token_delta, 2)

        u.balance = round(u.balance + token_delta, 2)
        u.reputation = max(0.0, min(100.0, u.reputation + rep_delta))

        payouts.append({
            "item_id": s.item_id,
            "user_id": s.user_id,
            "label": s.label,
            "stake": s.stake,
            "outcome": outcome,
            "token_delta": token_delta,
            "rep_delta": rep_delta
        })

    return payouts
