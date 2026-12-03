"""Tunable settings. Edit these to change how stocks are scored."""

# Composite = weighted sum of the three sub-scores (each 0-100). Must sum to 1.
WEIGHTS = {"value": 0.35, "quality": 0.30, "analyst": 0.35}

# Metric -> direction. "low" means a lower value is better (cheaper / safer).
VALUE_METRICS = {
    "forward_pe": "low",
    "ev_ebitda": "low",
    "fcf_yield": "high",
    "peg": "low",
    "ps": "low",
}
# Multiples where a value <= 0 means losses: ranked as the most expensive.
NEGATIVE_IS_EXPENSIVE = {"forward_pe", "ev_ebitda", "peg", "ps"}

QUALITY_METRICS = {
    "roe": "high",
    "operating_margin": "high",
    "debt_to_equity": "low",
    "revenue_growth": "high",
    "eps_growth": "high",
    "next_fy_eps_growth": "high",
    "current_ratio": "high",
}

ANALYST_METRICS = {
    "rating_mean": "low",        # 1 = Strong Buy ... 5 = Strong Sell
    "upside_capped": "high",     # upside to mean target, capped
    "log_analysts": "high",      # log(1 + number of analysts)
}

UPSIDE_CAP = 0.60          # upside above 60% scores the same as 60%
MISSING_SCORE = 0.35       # percentile given to a missing metric (mild penalty)
MIN_SECTOR_SIZE = 8        # below this, rank against the whole universe

MIN_ANALYSTS = 5           # eligibility
TOP_PICK_MIN_UPSIDE = 0.15
TOP_PICK_MAX_RATING = 2.5

# Flags
DEEP_VALUE_SCORE = 80
HIGH_QUALITY_SCORE = 80
STRONG_BUY_MEAN = 1.5
BIG_UPSIDE = 0.25
EXTREME_UPSIDE = 1.00
DISAGREE_SPREAD = 0.80
HIGH_LEVERAGE_DE = 2.0
LEVERAGE_EXEMPT_SECTORS = {"Financials", "Real Estate", "Utilities"}
VALUE_TRAP_VALUE_SCORE = 70
VALUE_TRAP_EPS_DROP = -0.10

# Target trend: a change beyond this between the 365-day and recent averages counts as raised/cut.
TREND_THRESHOLD = 0.03

HISTORY_DAYS = 90
RUNS_TO_KEEP = 10
MAX_FAILURE_RATE = 0.50
