import json

import pytest

from src.agents.prompts import QUIZ_PROMPT
from src.agents import quiz
from src.agents.quiz import QuizError, generate_quiz, parse_quiz
from src.agents.quiz import grade_quiz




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


def test_generate_quiz_uses_model(monkeypatch):
    monkeypatch.setattr(quiz, "_call_model", lambda p: reply(make_q()))
    assert len(generate_quiz("Scrum", "Scrum is a framework.", n=1)) == 1


def test_generate_quiz_puts_concept_and_explanation_in_prompt(monkeypatch):
    seen = {}

    def fake(prompt):
        seen["prompt"] = prompt
        return reply(make_q())

    monkeypatch.setattr(quiz, "_call_model", fake)
    generate_quiz("Scrum", "Scrum is a framework.", n=1)
    assert "Scrum" in seen["prompt"] and "Scrum is a framework." in seen["prompt"]


def test_generate_quiz_retries_once_then_succeeds(monkeypatch):
    replies = iter(["not json", reply(make_q())])
    calls = []

    def fake(prompt):
        calls.append(prompt)
        return next(replies)

    monkeypatch.setattr(quiz, "_call_model", fake)
    assert len(generate_quiz("Scrum", "Scrum is a framework.", n=1)) == 1
    assert len(calls) == 2


def test_generate_quiz_raises_after_two_bad_replies(monkeypatch):
    calls = []

    def fake(prompt):
        calls.append(prompt)
        return "not json"

    monkeypatch.setattr(quiz, "_call_model", fake)
    with pytest.raises(QuizError):
        generate_quiz("Scrum", "Scrum is a framework.", n=1)
    assert len(calls) == 2


@pytest.mark.parametrize("concept, explanation", [("", "text"), ("Scrum", ""), (None, None)])
def test_generate_quiz_needs_concept_and_explanation(monkeypatch, concept, explanation):
    monkeypatch.setattr(quiz, "_call_model", lambda p: reply(make_q()))
    with pytest.raises(ValueError):
        generate_quiz(concept, explanation)


def test_generate_quiz_rejects_zero_questions(monkeypatch):
    monkeypatch.setattr(quiz, "_call_model", lambda p: reply(make_q()))
    with pytest.raises(ValueError):
        generate_quiz("Scrum", "Scrum is a framework.", n=0)

def _sample_quiz():
    return [
        {
            "question": "Q1",
            "options": ["A", "B", "C", "D"],
            "answer_index": 0,
            "explanation": "A is right.",
        },
        {
            "question": "Q2",
            "options": ["A", "B", "C", "D"],
            "answer_index": 2,
            "explanation": "C is right.",
        },
    ]


def test_grade_all_correct_gives_full_score():
    result = grade_quiz(_sample_quiz(), [0, 2])
    assert result["score"] == 2
    assert result["total"] == 2


def test_grade_all_wrong_gives_zero():
    result = grade_quiz(_sample_quiz(), [1, 3])
    assert result["score"] == 0


def test_grade_unanswered_counts_as_wrong():
    result = grade_quiz(_sample_quiz(), [0, None])
    assert result["score"] == 1
    assert result["total"] == 2
    assert result["results"][1]["is_correct"] is False


def test_grade_result_has_review_fields():
    result = grade_quiz(_sample_quiz(), [1, 2])
    first = result["results"][0]
    assert first["chosen"] == 1
    assert first["correct"] == 0
    assert first["is_correct"] is False
    assert first["explanation"] == "A is right."


def test_grade_rejects_wrong_number_of_answers():
    with pytest.raises(ValueError):
        grade_quiz(_sample_quiz(), [0]) 