"""Quiz agent: validate the model's quiz output (SCRUM-22)."""

import json
import re

OPTION_COUNT = 4


class QuizError(ValueError):
    """Raised when the model's quiz output is missing or malformed."""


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