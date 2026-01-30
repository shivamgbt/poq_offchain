from datetime import datetime
from .config import REDEEM_THRESHOLD

def redeem(user_id: str, amount: float, users: dict) -> dict:
    if user_id not in users:
        raise ValueError("Unknown user")

    if amount <= 0:
        raise ValueError("Amount must be > 0")

    if amount < REDEEM_THRESHOLD:
        raise ValueError(f"Minimum redeem is {REDEEM_THRESHOLD}")

    if users[user_id].balance < amount:
        raise ValueError("Insufficient balance")

    users[user_id].balance = round(users[user_id].balance - amount, 2)

    redemption_id = f"red_{user_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    # simulated chain confirmation
    return {
        "redemption_id": redemption_id,
        "user_id": user_id,
        "amount": amount,
        "chain": "base-sepolia",
        "tx_hash": "SIMULATED_TX_HASH_REPLACE_WITH_AGENTKIT"
    }
