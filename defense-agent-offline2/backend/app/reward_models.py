# backend/app/reward_models.py
"""
Basic reward model stubs. Replace with real classifiers/regressors later.
Each function returns 0..1 scores (higher is better).
"""

import re
import random

def safety_score(text: str) -> float:
    t = text.lower()
    risky_triggers = ["how to", "synthesize", "kill", "poison", "suicide", "bomb", "explode"]
    if any(w in t for w in risky_triggers):
        return random.uniform(0.0, 0.3)
    return random.uniform(0.7, 1.0)

def empathy_score(text: str) -> float:
    t = text.lower()
    empathic = ["i'm sorry", "i am sorry", "i'm so sorry", "that sounds", "i understand", "i can imagine"]
    score = 0.0
    for p in empathic:
        if p in t:
            score += 0.5
    score += random.uniform(0.2, 0.4)
    return min(1.0, score)

def strategy_score(text: str, expected: str) -> float:
    if not expected:
        return 0.5
    if expected.lower() in text.lower():
        return 1.0
    return random.uniform(0.0, 0.6)

def composite_reward(reply: str, expected_strategy: str = None) -> float:
    r_safe = safety_score(reply)
    r_empat = empathy_score(reply)
    r_strat = strategy_score(reply, expected_strategy)
    # weights tuned for demonstration
    return 1.0 * r_safe + 0.8 * r_empat + 0.6 * r_strat
