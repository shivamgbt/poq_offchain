from collections import defaultdict
from typing import Dict, List
from .models import Submission, Decision, Label
from .config import HIGH_REP_THRESHOLD, MIN_STAKE_HIGH_REP, MIN_STAKE_LOW_REP, MAX_STAKE

def validate_stake(stake: int, reputation: float) -> None:
    if stake > MAX_STAKE:
        raise ValueError(f"Stake {stake} exceeds MAX_STAKE {MAX_STAKE}")

    min_stake = MIN_STAKE_HIGH_REP if reputation >= HIGH_REP_THRESHOLD else MIN_STAKE_LOW_REP
    if stake < min_stake:
        raise ValueError(f"Stake {stake} is below min_stake {min_stake} for reputation {reputation}")

def decide(valid_submissions: List[Submission]) -> Decision:
    item_id = valid_submissions[0].item_id
    stake_by_label: Dict[Label, int] = defaultdict(int)
    total = 0

    for s in valid_submissions:
        stake_by_label[s.label] += s.stake
        total += s.stake

    accepted_label = max(stake_by_label.keys(), key=lambda k: stake_by_label[k])
    confidence = (stake_by_label[accepted_label] / total) if total else 0.0

    return Decision(
        item_id=item_id,
        accepted_label=accepted_label,
        total_stake=total,
        stake_by_label=dict(stake_by_label),
        confidence=confidence,
    )
