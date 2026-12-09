"""Quiz agent: generate and validate multiple-choice quizzes (SCRUM-20, SCRUM-22)."""

import json
import re

from src.agents.prompts import QUIZ_PROMPT

OPTION_COUNT = 4
DEFAULT_QUESTIONS = 4
MAX_ATTEMPTS = 2


class QuizError(ValueError):
    """Raised when the model's quiz output is missing or malformed."""


def _call_model(prompt: str) -> str:
    # Imported here so parsing and generation can be tested without an API key.
    from src.config import MODEL, client

    return client.models.generate_content(model=MODEL, contents=prompt).text


def _strip_fences(raw: str) -> str:
    text = (raw or "").strip()
    match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    return match.group(1).strip() if match else text


def parse_quiz(raw: str) -> list[dict]:
    """Turn the model's reply into a validated list of question dicts."""
    try:
        data = json.loads(_strip_fences(raw))
    except (json.JSONDecodeError, TypeError) as e:
        raise QuizError(f"Quiz reply was not valid JSON: {e}") from e

    questions = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(questions, list) or not questions:
        raise QuizError("Quiz reply has no questions.")

    cleaned = []
    for i, q in enumerate(questions, start=1):
        if not isinstance(q, dict):
            raise QuizError(f"Question {i} is not an object.")
        text = q.get("question")
        options = q.get("options")
        answer = q.get("answer_index")
        if not isinstance(text, str) or not text.strip():
            raise QuizError(f"Question {i} has no text.")
        if not isinstance(options, list) or len(options) != OPTION_COUNT:
            raise QuizError(f"Question {i} must have exactly {OPTION_COUNT} options.")
        if not all(isinstance(o, str) and o.strip() for o in options):
            raise QuizError(f"Question {i} has an empty option.")
        options = [o.strip() for o in options]
        if len(set(options)) != OPTION_COUNT:
            raise QuizError(f"Question {i} has duplicate options.")
        if isinstance(answer, bool) or not isinstance(answer, int):
            raise QuizError(f"Question {i} has no valid answer_index.")
        if not 0 <= answer < OPTION_COUNT:
            raise QuizError(f"Question {i} answer_index is out of range.")
        explanation = q.get("explanation")
        cleaned.append(
            {
                "question": text.strip(),
                "options": options,
                "answer_index": answer,
                "explanation": explanation.strip() if isinstance(explanation, str) else "",
            }
        )
    return cleaned


def generate_quiz(concept: str, explanation: str, n: int = DEFAULT_QUESTIONS) -> list[dict]:
    """Ask the model for a quiz grounded in `explanation` and validate it."""
    concept = (concept or "").strip()
    explanation = (explanation or "").strip()
    if not concept or not explanation:
        raise ValueError("Explain a concept first, then generate a quiz.")
    if n < 1:
        raise ValueError("A quiz needs at least one question.")

    prompt = QUIZ_PROMPT.format(concept=concept, explanation=explanation, n=n)
    last_error = None
    for _ in range(MAX_ATTEMPTS):
        try:
            return parse_quiz(_call_model(prompt))
        except QuizError as e:
            last_error = e
    raise QuizError(f"Could not build a valid quiz: {last_error}")

def grade_quiz(questions: list[dict], answers: list) -> dict:
    """Grade chosen option indexes (None = unanswered) against the quiz."""
    if len(answers) != len(questions):
        raise ValueError("Need one answer slot per question.")

    results = []
    score = 0
    for q, chosen in zip(questions, answers):
        correct = q["answer_index"]
        is_correct = chosen == correct
        if is_correct:
            score += 1
        results.append(
            {
                "question": q["question"],
                "options": q["options"],
                "chosen": chosen,
                "correct": correct,
                "is_correct": is_correct,
                "explanation": q.get("explanation", ""),
            }
        )
    return {"score": score, "total": len(questions), "results": results}