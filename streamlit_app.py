"""Streamlit UI:  streamlit run streamlit_app.py"""

import streamlit as st
from dotenv import load_dotenv

from research_agent.graph import build_graph
from research_agent.session import ResearchSession

load_dotenv()
st.set_page_config(page_title="AI Research Agent", layout="wide")
st.title("AI Research Agent")
st.caption("Clarify, approve the plan, then the agent researches your documents and the web in parallel "
           "and writes a report where every citation points at a real source.")


@st.cache_resource
def get_session() -> ResearchSession:
    return ResearchSession(build_graph())


session = get_session()
step = st.session_state.get("step")

if step is None:
    question = st.text_area("What should I research?", placeholder="e.g. How are Indian banks using GenAI in 2026?")
    if st.button("Start", type="primary", disabled=not question.strip()):
        with st.spinner("Reading your request..."):
            st.session_state.step = session.start(question)
        st.rerun()

elif step.pending and step.pending["type"] == "clarify":
    st.subheader("A few questions first")
    for q in step.pending["questions"]:
        st.markdown(f"- {q}")
    answers = st.text_area("Your answers")
    if st.button("Continue", type="primary", disabled=not answers.strip()):
        with st.spinner("Planning..."):
            st.session_state.step = session.resume(step.thread_id, answers)
        st.rerun()

elif step.pending and step.pending["type"] == "approve_plan":
    st.subheader("Review the research plan")
    st.caption("Edit, add or delete lines. One sub-question per line.")
    edited = st.text_area("Plan", value="\n".join(step.pending["plan"]), height=200)
    if st.button("Approve and research", type="primary"):
        lines = [line for line in edited.splitlines() if line.strip()]
        answer = {"approved": True} if lines == step.pending["plan"] else {"plan": lines}
        with st.spinner("Researching in parallel, reviewing gaps, writing the report..."):
            st.session_state.step = session.resume(step.thread_id, answer)
        st.rerun()

else:
    st.markdown(step.report or "No report was produced.")
    st.download_button("Download Markdown", step.report or "", file_name="research_report.md")
    if st.button("New research"):
        del st.session_state["step"]
        st.rerun()
