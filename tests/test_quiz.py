import json

import pytest

from src.agents.prompts import QUIZ_PROMPT
from src.agents.quiz import QuizError, parse_quiz


def make_q(**overrides):
    q = {
        "question": "What is a sprint?",
        "options": ["A time-boxed iteration", "A bug", "A tool", "A meeting"],
        "answer_index": 0,
        "explanation": "A sprint is a fixed-length iteration.",
    }
    q.update(overrides)
    return q


def reply(*questions):
    return json.dumps({"questions": list(questions)})


def test_prompt_fills_all_fields():
    p = QUIZ_PROMPT.format(concept="Scrum", explanation="Scrum is a framework.", n=3)
    assert "Scrum" in p and "3" in p and "Scrum is a framework." in p


def test_parse_valid_quiz():
    qs = parse_quiz(reply(make_q(), make_q(answer_index=2)))
    assert len(qs) == 2
    assert qs[0]["options"][0] == "A time-boxed iteration"


def test_parse_accepts_code_fences():
    raw = "```json\n" + reply(make_q()) + "\n```"
    assert len(parse_quiz(raw)) == 1


@pytest.mark.parametrize("raw", ["not json", "", None, "[]", '{"questions": []}'])
def test_parse_rejects_bad_payloads(raw):
    with pytest.raises(QuizError):
        parse_quiz(raw)


@pytest.mark.parametrize(
    "bad",
    [
        make_q(options=["a", "b", "c"]),
        make_q(options=["a", "b", "c", "d", "e"]),
        make_q(options=["a", "a", "b", "c"]),
        make_q(options=["a", "", "b", "c"]),
        make_q(answer_index=4),
        make_q(answer_index=-1),
        make_q(answer_index="0"),
        make_q(answer_index=True),
        make_q(question="  "),
    ],
)
def test_parse_rejects_bad_questions(bad):
    with pytest.raises(QuizError):
        parse_quiz(reply(bad))