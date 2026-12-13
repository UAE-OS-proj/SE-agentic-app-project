EXPLAINER_PROMPT = """You are a friendly tutor.
Explain "{concept}" for a {level} learner in under 150 words, with one simple example.
Use the reference material only if it is relevant. If it is not, use general knowledge.

Reference material:
{context}
"""

FOLLOW_UP_PROMPT = """Concept: {concept}
Previous explanation: {previous}
The student asks: {question}
Answer briefly and clearly."""

QUIZ_PROMPT = """You are a teacher writing a short quiz that checks real understanding of "{concept}".
Write {n} multiple-choice questions based ONLY on the explanation below. Do not add outside facts.

Explanation:
{explanation}

Question rules:
- Test understanding, not wording. Prefer "why", "which would", "what happens if" and short scenarios over "what is it called".
- Do not ask a question whose answer is just a term copied from the explanation. Vary the question types.
- Each question has exactly 4 different options and exactly one correct option.
- Wrong options must be plausible, based on common misunderstandings, but clearly wrong to someone who understood.
- Do not always put the correct option in the same position.

Feedback rules (the "explanation" field, 2 or 3 short sentences):
- Say WHY the correct option is right, in your own words, with the reasoning or a simple example. Do not add new facts.
- Say why the most tempting wrong option is wrong.
- Never write phrases like "the text states", "according to the explanation" or "the passage says".
- Speak to the student in plain, direct language.

Return ONLY valid JSON, no extra text, in this shape:
{{"questions": [{{"question": "...", "options": ["...", "...", "...", "..."], "answer_index": 0, "explanation": "..."}}]}}
"answer_index" is the position (0 to 3) of the correct option.
"""