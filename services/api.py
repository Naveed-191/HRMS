import os
import requests

BASE_URL = os.getenv("HRMS_N8N_BASE_URL", "http://localhost:5678/webhook").rstrip("/")
TIMEOUT = 30

class HRMSRequestError(RuntimeError):
    pass

def _unwrap(result):
    while isinstance(result, list) and len(result) == 1:
        result = result[0]
    if isinstance(result, dict):
        if result.get("success") is False or result.get("ok") is False:
            raise HRMSRequestError(result.get("message") or result.get("reply") or result.get("error") or "n8n did not confirm completion. Check affected records before retrying.")
        if "data" in result:
            return result["data"]
        if "body" in result and isinstance(result["body"], (dict, list)):
            return _unwrap(result["body"])
    return result

def request(method, path, *, params=None, json=None):
    try:
        response = requests.request(method, f"{BASE_URL}/{path.lstrip('/')}", params=params, json=json, timeout=TIMEOUT)
    except requests.exceptions.Timeout as exc:
        raise HRMSRequestError("n8n took too long to respond. Please try again.") from exc
    except requests.exceptions.ConnectionError as exc:
        raise HRMSRequestError("Could not connect to n8n. Make sure n8n is running.") from exc
    except requests.exceptions.RequestException as exc:
        raise HRMSRequestError(f"The request could not be sent: {exc}") from exc
    try:
        payload = response.json()
    except ValueError as exc:
        raise HRMSRequestError(f"n8n returned a non-JSON response (HTTP {response.status_code}).") from exc
    if not response.ok:
        message = payload.get("message", "Request failed.") if isinstance(payload, dict) else "Request failed."
        raise HRMSRequestError(f"HTTP {response.status_code}: {message}")
    return _unwrap(payload)

def as_rows(result):
    result = _unwrap(result)
    if result is None:
        return []
    if isinstance(result, dict):
        for key in ("rows", "employees", "requests", "records", "data"):
            if isinstance(result.get(key), list):
                return result[key]
        return [result]
    if isinstance(result, list):
        return result
    raise HRMSRequestError("n8n returned an unexpected response instead of a list.")

def ask_master_agent(message, session_id):
    """Send a chat message to the n8n HRMS Master Agent webhook."""
    result = request("POST", "ai/hrms", json={"message": message, "sessionId": session_id})
    if not isinstance(result, dict):
        raise HRMSRequestError("The Master Agent returned an unexpected response.")
    if result.get("success") is False:
        raise HRMSRequestError(result.get("reply") or result.get("message") or "Master Agent request failed.")
    reply = result.get("reply") or result.get("output") or result.get("message")
    if not reply:
        raise HRMSRequestError("The Master Agent response did not include a reply.")
    return {"reply": str(reply), "agents_used": result.get("agents_used", [])}
