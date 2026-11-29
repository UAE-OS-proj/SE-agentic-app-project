from src.agents.prompts import QUIZ_PROMPT


def test_prompt_fills_all_fields():
    p = QUIZ_PROMPT.format(concept="Scrum", explanation="Scrum is a framework.", n=3)
    assert "Scrum" in p and "3" in p and "Scrum is a framework." in p