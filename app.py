import streamlit as st
from src.agents.explainer import explain, follow_up
from src.agents.quiz import generate_quiz, grade_quiz
from src.rag.ingest import ingest_upload

st.set_page_config(page_title="KnowWhatYouKnow", page_icon="🧠")
st.title("🧠 KnowWhatYouKnow")
st.caption("Type any concept and get a quick, clear explanation.")

with st.sidebar:
    st.header("Knowledge base")
    upload = st.file_uploader("Add notes (PDF or TXT)", type=["pdf", "txt"])
    if upload and st.button("Add to knowledge base"):
        try:
            with st.spinner("Indexing..."):
                n = ingest_upload(upload)
            st.success(f"Added {n} chunks")
        except Exception as e:
            st.error(f"Could not index file: {e}")

# A form lets the Enter key submit, the same as clicking the button.
with st.form("explain_form"):
    concept = st.text_input("Enter a concept", placeholder="e.g. Scrum, Web Cache")
    level = st.selectbox("Level", ["beginner", "intermediate", "advanced"])
    explain_clicked = st.form_submit_button("Explain")

if explain_clicked:
    if not concept.strip():
        st.warning("Please enter a concept first.")
    else:
        try:
            with st.spinner("Thinking..."):
                st.session_state.concept = concept.strip()
                st.session_state.explanation = explain(concept, level)
                st.session_state.pop("quiz", None)
                st.session_state.pop("quiz_answers", None)
                st.session_state.pop("quiz_result", None)
        except Exception as e:
            st.error(f"Something went wrong: {e}")

if "explanation" in st.session_state:
    st.subheader(st.session_state.concept)
    st.markdown(st.session_state.explanation)

    with st.form("follow_up_form"):
        question = st.text_input("Ask a follow-up question")
        ask_clicked = st.form_submit_button("Ask")
    if ask_clicked and question.strip():
        try:
            with st.spinner("Thinking..."):
                st.markdown(
                    follow_up(
                        st.session_state.concept,
                        st.session_state.explanation,
                        question,
                    )
                )
        except Exception as e:
            st.error(f"Something went wrong: {e}")

    st.divider()
    st.subheader("Test yourself")
    if st.button("Generate quiz"):
        try:
            with st.spinner("Writing your quiz..."):
                st.session_state.quiz = generate_quiz(
                    st.session_state.concept, st.session_state.explanation
                )
                st.session_state.pop("quiz_answers", None)
                st.session_state.pop("quiz_result", None)
        except Exception as e:
            st.error(f"Could not generate a quiz: {e}")

    if "quiz" in st.session_state:
        quiz = st.session_state.quiz
        with st.form("quiz_form"):
            picks = []
            for i, q in enumerate(quiz, start=1):
                picks.append(
                    st.radio(
                        f"{i}. {q['question']}",
                        q["options"],
                        index=None,
                        key=f"quiz_q{i}",
                    )
                )
            submitted = st.form_submit_button("Submit")
        if submitted:
            answers = [
                q["options"].index(p) if p is not None else None
                for q, p in zip(quiz, picks)
            ]
            st.session_state.quiz_answers = answers
            st.session_state.quiz_result = grade_quiz(quiz, answers)

    if "quiz_result" in st.session_state:
        result = st.session_state.quiz_result
        st.success(f"Score: {result['score']} / {result['total']}")
        st.subheader("Review")
        for i, r in enumerate(result["results"], start=1):
            chosen = "No answer" if r["chosen"] is None else r["options"][r["chosen"]]
            correct = r["options"][r["correct"]]
            if r["is_correct"]:
                st.markdown(f"**{i}. {r['question']}**  \n✅ {chosen}")
            else:
                st.markdown(
                    f"**{i}. {r['question']}**  \n❌ Your answer: {chosen}  \n"
                    f"✅ Correct answer: {correct}"
                )
            if r["explanation"]:
                st.info(r["explanation"])