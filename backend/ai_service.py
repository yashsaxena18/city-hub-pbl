import re
from datetime import datetime, timezone
from typing import Dict, Any, List

KEYWORDS = [
    ("Drainage & Sewage", "drainage", "Critical", ["manhole", "sewage", "sewer", "gutter overflow", "drain overflow"]),
    ("Water Supply", "water", "High", ["pipeline", "water leak", "burst pipe", "no water", "contaminated water"]),
    ("Road Damage", "road", "High", ["pothole", "caved in", "sinkhole", "footpath", "asphalt", "crater"]),
    ("Traffic Signal", "traffic", "High", ["traffic light", "signal not working", "blinking red", "signal down"]),
    ("Streetlight", "electrical", "Medium", ["streetlight", "dark stretch", "pole sparking", "street light"]),
    ("Garbage Collection", "waste", "Medium", ["garbage", "trash", "overflowing bin", "debris", "waste dump"]),
    ("Environmental Hazard", "environment", "Medium", ["tree fall", "chemical smell", "oil spill", "open burning"]),
    ("Public Infrastructure", "infrastructure", "Low", ["broken bench", "railing", "bus stop glass", "park gate"]),
]

def assess_text(title: str, description: str) -> Dict[str, Any]:
    text = f"{title} {description}".lower()
    matched = None
    signals: List[str] = []

    for cat, dept, prio, words in KEYWORDS:
        hits = [w for w in words if re.search(r"\b" + re.escape(w) + r"\b", text)]
        if hits:
            signals.extend(hits)
            if not matched:
                matched = (cat, dept, prio)

    if not matched:
        matched = ("Public Infrastructure", "infrastructure", "Medium")

    cat, dept, prio = matched
    return {
        "category": cat,
        "departmentId": dept,
        "priority": prio,
        "signals": signals[:4] if signals else ["keyword-heuristics"],
        "explanation": f"Detected operational signals: {', '.join(signals[:3]) if signals else 'general inquiry'}." if signals else "Classified via default civic triage heuristics.",
        "at": datetime.now(timezone.utc).isoformat(),
        "review": "Pending"
    }

