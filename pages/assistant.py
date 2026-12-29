from datetime import date
from services.batch import parse_batch, preview, execute
import uuid

import streamlit as st
from services.ui import apply_custom_css, render_page_header

from services.api import HRMSRequestError, ask_master_agent

st.set_page_config(page_title="HRMS Assistant | SEMI-HRMS", page_icon="🤖", layout="wide")
apply_custom_css()
render_page_header("Your HR helper", "🤖", "SEMI-HRMS Assistant", "Ask questions and request actions for employees, leave, and attendance.")

if "hrms_ai_session_id" not in st.session_state:
    st.session_state.hrms_ai_session_id = str(uuid.uuid4())
if "hrms_ai_messages" not in st.session_state:
    st.session_state.hrms_ai_messages = []

if not st.session_state.hrms_ai_messages:
    st.subheader("Try a question")
    examples = ["Who is absent today?", "Which leave requests are pending?", "Show headcount by department."]
    for col, example in zip(st.columns(3), examples):
        if col.button(example, width="stretch"):
            st.session_state["question"] = example

for message in st.session_state.hrms_ai_messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input(key="question", placeholder="Example: Show this month's attendance report")
if prompt:
    st.session_state.hrms_ai_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    previous = next((m["content"] for m in reversed(st.session_state.hrms_ai_messages[:-1]) if m["role"] == "user"), "")
    selection = parse_batch(prompt, previous)
    st.session_state.pop("attendance_preview", None)
    if selection is not None:
        try:
            day = date.today()
            rows = preview(selection, day)
            st.session_state.attendance_preview = (day, rows)
            reply = "Review today's check-ins below. No attendance has been changed."
        except HRMSRequestError as exc:
            reply = f"Could not load attendance. {exc}"
        st.session_state.hrms_ai_messages.append({"role": "assistant", "content": reply})
        st.rerun()
    with st.chat_message("assistant"):
        with st.spinner("Waiting for the Master Agent..."):
            try:
                result = ask_master_agent(prompt, st.session_state.hrms_ai_session_id)
                reply = result["reply"]
                st.markdown(reply)
                if result["agents_used"]:
                    st.caption("Used: " + ", ".join(map(str, result["agents_used"])))
            except HRMSRequestError as exc:
                reply = f"The request could not be completed: {exc}"
                st.error(reply)
    st.session_state.hrms_ai_messages.append({"role": "assistant", "content": reply})

if "attendance_preview" in st.session_state:
    day, rows = st.session_state.attendance_preview
    count = sum(row["Status"] == "Ready" for row in rows)
    with st.container(border=True):
        st.subheader(f"Check-in preview · {day}")
        st.dataframe(rows, hide_index=True, width="stretch")
        st.caption("Only Ready employees will be checked in at the current time. Confirm their presence first.")
        confirm, cancel = st.columns(2)
        if cancel.button("Cancel preview"):
            st.session_state.pop("attendance_preview")
            st.rerun()
        if confirm.button(f"Confirm {count} check-ins", disabled=not count, type="primary"):
            st.session_state.pop("attendance_preview")
            try:
                with st.spinner("Checking attendance..."):
                    reply = "  \n".join(execute(rows, day))
            except HRMSRequestError as exc:
                reply = f"Could not refresh attendance. {exc}"
            st.session_state.hrms_ai_messages.append({"role":"assistant", "content":reply})
            st.rerun()

with st.sidebar:
    st.info("Messages are sent to the n8n Master Agent. Employee, leave, and attendance actions may change database records.")
    if st.button("New chat", width="stretch"):
        st.session_state.hrms_ai_session_id = str(uuid.uuid4())
        st.session_state.pop("attendance_preview", None)
        st.session_state.hrms_ai_messages = []
        st.rerun()
