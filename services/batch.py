"""Review bulk attendance locally before calling individual n8n webhooks."""
import re
from datetime import date

from services.api import HRMSRequestError
from services.attendance_service import absent_employees, check_in
from services.employee_service import get_all_employees
from services.leave_service import get_leave_history


def parse_batch(text, previous=""):
    text = " ".join(text.lower().strip(" .!").split())
    if not re.match(r"^(?:please )?check[ -]?in ", text) and not re.search(r"check[ -]?in", previous, re.I):
        return None
    text = re.sub(r"^(?:please )?check[ -]?in +", "", text)
    text = text.removesuffix(" today")
    if re.fullmatch(r"al{1,2} (?:employees|staff)|all", text):
        return "all"
    if re.fullmatch(r"(?:(?:employees?|ids?) +)?\d+(?:[, ]+\d+)+", text):
        return list(dict.fromkeys(str(int(i)) for i in re.findall(r"\d+", text) if len(i)<16))
    return None


def preview(selection, day):
    people = {str(r["id"]): r for r in get_all_employees()}
    absent = {str(r["employee_id"]) for r in absent_employees(day)}
    leave = {str(r["employee_id"]) for r in get_leave_history(status="approved")
             if str(r.get("status")).strip().lower() == "approved"
             and str(r["start_date"])[:10] <= str(day) <= str(r["end_date"])[:10]}
    rows = []
    for key in people if selection == "all" else selection:
        employee = people.get(key, {})
        state = ("Unknown ID" if not employee else "Approved leave" if key in leave
                 else "Ready" if key in absent else "Not listed as absent")
        rows.append({"ID": key, "Employee": " ".join(employee.get(k) or "" for k in ("first_name","last_name")),
                     "Status": state})
    return rows


def execute(rows, day):
    if day != date.today():
        raise HRMSRequestError("Date changed. Create a new preview.")
    ids = [r["ID"] for r in rows if r["Status"] == "Ready"]
    fresh = preview(ids, day)
    original = {r["ID"]: r for r in rows}
    results = []
    for row in fresh:
        key = row["ID"]
        if row != original[key] or date.today() != day:
            results.append(f"#{key} skipped · details or attendance changed")
            continue
        try:
            data = check_in(key)
            if isinstance(data, dict) and data.get("check_in"):
                results.append(f"#{key} checked in at {data['check_in']}")
            else:
                results.append(f"#{key} unconfirmed · verify attendance before retrying")
        except HRMSRequestError as exc:
            results.append(f"#{key} · {exc}")
    return results
