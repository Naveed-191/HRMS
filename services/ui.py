from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st


def apply_custom_css():
    st.html(Path(__file__).with_name("theme.css"))
    with st.sidebar:
        st.html('<div class="brand"><b>◈</b> SEMI <small>HRMS</small></div><div class="navlabel">WORKSPACE</div>')
        for path, label, icon in [
            ("app.py", "Dashboard", "space_dashboard"),
            ("pages/employee.py", "Employees", "group"),
            ("pages/attendance.py", "Attendance", "schedule"),
            ("pages/leave.py", "Leave", "event_available"),
            ("pages/assistant.py", "HRMS Assistant", "auto_awesome"),
        ]:
            st.page_link(path, label=label, icon=f":material/{icon}:", width="stretch")
    if message := st.session_state.pop("notice", None):
        st.success(message)


def saved(message):
    st.session_state.notice = message
    st.rerun()


def render_page_header(eyebrow, icon, title, description):
    st.html(f"""<div class="banner">{skyline()}
    <div class="copy"><small>{escape(eyebrow)}</small>
    <h1>{escape(title)}</h1>{escape(description)}</div></div>""")


def report(rows, name):
    frame = pd.DataFrame(rows)
    frame.columns = [c.replace("_", " ").title() for c in frame.columns]
    st.dataframe(frame, width="stretch", hide_index=True)
    def safe(value):
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value
    csv = frame.apply(lambda col: col.map(safe)).to_csv(index=False)
    st.download_button("Download CSV", csv.encode("utf-8-sig"), name + ".csv",
                       "text/csv", icon=":material/download:", on_click="ignore")


def bars(counts):
    total = sum(counts.values())
    if not total:
        st.caption("No records to display.")
        return
    colors = ["#0e998b", "#5976d6", "#9665cb", "#e99c38"]
    html = ""
    for i, (label, count) in enumerate(sorted(counts.items(), key=lambda item: -item[1])):
        html += f"""<div class="rowlabel"><span>{escape(str(label))}</span><b>{count}</b></div>
        <div class="track"><div style="width:{100*count/total}%;background:{colors[i%4]}"></div></div>"""
    st.html(f'<div class="bars">{html}</div>')

def metric_icon(index):
    paths = [
        "M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M12 7a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0 M16 4a3.5 3.5 0 0 1 0 7 M18 14q4 1 4 6",
        "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M8 12l3 3 5-6",
        "M14 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M12 7a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0 M16 9l6 6m0-6-6 6",
        "M3 20h18 M9 20l4-11 M2 9Q10-4 22 13L2 9Z M12 11Q9 16 6 15 M13 4l.5-2",
        "M21 13a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 8v5l3 2 M3 5l3-3 M18 2l3 3",
        "M7 5H4v17h16V5h-3 M8 3h8v4H8Z M8 12h8 M8 16h5",
    ]
    return f'<svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{paths[index]}"/></svg>'


def skyline():
    towers = ""
    for x, y, w, color in [
        (62, 120, 42, "#338996"), (110, 94, 47, "#287988"),
        (163, 63, 56, "#215e7a"), (226, 100, 34, "#1c516a"),
        (266, 80, 57, "#287888"), (330, 116, 44, "#23647a"),
        (381, 48, 52, "#18536b"), (440, 84, 40, "#1e6578"),
    ]:
        towers += f'<rect x="{x}" y="{y}" width="{w}" height="150" rx="3" fill="{color}"/>'
        for i in range(x+7, x+w-7, 11):
            for j in range(y+10, 160, 14):
                tint = "#ffe4a0" if (i+j)%7 < 2 else "#6bc6c5"
                towers += f'<rect x="{i}" y="{j}" width="5" height="7" fill="{tint}" opacity=".75"/>'
    return f"""<svg class="city" aria-hidden="true" viewBox="0 0 480 180">
    <circle cx="316" cy="82" r="79" fill="#fff" opacity=".08"/>
    <circle cx="316" cy="82" r="58" fill="#fff" opacity=".12"/>
    <circle cx="316" cy="82" r="43" fill="#ffdc96"/>
    <path d="M128 45q7-2 12 5q3-8 12-9 M202 22q6-1 10 4q4-7 11-7" fill="none" stroke="#c3f7f0" stroke-width="2"/>
    {towers}
    <path d="M0 180Q90 118 197 140T480 114V180Z" fill="#30b6ab"/>
    <path d="M0 180Q140 145 240 160T480 134V180Z" fill="#126278"/>
    </svg>"""
