import json
import streamlit as st
from groq import Groq

# Change the model name here only, if Groq ever retires it
MODEL = "llama-3.3-70b-versatile"

# The recipe card now lives inside this file
RULES = """You are a quiz generator.
Reply ONLY with valid JSON in exactly this shape:
{"questions":[{"question":"...","options":["...","...","...","..."],"answer":"exact text of the correct option","explanation":"one short line"}]}

Rules:
- Create exactly the number of questions requested.
- Each question has exactly 4 options and only one correct answer.
- The "answer" must be copied word for word from one of the 4 options.
- Match the requested topic and difficulty.
- Do not add any text outside the JSON.
"""

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠")
st.title("🧠 AI Quiz Generator")

# ---------- Get the API key safely ----------
api_key = None
try:
    api_key = st.secrets["GROQ_API_KEY"]
except (KeyError, FileNotFoundError):
    pass

if not api_key:
    api_key = st.sidebar.text_input("Groq API key", type="password")

if not api_key:
    st.info("Add GROQ_API_KEY in Manage app > Settings > Secrets, or type your key in the sidebar.")
    st.stop()

client = Groq(api_key=api_key)

# ---------- Inputs ----------
topic = st.text_input("Topic")
num = st.slider("Number of questions", 3, 10, 5)
level = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])

# ---------- Generate the quiz ----------
if st.button("Generate quiz"):
    if not topic.strip():
        st.warning("Please type a topic first.")
    else:
        with st.spinner("Cooking your quiz..."):
            try:
                resp = client.chat.completions.create(
                    model=MODEL,
                    messages=[
                        {"role": "system", "content": RULES},
                        {
                            "role": "user",
                            "content": f"Topic: {topic}\nQuestions: {num}\nDifficulty: {level}",
                        },
                    ],
                    response_format={"type": "json_object"},
                )
                data = json.loads(resp.choices[0].message.content)
                questions = data["questions"]

                for key in list(st.session_state.keys()):
                    if key.startswith("ans_"):
                        del st.session_state[key]
                st.session_state.quiz = questions
                st.session_state.submitted = False
            except Exception as e:
                st.error(f"Could not generate the quiz. Please try again. ({e})")

# ---------- Show the quiz ----------
if "quiz" in st.session_state:
    st.divider()
    for i, q in enumerate(st.session_state.quiz):
        st.radio(
            f"{i + 1}. {q['question']}",
            q["options"],
            index=None,
            key=f"ans_{i}",
        )

    if st.button("Submit answers"):
        st.session_state.submitted = True

    if st.session_state.get("submitted"):
        score = 0
        for i, q in enumerate(st.session_state.quiz):
            chosen = st.session_state.get(f"ans_{i}")
            if chosen == q["answer"]:
                score += 1
                st.success(f"Q{i + 1}: Correct!")
            else:
                st.error(
                    f"Q{i + 1}: The correct answer is {q['answer']}. "
                    f"{q.get('explanation', '')}"
                )
        st.subheader(f"Score: {score}/{len(st.session_state.quiz)}")
