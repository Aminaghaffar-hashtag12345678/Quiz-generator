import json
import os

import streamlit as st
from groq import Groq

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠")
st.title("🧠 AI Quiz Generator")

# ---------- Sidebar: API key and model ----------
api_key = st.sidebar.text_input(
    "Groq API Key",
    type="password",
    value=os.getenv("GROQ_API_KEY", ""),
)
model = st.sidebar.selectbox(
    "Model (free tier)",
    ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"],
)

# ---------- User inputs ----------
topic = st.text_input("Quiz topic", placeholder="e.g. Python basics, Canva design, World History")
num_questions = st.slider("Number of questions", 1, 15, 5)
difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])


def generate_quiz(api_key, model, topic, num_questions, difficulty):
    client = Groq(api_key=api_key)

    system_prompt = (
        "You are a quiz generator. Reply ONLY with valid JSON in this exact format: "
        '{"questions": [{"question": "...", "options": ["A", "B", "C", "D"], '
        '"answer": "must be exactly one of the options", "explanation": "short reason"}]}'
    )
    user_prompt = (
        f"Create {num_questions} multiple-choice questions about '{topic}'. "
        f"Difficulty: {difficulty}. Each question must have exactly 4 options."
    )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
    )
    data = json.loads(response.choices[0].message.content)
    return data["questions"]


# ---------- Generate button ----------
if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar.")
    elif not topic.strip():
        st.error("Please enter a topic.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                st.session_state.quiz = generate_quiz(
                    api_key, model, topic, num_questions, difficulty
                )
                st.session_state.submitted = False
            except Exception as e:
                st.error(f"Something went wrong: {e}")

# ---------- Show quiz ----------
if "quiz" in st.session_state:
    quiz = st.session_state.quiz

    with st.form("quiz_form"):
        for i, q in enumerate(quiz):
            st.subheader(f"Q{i + 1}. {q['question']}")
            st.radio("Choose one:", q["options"], index=None, key=f"q_{i}")
        submitted = st.form_submit_button("Submit Answers")

    if submitted:
        st.session_state.submitted = True

    if st.session_state.get("submitted"):
        score = 0
        st.divider()
        st.header("Results")
        for i, q in enumerate(quiz):
            chosen = st.session_state.get(f"q_{i}")
            if chosen == q["answer"]:
                score += 1
                st.success(f"Q{i + 1}: Correct ✅")
            else:
                st.error(f"Q{i + 1}: Wrong ❌ | Your answer: {chosen} | Correct: {q['answer']}")
            st.caption(f"💡 {q['explanation']}")
        st.markdown(f"### Your score: {score} / {len(quiz)}")
