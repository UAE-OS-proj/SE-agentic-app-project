import json
import os
from pathlib import Path

# The app imports src.config, which needs a key to exist. No call is ever made.
os.environ.setdefault("GOOGLE_API_KEY", "test-key")

from streamlit.testing.v1 import AppTest

from src.agents import explainer, quiz

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def make_q(text, answer_index=0):
    return {
        "question": text,
        "options": ["A", "B", "C", "D"],
        "answer_index": answer_index,
        "explanation": "Because.",
    }


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()


def explained_app(monkeypatch):
    monkeypatch.setattr(explainer, "explain", lambda c, level="beginner": "Scrum is a framework.")
    monkeypatch.setattr(
        quiz,
        "_call_model",
        lambda p: json.dumps({"questions": [make_q("Q one?"), make_q("Q two?", 2)]}),
    )
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input[0].set_value("Scrum")
    click(at, "Explain")
    return at


def test_no_quiz_until_generate_is_clicked(monkeypatch):
    at = explained_app(monkeypatch)
    assert len(at.radio) == 0


def test_generate_shows_one_radio_per_question_with_nothing_selected(monkeypatch):
    at = explained_app(monkeypatch)
    click(at, "Generate quiz")
    assert len(at.radio) == 2
    assert all(r.value is None for r in at.radio)


def test_submit_saves_chosen_option_indexes(monkeypatch):
    at = explained_app(monkeypatch)
    click(at, "Generate quiz")
    at.radio[0].set_value("B")
    at.radio[1].set_value("C")
    click(at, "Submit")
    assert at.session_state["quiz_answers"] == [1, 2]


def test_unanswered_question_is_saved_as_none(monkeypatch):
    at = explained_app(monkeypatch)
    click(at, "Generate quiz")
    at.radio[0].set_value("A")
    click(at, "Submit")
    assert at.session_state["quiz_answers"] == [0, None]


def test_new_explanation_clears_old_quiz(monkeypatch):
    at = explained_app(monkeypatch)
    click(at, "Generate quiz")
    click(at, "Explain")
    assert "quiz" not in at.session_state
    assert len(at.radio) == 0
