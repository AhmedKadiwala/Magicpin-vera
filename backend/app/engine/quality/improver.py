from backend.app.engine.quality.critic import RubricScore

def improve_message(body: str, rubric: RubricScore, owner_name: str, category_slug: str) -> str:
    """
    Performs a deterministic one-shot improvement pass on a message when quality critic score < 7.0.
    """
    improved = body
    if category_slug == 'dentists' and 'dr.' not in improved.lower():
        if owner_name and not owner_name.startswith('Dr.'):
            improved = improved.replace(owner_name, f'Dr. {owner_name}')
            
    if '?' not in improved:
        improved += " Would you like to review the details?"

    return improved
