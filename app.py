"""Streamlit UI for PawPal AI. Run with: streamlit run app.py"""

import sys
from datetime import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

from pipeline import run_pipeline  # noqa: E402

EXAMPLES = {
    "Write your own": "",
    "Dog with hip problems": (
        "Max is a 3 year old lab with hip issues. I have 45 minutes this morning. "
        "He needs a walk, breakfast, and his joint supplement."
    ),
    "Two dogs, tight morning": (
        "I've got two dogs, Biscuit (8, diabetic, needs insulin at 7:30) and Pepper (1, super energetic). "
        "I only have 40 minutes before work. Both need breakfast, Pepper needs a long run and some "
        "training, and Biscuit needs a short walk."
    ),
    "Two cats, evening": (
        "Feed Oreo and Ziggy (both cats) at 6:45pm and scoop the litter box. I've got 30 minutes."
    ),
}

st.set_page_config(page_title="PawPal AI", page_icon="🐾", layout="centered")


def pick_example():
    """Copy the chosen example into the request box."""
    st.session_state.request = EXAMPLES[st.session_state.example]


with st.sidebar:
    st.header("Settings")
    start = st.time_input("My day starts at", value=time(8, 0), step=900)
    explain = st.toggle("Explain the plan with care tips", value=True,
                        help="Uses a second Claude call and the pet care knowledge base.")
    st.divider()
    st.caption(
        "PawPal AI uses Claude to read your request and explain the plan. "
        "The schedule itself is made by tested Python code, and every step is checked by guardrails. "
        "It is not a substitute for veterinary advice."
    )

st.title("🐾 PawPal AI")
st.write("Tell me about your pets and how much time you have today, and I'll plan their care.")

st.selectbox("Start from an example", list(EXAMPLES), key="example", on_change=pick_example)
request = st.text_area(
    "Your request", key="request", height=120,
    placeholder="e.g. Max is a 3 year old lab with hip issues. I have 45 minutes this morning...",
)

if st.button("Plan my day", type="primary"):
    with st.spinner("Planning..."):
        result = run_pipeline(request, day_start=start.strftime("%H:%M"), explain=explain)

    if result.status == "emergency":
        st.error(result.message, icon="🚨")
    elif result.status in ("invalid", "error"):
        st.warning(result.message)
    elif result.status == "clarify":
        st.warning("I need a bit more information:\n\n" + "\n".join(f"- {q}" for q in result.questions))
    else:
        scheduler = result.scheduler
        used = sum(task.duration_minutes for _, task in scheduler.plan)
        st.subheader("Your plan")
        st.caption(f"{used} of {scheduler.owner.available_minutes} minutes used")
        st.dataframe(
            [
                {"Time": start_time, "Task": task.description, "Pet": scheduler.pet_name_for(task),
                 "Minutes": task.duration_minutes, "Priority": task.priority}
                for start_time, task in scheduler.plan
            ],
            hide_index=True, width="stretch",
        )

        if scheduler.skipped:
            st.markdown("**Skipped (not enough time left)**")
            st.dataframe(
                [
                    {"Task": task.description, "Pet": scheduler.pet_name_for(task),
                     "Minutes": task.duration_minutes, "Priority": task.priority}
                    for task in scheduler.skipped
                ],
                hide_index=True, width="stretch",
            )

        for warning in result.warnings:
            st.warning(warning, icon="⚠️")
        for note in result.notes:
            st.info(note)

        if result.explanation:
            st.subheader("Why this plan")
            st.markdown(result.explanation.text)
            if result.explanation.sources:
                with st.expander("Sources"):
                    for number, doc in enumerate(result.explanation.sources, start=1):
                        st.markdown(f"**[{number}] {doc.title}**")
                        st.caption(doc.text)
        elif result.explanation_error:
            st.caption(f"No explanation this time: {result.explanation_error}")
