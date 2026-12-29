from .api import request, as_rows

def get_all_employees():
    return as_rows(request("GET", "employees"))

def create_employee(data):
    return request("POST", "employees/create", json=data)

def update_employee(data):
    return request("PUT", "employees/update", json=data)

def delete_employee(employee_id):
    return request("DELETE", "employees/delete", json={"id": int(employee_id)})
