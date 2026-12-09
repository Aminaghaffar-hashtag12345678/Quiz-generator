import json
import streamlit as st
from groq import Groq

# Change the model name here only, if Groq ever retires it
MODEL = "llama-3.3-70b-versatile"

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

with open("instructions.txt") as f:
    RULES = f.read()

st.title("Quiz Generator")
topic = st.text_input("Topic")
num = st.slider("Number of questions", 3, 10, 5)
level = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])

if st.button("Generate quiz") and topic:
    with st.spinner("Cooking your quiz..."):
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": RULES},
                    {"role": "user", "content": f"Topic: {topic}\nQuestions: {num}\nDifficulty: {level}"},
                ],
                response_format={"type": "json_object"},
            )
            data = json.loads(resp.choices[0].message.content)
            st.session_state.quiz = data["questions"]
            st.session_state.submitted = False
            # Clear old answers when a new quiz is generated
            for key in list(st.session_state.keys()):
                if key.startswith("q") and key[1:].isdigit():
                    del st.session_state[key]
        except Exception as e:
            st.error(f"Could not generate the quiz. Please try again. ({e})")

if "quiz" in st.session_state:
    for i, q in enumerate(st.session_state.quiz):
        st.radio(f"{i+1}. {q['question']}", q["options"], index=None, key=f"q{i}")

    if st.button("Submit answers"):
        st.session_state.submitted = True

    if st.session_state.get("submitted"):
        score = 0
        for i, q in enumerate(st.session_state.quiz):
            if st.session_state.get(f"q{i}") == q["answer"]:
                score += 1
            else:
                st.error(f"Q{i+1}: correct answer is {q['answer']}. {q['explanation']}")
        st.success(f"Score: {score}/{len(st.session_state.quiz)}")
