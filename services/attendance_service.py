from .api import request, as_rows

def check_in(employee_id):
    return request("POST", "attendance/check-in", json={"employee_id": int(employee_id)})

def check_out(employee_id):
    return request("POST", "attendance/check-out", json={"employee_id": int(employee_id)})

def late_arrivals(date):
    return as_rows(request("GET", "attendance/late", params={"date": str(date)}))

def absent_employees(date):
    return as_rows(request("GET", "attendance/absent", params={"date": str(date)}))

def monthly_report(month):
    return as_rows(request("GET", "attendance/report", params={"month": str(month)}))
