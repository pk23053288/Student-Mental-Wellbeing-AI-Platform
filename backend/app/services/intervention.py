INTERVENTIONS = {
    "critical": [
        "Immediate counselor escalation + parent/teacher notification",
        "Same-day wellness check call",
        "Reduce academic load for 24-48 hours",
    ],
    "high": [
        "Guided breathing + counselor appointment recommendation",
        "Sleep recovery plan and screen-time reduction",
        "Teacher mentor check-in",
    ],
    "moderate": [
        "10-minute mindfulness exercise",
        "Physical activity micro-plan",
        "Study schedule restructuring",
    ],
    "low": [
        "Positive reinforcement and continue routine",
        "Maintain healthy sleep and activity habits",
    ],
}

def recommend_intervention(risk_tier: str, mood_state: str, previous_intervention: str = "none") -> str:
    tier = risk_tier.lower()
    choices = INTERVENTIONS.get(tier, INTERVENTIONS["moderate"])
    mood = mood_state.lower()
    if tier in {"critical", "high"}:
        if "sad" in mood or "depress" in mood:
            return choices[0]
        if "angry" in mood or "panic" in mood:
            return choices[1]
    for c in choices:
        if c.lower() != previous_intervention.lower():
            return c
    return choices[0]
