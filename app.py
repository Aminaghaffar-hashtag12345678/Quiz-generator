import json
import re
import streamlit as st
from groq import Groq

# Model used by the app
MODEL = "meta-llama/llama-prompt-guard-2-22m"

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

# The key is read from Streamlit Secrets, never written in the code
if "GROQ_API_KEY" not in st.secrets:
    st.error("API key missing. Add GROQ_API_KEY in Manage app > Settings > Secrets.")
    st.stop()

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

# ---------- Inputs ----------
topic = st.text_input("Topic")
num = st.slider("Number of questions", 3, 10, 5)
level = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])


def ask_groq(use_json_mode):
    kwargs = {}
    if use_json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    return client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": RULES},
            {
                "role": "user",
                "content": f"Topic: {topic}\nQuestions: {num}\nDifficulty: {level}",
            },
        ],
        **kwargs,
    )


def clean_json(text):
    # Remove the model's "thinking" part, if any
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    # Remove code fence marks
    text = text.replace("```json", "").replace("```", "")
    # Keep only the part from the first { to the last }
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("The model did not return a quiz. Please try again.")
    return text[start : end + 1]


# ---------- Generate the quiz ----------
if st.button("Generate quiz"):
    if not topic.strip():
        st.warning("Please type a topic first.")
    else:
        with st.spinner("Cooking your quiz..."):
            try:
                try:
                    resp = ask_groq(use_json_mode=True)
                except Exception:
                    # If JSON mode is not supported, try without it
                    resp = ask_groq(use_json_mode=False)

                raw = resp.choices[0].message.content
                questions = json.loads(clean_json(raw))["questions"]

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
            if st.session_state.get(f"ans_{i}") == q["answer"]:
                score += 1
                st.success(f"Q{i + 1}: Correct!")
            else:
                st.error(
                    f"Q{i + 1}: The correct answer is {q['answer']}. "
                    f"{q.get('explanation', '')}"
                )
        st.subheader(f"Score: {score}/{len(st.session_state.quiz)}")


    
   
