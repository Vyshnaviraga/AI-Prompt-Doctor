import os
import json
import streamlit as st
from google import genai

# --------------------------------------------------
# PAGE SETUP
# --------------------------------------------------

st.set_page_config(
    page_title="AI Prompt Doctor",
    page_icon="🩺",
    layout="centered"
)

# --------------------------------------------------
# API KEY
# Works locally + on Streamlit Cloud
# --------------------------------------------------

try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = os.environ.get("GEMINI_API_KEY")

# --------------------------------------------------
# TITLE
# --------------------------------------------------

st.title("🩺 AI Prompt Doctor")
st.caption("Find what's missing in your prompt and make it better.")

# --------------------------------------------------
# INPUT
# --------------------------------------------------

user_prompt = st.text_area(
    "Your prompt",
    placeholder="Example: Explain operating systems to me.",
    height=140
)

analyze = st.button(
    "🔍 Analyze Prompt",
    type="primary"
)

# --------------------------------------------------
# ANALYZE
# --------------------------------------------------

if analyze:

    if not user_prompt.strip():
        st.warning("Please enter a prompt.")
        st.stop()

    if not api_key:
        st.error("Gemini API key not found.")
        st.stop()

    client = genai.Client(api_key=api_key)

    analysis_prompt = f"""
You are an expert Prompt Engineering mentor.

Analyze this prompt:

{user_prompt}

Score these seven areas from 0 to 10:

1. Role
2. Task Clarity
3. Context
4. Specificity
5. Constraints
6. Output Format
7. Examples

Scoring:
0 = missing
5 = partly present
10 = excellent

Calculate the overall score as the average of the seven scores,
rounded to the nearest whole number.

Return ONLY valid JSON.

Use exactly this structure:

{{
    "overall_score": 0,
    "criteria": {{
        "role": 0,
        "clarity": 0,
        "context": 0,
        "specificity": 0,
        "constraints": 0,
        "output_format": 0,
        "examples": 0
    }},
    "what_is_good": [],
    "what_is_missing": [],
    "how_to_improve": [],
    "improved_prompt": "",
    "why_better": ""
}}

Rules:
- Use simple language.
- Maximum 3 good points.
- Maximum 4 missing points.
- Maximum 4 improvement points.
- Keep explanations concise.
- The improved prompt must be complete and ready to use.
"""

    # --------------------------------------------------
    # GEMINI
    # --------------------------------------------------

    try:

        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=analysis_prompt
        )

        text = response.text.strip()

        if text.startswith("```"):
            text = text.replace("```json", "")
            text = text.replace("```", "")
            text = text.strip()

        result = json.loads(text)

    except json.JSONDecodeError:
        st.error("The AI returned an unexpected response. Please try again.")
        st.stop()

    except Exception as e:
        st.error(f"Something went wrong: {e}")
        st.stop()

    # --------------------------------------------------
    # SCORE
    # --------------------------------------------------

    score = int(result["overall_score"])

    if score >= 8:
        status = "🟢 Excellent"
        message = "Your prompt is already strong."
    elif score >= 5:
        status = "🟡 Fair"
        message = "Your prompt has a good base but can be improved."
    else:
        status = "🔴 Needs Improvement"
        message = "Your prompt leaves too much room for the AI to guess."

    st.divider()

    # --------------------------------------------------
    # PROMPT HEALTH
    # --------------------------------------------------

    st.subheader("Prompt Health")

    col1, col2 = st.columns([1, 2])

    with col1:
        st.metric("Score", f"{score}/10")

    with col2:
        st.write(f"### {status}")
        st.caption(message)

    # --------------------------------------------------
    # PROMPT DNA
    # --------------------------------------------------

    st.subheader("🧬 Prompt DNA")
    st.caption("How strong is each part of your prompt?")

    criteria = result["criteria"]

    labels = {
        "role": "Role",
        "clarity": "Task Clarity",
        "context": "Context",
        "specificity": "Specificity",
        "constraints": "Constraints",
        "output_format": "Output Format",
        "examples": "Examples"
    }

    items = list(labels.items())

    left, right = st.columns(2)

    for i, (key, label) in enumerate(items):

        value = max(0, min(10, int(criteria[key])))

        column = left if i % 2 == 0 else right

        with column:

            st.write(f"**{label}**")

            st.progress(value / 10)

            if value >= 8:
                st.caption(f"🟢 Strong — {value}/10")
            elif value >= 5:
                st.caption(f"🟡 Fair — {value}/10")
            else:
                st.caption(f"🔴 Weak — {value}/10")

    # --------------------------------------------------
    # FOCUS AREAS
    # --------------------------------------------------

    weak = [
        label
        for key, label in labels.items()
        if int(criteria[key]) < 5
    ]

    strong = [
        label
        for key, label in labels.items()
        if int(criteria[key]) >= 8
    ]

    if weak:
        st.subheader("🎯 Focus Areas")
        st.info(
            "You should improve: "
            + " • ".join(weak)
        )

    if strong:
        st.subheader("💪 Strong Areas")
        st.success(
            "You're doing well with: "
            + " • ".join(strong)
        )

    # --------------------------------------------------
    # DIAGNOSIS
    # --------------------------------------------------

    st.divider()

    st.subheader("🩺 Diagnosis")

    good_col, missing_col = st.columns(2)

    with good_col:

        st.markdown("### ✅ What's Good")

        for item in result["what_is_good"]:
            st.write(f"• {item}")

    with missing_col:

        st.markdown("### ❌ What's Missing")

        for item in result["what_is_missing"]:
            st.write(f"• {item}")

    # --------------------------------------------------
    # IMPROVEMENT
    # --------------------------------------------------

    st.subheader("🔧 What to Improve")

    for item in result["how_to_improve"]:
        st.write(f"• {item}")

    # --------------------------------------------------
    # IMPROVED PROMPT
    # --------------------------------------------------

    st.divider()

    st.subheader("✨ Improved Prompt")

    st.code(
        result["improved_prompt"],
        language="text"
    )

    # --------------------------------------------------
    # WHY BETTER
    # --------------------------------------------------

    with st.expander("💡 Why is this better?"):
        st.write(result["why_better"])