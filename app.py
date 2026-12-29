from collections import Counter
from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st

from services.api import HRMSRequestError
from services.attendance_service import absent_employees, late_arrivals
from services.employee_service import get_all_employees
from services.leave_service import get_leave_history
from services.ui import apply_custom_css, bars, render_page_header, metric_icon

st.set_page_config(page_title="SEMI-HRMS Dashboard", page_icon="◈", layout="wide")
apply_custom_css()
today = date.today()
render_page_header("People operations", "", "Team overview", today.strftime("%A, %d %B %Y"))

errors = []


def load(label, fn, **kwargs):
    try:
        return fn(**kwargs)
    except HRMSRequestError:
        errors.append(label)
        return []


employees = load("Employees", get_all_employees)
pending = load("Pending", get_leave_history, status="pending")
approved = load("Leave", get_leave_history, status="approved")
late = load("Late", late_arrivals, date=today)
absences = load("Absent", absent_employees, date=today)


def dates(row):
    try:
        return tuple(date.fromisoformat(str(row[k])[:10]) for k in ("start_date", "end_date"))
    except (KeyError, ValueError):
        return date.max, date.max


people = {str(e["id"]) for e in employees}
away = {}
upcoming = []
for row in approved:
    if str(row.get("status")).lower() != "approved":
        continue
    start, end = dates(row)
    if start <= today <= end:
        away[str(row.get("employee_id"))] = row
    if today < start <= today + timedelta(days=14):
        upcoming.append(row)
upcoming.sort(key=dates)
missing = {str(r.get("employee_id")): r for r in absences}
ready = not set(errors).intersection({"Employees", "Absent", "Leave"})
if ready and not (set(missing) | set(away)) <= people:
    ready = False
    st.warning("Some employee IDs could not be matched. Attendance totals are unavailable.")
absent = [row for key, row in missing.items() if key not in away]
present = len(people) - len(absent) - len(away)
a, b = st.columns([3, 1])
a.caption("Updated at " + datetime.now().strftime("%H:%M") + " · Present is estimated from absences and approved leave.")
b.button("Refresh", icon=":material/refresh:", width="stretch")
if errors:
    st.warning("Unavailable from n8n · " + ", ".join(errors))

colors = ["#088476", "#d45460", "#8561c4"]
cards = [
    ("Employees", len(people), "#24537b", "Employees" not in errors),
    ("Present", present, colors[0], ready),
    ("Absent", len(absent), colors[1], ready),
    ("On leave", len(away), colors[2], "Leave" not in errors),
    ("Late arrivals", len(late), "#b16b12", "Late" not in errors),
    ("Pending leave", len(pending), "#4964c3", "Pending" not in errors),
]
tiles = "".join(f'<div class="tile" style="--ink:{color}"><div class="badge">{metric_icon(i)}</div><span>{label}</span><strong>{n if ok else "—"}</strong></div>'
                for i, (label, n, color, ok) in enumerate(cards))
st.html(f'<div class="tiles">{tiles}</div>')
for col, (page, icon, label) in zip(st.columns(3), [
    ("employee", "group", "Manage employees"),
    ("leave", "event_available", "Manage leave"),
    ("attendance", "schedule", "Open attendance"),
]):
    col.page_link(f"pages/{page}.py", label=label, icon=f":material/{icon}:", width="stretch")

left, right = st.columns(2)
with left:
    if ready and people:
        rate = 100 * present / len(people)
        boundary = 100 * (present + len(absent)) / len(people)
        gradient = f"conic-gradient({colors[0]} 0 {rate}%,{colors[1]} 0 {boundary}%,{colors[2]} 0)"
        legend = "".join(f'<div class="legend"><span><i style="background:{c}"></i>{label}</span><b>{n}</b></div>'
                         for label, n, c, _ in cards[1:4])
        st.html(f"""<div class="panel"><h3>Attendance today</h3><div class="split">
        <div class="ring" style="background:{gradient}"><div class="core"><span><b>{rate:.0f}%</b><br>Present</span></div></div>
        <div>{legend}</div></div></div>""")
    else:
        st.info("Attendance breakdown unavailable." if not ready else "Add employees to see attendance.")
with right:
    with st.container(border=True):
        st.subheader("Team by department")
        if "Employees" in errors:
            st.info("Directory unavailable.")
        else:
            bars(Counter(e.get("department") or "Unassigned" for e in employees))

st.subheader("Team activity")
views = [
    ("Pending leave", pending, "Pending" in errors),
    ("Next 14 days", upcoming, "Leave" in errors),
    ("On leave", list(away.values()), "Leave" in errors),
    ("Absent", absent, not ready),
    ("Late", late, "Late" in errors),
    ("Directory", employees, "Employees" in errors),
]
for tab, (_, rows, unavailable) in zip(st.tabs([v[0] for v in views]), views):
    with tab:
        if unavailable:
            st.info("Data unavailable. Check n8n and refresh.")
        elif rows:
            df = pd.DataFrame(rows)
            fields = "employee_id employee_name first_name last_name department designation joining_date leave_type start_date end_date days check_in check_in_time status".split()
            df = df[[key for key in fields if key in df]]
            df.columns = df.columns.str.replace("_", " ").str.title()
            st.dataframe(df, hide_index=True, width="stretch")
        else:
            st.caption("No matching records.")
