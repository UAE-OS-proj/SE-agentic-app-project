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

QUIZ_PROMPT = """You are a quiz writer.
Write {n} multiple-choice questions that test understanding of "{concept}".
Use ONLY the explanation below. Every question must be answerable from it.
Do not use outside facts.

Explanation:
{explanation}

Rules:
- Each question has exactly 4 different options and exactly one correct option.
- Return ONLY valid JSON with no extra text, in this shape:
{{"questions": [{{"question": "...", "options": ["...", "...", "...", "..."], "answer_index": 0, "explanation": "..."}}]}}
- "answer_index" is the position (0 to 3) of the correct option.
- "explanation" is one short sentence saying why that option is correct.
"""