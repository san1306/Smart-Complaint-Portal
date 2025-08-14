# Rule-based category and priority detection for demo/PoC.
KEYWORDS = {
    'Electrical': ['power','electric','light','wiring','socket','outage','short circuit','current','spark'],
    'Utilities': ['water','plumbing','leak','sewer','drainage','tap','supply'],
    'Roads': ['road','pothole','signal','traffic','street','potholes'],
    'Sanitation': ['garbage','trash','waste','sewage','cleanliness','bin'],
}

URGENT_KEYWORDS = ['fire','emergency','gas leak','collapse','flood','accident','electrocute','life']

def categorize(text: str) -> str:
    txt = (text or '').lower()
    scores = {}
    for cat, kws in KEYWORDS.items():
        for k in kws:
            if k in txt:
                scores[cat] = scores.get(cat, 0) + 1
    if scores:
        return max(scores, key=scores.get)
    return 'General'

def detect_priority(text: str) -> str:
    txt = (text or '').lower()
    for k in URGENT_KEYWORDS:
        if k in txt:
            return 'High'
    # simple heuristic: more keywords -> medium
    count = 0
    for kws in KEYWORDS.values():
        for k in kws:
            if k in txt:
                count += 1
    if count >= 2:
        return 'Medium'
    return 'Low'
