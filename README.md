# SEMI-HRMS

**Employee records, leave requests and attendance in one Streamlit workspace.**

A manager can check who is absent, review pending leave and ask the assistant for a headcount by department. The dashboard and the assistant use the same n8n workflows.

![n8n master agent and three specialist agents](architecture.png)

## How it works

Streamlit sends requests to 14 operations backed by PostgreSQL. A separate chat webhook at `ai/hrms` routes questions to employee, leave and attendance agents using Groq. The assistant can call tools that change records.

| Module | Operations |
| --- | --- |
| Employees | List, create, edit and delete records |
| Leave | Apply, approve, reject, review history and check balances |
| Attendance | Check in and out, list late arrivals and absences, generate monthly reports |

## Run a local demo

Use an isolated test database and fictional employees. The workflows support writes and deletions. Keep the webhooks private. Add authentication, role checks and approval for sensitive actions before using real HR data.

1. Create an empty PostgreSQL database. Run [schema.sql](schema.sql) in pgAdmin. The sample policy allows 14 annual and 10 casual days.
2. Import the JSON files from `workflows/` into n8n. Assign your PostgreSQL credential to the database nodes. Publish the 14 operational workflows.
3. For chat, configure Groq credentials on the language model nodes in the master workflow. Check the tool URLs before publishing it. They assume n8n can reach itself at `http://localhost:5678/webhook`.
4. From the project root, run the following commands in a Python virtual environment.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

The client defaults to `http://localhost:5678/webhook`. Set `HRMS_N8N_BASE_URL` for a different host. This setting only changes the Streamlit client.

## Try it

Create a fictional employee, submit a leave request and ask **Which leave requests are pending?** Compare the answer with the Leave page, then approve the request and check the balance.

## Source guide

- `app.py` and `pages/` contain the dashboard, forms and chat interface.
- `services/` contains webhook clients, batch handling and UI styling.
- `workflows/` contains 15 inactive n8n exports without credential bindings or pinned data.
- `schema.sql` defines the tables, constraints and sample leave policy.
