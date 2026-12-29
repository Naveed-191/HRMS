from collections import Counter
from services.ui import bars
import streamlit as st
from services.ui import apply_custom_css, render_page_header, report, saved
from datetime import date
from services.employee_service import get_all_employees
from services.leave_service import apply_leave, get_leave_history, get_leave_balance, review_leave
from services.api import HRMSRequestError

st.set_page_config(page_title="Leave | SEMI-HRMS", page_icon="🌿", layout="wide")
apply_custom_css()
render_page_header("Time off", "🌿", "Leave Management", "Submit leave requests, check balances, and review pending requests.")
try:
    employees = get_all_employees()
except HRMSRequestError as exc:
    st.error(str(exc)); st.stop()
if not employees:
    st.info("Add an employee on the Employees page before managing leave."); st.stop()
emps = {f"{e.get('id')} · {e.get('first_name','')} {e.get('last_name','')}": e for e in employees}
labels = list(emps)
t_apply, t_history, t_balance, t_review = st.tabs(["Apply Leave", "Leave History", "Leave Balance", "Review Requests"])
with t_apply:
    with st.form("apply_leave"):
        who = st.selectbox("Employee", labels)
        leave_type = st.selectbox("Leave type", ["annual", "casual"])
        c1,c2 = st.columns(2)
        start = c1.date_input("Start date", value=date.today())
        end = c2.date_input("End date", value=date.today())
        reason = st.text_area("Reason")
        submit = st.form_submit_button("Submit leave request", type="primary")
    if submit:
        if end < start: st.error("The end date cannot be earlier than the start date.")
        elif not reason.strip(): st.error("Please provide a reason for the leave request.")
        else:
            days = sum(1 for n in range((end-start).days+1) if (start.fromordinal(start.toordinal()+n).isoweekday() != 7))
            if days < 1: st.error("The selected dates do not include a working day.")
            else:
                try:
                    apply_leave({"employee_id": int(emps[who]["id"]), "leave_type": leave_type, "start_date": start.isoformat(), "end_date": end.isoformat(), "days": days, "reason": reason.strip()})
                    saved(f"Leave request submitted ({days} working day(s)).")
                    
                except HRMSRequestError as exc: st.error(str(exc))
with t_history:
    c1,c2=st.columns(2)
    person_filter=c1.selectbox("Employee filter", ["All employees"]+labels, key="leave_hist_employee")
    status_filter=c2.selectbox("Status", ["all","pending","approved","rejected"], format_func=lambda x: "All" if x=="all" else x.title())
    try:
        rows=get_leave_history(None if person_filter=="All employees" else emps[person_filter]["id"], status_filter)
        if rows:
            bars(Counter(str(r.get("status", "Unknown")).title() for r in rows))
            report(rows, "leave_history")
        else: st.info("No leave requests match these filters.")
    except HRMSRequestError as exc: st.error(str(exc))
with t_balance:
    who=st.selectbox("Employee", labels, key="balance_employee")
    year=st.number_input("Year", min_value=2000, max_value=2100, value=date.today().year, step=1)
    if st.button("Load balance"):
        try:
            rows=get_leave_balance(emps[who]["id"], year)
            if rows: st.dataframe(rows, width="stretch", hide_index=True)
            else: st.info("No leave balance record found.")
        except HRMSRequestError as exc: st.error(str(exc))
with t_review:
    try:
        pending=get_leave_history(status="pending")
        if not pending: st.info("There are no pending leave requests.")
        else:
            choices={f"#{r.get('id')} · {r.get('employee_name')} · {r.get('start_date')} to {r.get('end_date')}":r for r in pending}
            pick=st.selectbox("Pending request", list(choices))
            req=choices[pick]
            st.subheader(req.get("employee_name", "Employee"))

            c1, c2, c3 = st.columns(3)
            c1.metric("Leave type", req.get("leave_type", "—").title())
            c2.metric("Days", req.get("days", "—"))
            c3.metric("Status", req.get("status", "—").title())

            c1, c2 = st.columns(2)
            c1.write(f"**Start date:** {req.get('start_date', '—')}")
            c2.write(f"**End date:** {req.get('end_date', '—')}")

            st.write("**Reason**")
            st.info(req.get("reason") or "No reason provided.")
            reviewer = st.text_input("Reviewed by *")
            note = st.text_area("Review note", key=f"note_{req['id']}")
            c1, c2 = st.columns(2)

            if c1.button("Approve", key=f"approve_{req['id']}", type="primary", disabled=not reviewer.strip()):
                try:
                    review_leave(req["id"], reviewer, note, "approve")
                    saved("Leave request approved.")
                except HRMSRequestError as exc:
                    st.error(str(exc))

            if c2.button("Reject", key=f"reject_{req['id']}", disabled=not reviewer.strip()):
                try:
                    review_leave(req["id"], reviewer, note, "reject")
                    saved("Leave request rejected.")
                except HRMSRequestError as exc:
                    st.error(str(exc))
    except HRMSRequestError as exc:
        st.error(str(exc))
