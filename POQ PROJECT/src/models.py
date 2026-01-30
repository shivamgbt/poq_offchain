from dataclasses import dataclass, field, asdict
from typing import Literal, Dict
from datetime import datetime

Label = Literal["DOG", "CAT"]

def now_iso() -> str:
    return datetime.utcnow().isoformat()

@dataclass
class User:
    user_id: str
    pin: str
    role: str  # "user" or "admin"
    reputation: float
    balance: float

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class Item:
    item_id: str

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class Submission:
    item_id: str
    user_id: str
    label: Label
    stake: int
    ts: str = field(default_factory=now_iso)

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class Decision:
    item_id: str
    accepted_label: Label
    total_stake: int
    stake_by_label: Dict[Label, int]
    confidence: float
    decided_at: str = field(default_factory=now_iso)

    def to_dict(self) -> dict:
        return asdict(self)
