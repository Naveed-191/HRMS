from .api import request, as_rows

def apply_leave(data):
    return request("POST", "leaves/apply", json=data)

def get_leave_history(employee_id=None, status=None):
    params = {}
    if employee_id is not None:
        params["employee_id"] = int(employee_id)
    if status and status != "all":
        params["status"] = status
    return as_rows(request("GET", "leaves/history", params=params))

def get_leave_balance(employee_id, year):
    return as_rows(request("GET", "leaves/balance", params={"employee_id": int(employee_id), "year": int(year)}))

def review_leave(leave_id, reviewer, note="", decision="approve"):
    action = "approve" if decision == "approve" else "reject"
    return request("PUT", f"leaves/{action}", json={"id": int(leave_id), "reviewed_by": reviewer.strip(), "review_note": note.strip()})
