import pandas as pd
from services.ui import report
import streamlit as st
from services.ui import apply_custom_css, render_page_header
from datetime import date
from services.employee_service import get_all_employees
from services.attendance_service import check_in, check_out, late_arrivals, absent_employees, monthly_report
from services.api import HRMSRequestError

st.set_page_config(page_title="Attendance | SEMI-HRMS", page_icon="🕒", layout="wide")
apply_custom_css()
render_page_header("Daily presence", "🕒", "Attendance Management", "Record check-ins and check-outs, and review attendance reports.")
try:
    employees=get_all_employees()
except HRMSRequestError as exc:
    st.error(str(exc)); st.stop()
if not employees:
    st.info("Add an employee on the Employees page before recording attendance."); st.stop()
people={f"{e.get('id')} · {e.get('first_name','')} {e.get('last_name','')}":e for e in employees}
t_action,t_daily,t_monthly=st.tabs(["Check-in / Check-out", "Daily Overview", "Monthly Report"])
with t_action:
    who=st.selectbox("Employee", list(people))
    person=people[who]
    st.caption(f"Department: {person.get('department') or '—'}")
    a,b=st.columns(2)
    if a.button("Check in", type="primary", width="stretch"):
        try:
            check_in(person["id"])
            st.success("Check-in recorded successfully.")
        except HRMSRequestError as exc: st.error(str(exc))
    if b.button("Check out", width="stretch"):
        try:
            check_out(person["id"])
            st.success("Check-out recorded successfully.")
        except HRMSRequestError as exc: st.error(str(exc))
    st.caption("Each employee should check in once per day. The n8n workflow will report duplicate check-ins or missing check-outs.")
with t_daily:
    day=st.date_input("Date", value=date.today(), key="attendance_day")
    if st.button("Load daily overview"):
        c1,c2=st.columns(2)
        try:
            late=late_arrivals(day)
            absent=absent_employees(day)
            with c1:
                st.subheader(f"Late arrivals · {len(late)}")
                if late: st.dataframe(late, width="stretch", hide_index=True)
                else: st.info("No late arrivals found.")
            with c2:
                st.subheader(f"Absent employees · {len(absent)}")
                if absent: st.dataframe(absent, width="stretch", hide_index=True)
                else: st.info("No absent employees found.")
        except HRMSRequestError as exc: st.error(str(exc))
with t_monthly:
    chosen=st.date_input("Month", value=date.today().replace(day=1), key="attendance_month")
    month=chosen.strftime("%Y-%m")
    if st.button("Load monthly report"):
        try:
            rows=monthly_report(month)
            if rows:
                frame = pd.DataFrame(rows)
                metrics = {"present_days":"Present days", "absent_days":"Absent days", "late_days":"Late days", "total_hours":"Hours"}
                for col, (key, label) in zip(st.columns(4), metrics.items()):
                    if key in frame:
                        values = pd.to_numeric(frame[key], errors="coerce")
                        col.metric(label, f"{values.sum():,.1f}" if values.notna().all() else "—")
                if {"department", "total_hours"} <= set(frame):
                    frame["total_hours"] = pd.to_numeric(frame["total_hours"], errors="coerce")
                    hours = frame.groupby(frame.department.fillna("Unassigned")).total_hours.sum(min_count=1).dropna()
                    if not hours.empty:
                        st.subheader("Hours by department")
                        st.bar_chart(hours.rename("Hours"), color="#088476", height=240)
                report(rows, "attendance_" + month)
            else: st.info("No attendance data found for this month.")
        except HRMSRequestError as exc: st.error(str(exc))
