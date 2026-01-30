import json
from datetime import datetime
from typing import Any, Dict, List

def append_event(ledger_path: str, event_type: str, payload: Dict[str, Any]) -> None:
    record = {"ts": datetime.utcnow().isoformat(), "type": event_type, "payload": payload}
    with open(ledger_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

def read_events(ledger_path: str) -> List[dict]:
    try:
        with open(ledger_path, "r", encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    except FileNotFoundError:
        return []
