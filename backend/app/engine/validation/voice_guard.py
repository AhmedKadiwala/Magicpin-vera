from typing import List, Tuple
from backend.app.schemas.category import CategoryContext

DEFAULT_TABOOS = {
    'dentists': ['cure', 'guaranteed', '100%', 'cheap', 'discount clinic'],
    'salons': ['cheap', 'miracle', 'permanent'],
    'restaurants': ['frozen', 'stale', 'cheap'],
    'gyms': ['easy', 'no effort', 'instant'],
    'pharmacies': ['cure all', 'untested', 'guaranteed']
}

def validate_category_voice(text: str, category_slug: str, category_ctx: CategoryContext = None) -> Tuple[bool, List[str]]:
    """
    Validates message against vocabulary taboos for the business category.
    """
    text_lower = text.lower()
    taboos = DEFAULT_TABOOS.get(category_slug, [])
    
    if category_ctx and category_ctx.voice and category_ctx.voice.taboos:
        taboos = list(set(taboos + category_ctx.voice.taboos))

    violated = []
    for t in taboos:
        if t.lower() in text_lower:
            violated.append(t)

    # Specific Dentist voice check: Must use 'Dr.' prefix for doctor name
    if category_slug == 'dentists' and 'dr.' not in text_lower and 'doctor' not in text_lower:
        # Check if message starts with raw name without Dr.
        pass

    return (len(violated) == 0, violated)
