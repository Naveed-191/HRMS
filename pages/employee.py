import streamlit as st
from services.ui import apply_custom_css, render_page_header, report, saved
from services.employee_service import get_all_employees, create_employee, update_employee, delete_employee
from services.api import HRMSRequestError

st.set_page_config(page_title="Employees | SEMI-HRMS", page_icon="👥", layout="wide")
apply_custom_css()
render_page_header("People directory", "👥", "Employee Management", "Manage employee records and keep your team directory up to date.")

def show_error(exc):
    st.error(str(exc))

try:
    employees = get_all_employees()
except HRMSRequestError as exc:
    st.error(str(exc))
    st.info("Check the n8n and PostgreSQL connections, then refresh the page.")
    st.stop()

st.metric("Total employees", len(employees))
t_view, t_add, t_update, t_delete = st.tabs(["Employee List", "Add Employee", "Update Employee", "Delete Employee"])
with t_view:
    st.subheader("Employee Directory")
    if employees:
        left, right = st.columns([2, 1])
        query = left.text_input("Search directory", placeholder="Name, email, ID or role").strip().casefold()
        departments = sorted({e.get("department") or "Unassigned" for e in employees})
        selected_depts = right.multiselect("Department", departments, placeholder="All departments")
        fields = ("id", "first_name", "last_name", "email", "department", "designation", "joining_date")
        matches = [{k: e.get(k) for k in fields} for e in employees
                   if (not selected_depts or (e.get("department") or "Unassigned") in selected_depts)
                   and query in " ".join(str(e.get(k) or "") for k in fields).casefold()]
        st.caption(f"Showing {len(matches)} of {len(employees)} employees")
        if matches:
            report(matches, "employee_directory")
        else:
            st.info("Try another name or clear the department filter.")
    else:
        st.info("No employee records found.")
    if st.button("Refresh list"):
        st.rerun()
with t_add:
    st.subheader("Register Employee")
    with st.form("add_employee", clear_on_submit=True):
        c1, c2 = st.columns(2)
        first = c1.text_input("First name *")
        last = c2.text_input("Last name *")
        email = c1.text_input("Email *")
        department = c2.text_input("Department")
        designation = st.text_input("Designation")
        submit = st.form_submit_button("Add employee", type="primary")
    if submit:
        if not first.strip() or not last.strip() or not email.strip():
            st.error("First name, last name, and email are required.")
        else:
            try:
                create_employee({"first_name": first.strip(), "last_name": last.strip(), "email": email.strip(), "department": department.strip() or None, "designation": designation.strip() or None})
                saved("Employee record added successfully.")
            except HRMSRequestError as exc:
                show_error(exc)
with t_update:
    if not employees:
        st.info("Add an employee before updating a record.")
    else:
        options = {f"{e.get('id')} · {e.get('first_name','')} {e.get('last_name','')} ({e.get('email','')})": e for e in employees}
        selected = st.selectbox("Select employee", list(options), key="update_employee_select")
        person = options[selected]
        with st.form(f"update_{person['id']}"):
            c1, c2 = st.columns(2)
            first = c1.text_input("First name", value=person.get("first_name") or "")
            last = c2.text_input("Last name", value=person.get("last_name") or "")
            email = c1.text_input("Email", value=person.get("email") or "")
            department = c2.text_input("Department", value=person.get("department") or "")
            designation = st.text_input("Designation", value=person.get("designation") or "")
            submit = st.form_submit_button("Save changes", type="primary")
        if submit:
            if not first.strip() or not last.strip() or not email.strip():
                st.error("First name, last name, and email are required.")
            else:
                try:
                    update_employee({"id": int(person["id"]), "first_name": first.strip(), "last_name": last.strip(), "email": email.strip(), "department": department.strip() or None, "designation": designation.strip() or None})
                    saved("Employee record updated successfully.")
                except HRMSRequestError as exc:
                    show_error(exc)
with t_delete:
    if not employees:
        st.info("There are no employee records to delete.")
    else:
        options = {f"{e.get('id')} · {e.get('first_name','')} {e.get('last_name','')} ({e.get('email','')})": e for e in employees}
        selected = st.selectbox("Select employee", list(options), key="delete_employee_select")
        person = options[selected]
        st.warning(f"You are about to delete {person.get('first_name','')} {person.get('last_name','')}'s employee record. Linked leave and attendance records may also be deleted by the database.")
        confirm = st.checkbox("I confirm that I want to delete this record.", key=f"confirm_{person['id']}")
        if st.button("Delete employee", disabled=not confirm, type="primary"):
            try:
                delete_employee(person["id"])
                saved("Employee record deleted successfully.")
            except HRMSRequestError as exc:
                show_error(exc)

