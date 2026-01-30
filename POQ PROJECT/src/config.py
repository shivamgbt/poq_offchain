# Stake rules
HIGH_REP_THRESHOLD = 85.0
MIN_STAKE_HIGH_REP = 7
MIN_STAKE_LOW_REP = 5
MAX_STAKE = 10

# Reputation dynamics (only applied when we settle)
REP_INC_CORRECT = 0.3
REP_DEC_INCORRECT = 0.8

# Confidence threshold
CONFIDENCE_THRESHOLD = 0.60

# Minimum valid submissions required to decide
MIN_VALID_SUBMISSIONS = 3

# Redemption
REDEEM_THRESHOLD = 1000.0

def reward_multiplier(stake: int) -> float:
    # 1.0 .. 1.5
    return 1.0 + (stake / 10.0) * 0.5
