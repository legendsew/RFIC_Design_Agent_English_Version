import requests
import json
from pathlib import Path
from getpass import getpass
import hashlib
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))
API_BASE_URL = "https://rfic-gpt.com"
LOGIN_URL = f"{API_BASE_URL}/icprophet/user/login"
TOKEN_FILE = Path("./json/token.json")
USRID_FILE = Path("./json/usrid.json")


def save_token(token):
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(
        json.dumps({"token": token, "site": API_BASE_URL}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def load_token():
    if not TOKEN_FILE.exists():
        return None
    try:
        data = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
        if data.get("site") != API_BASE_URL:
            return None
        token = data.get("token")
        return token if isinstance(token, str) and token.strip() else None
    except (OSError, ValueError):
        return None


def login():
    while True:
        user_name = input("Account (q to quit): ").strip()
        if user_name.lower() == "q":
            raise SystemExit("Login cancelled.")
        password = getpass("Password: ")
        if not user_name or not password:
            print("Account and password cannot be empty. Please re-enter both.\n")
            continue
        payload = {
            "user_name": user_name,
            "login_type": "password",
            "login_source": "user",
            "password": hashlib.md5(password.encode("utf-8")).hexdigest(),
            "user_id": ""
        }
        try:
            response = requests.post(LOGIN_URL, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError):
            print("Login request or response failed. Check the connection and try again.\n")
            continue
        if data.get("code") != 0:
            print(f"Login failed: {data.get('message', 'Unknown error')}")
            print("Re-enter both credentials. Quit and wait if the account is locked or rate-limited.\n")
            continue
        token = (data.get("result") or {}).get("token")
        if not isinstance(token, str) or not token.strip():
            print("The server did not return a valid token. Please log in again.\n")
            continue
        save_token(token)
        print("Login succeeded.")
        return token


def create_session(token):
    session = requests.Session()
    session.headers.update({
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json;charset=UTF-8",
        "User-Token": token,
        "Accept-Language": "en-US,en;q=0.9"
    })
    return session


def get_session():
    token = load_token()
    if not token:
        print("No valid overseas-site token is available. Login is required.")
        token = login()
    else:
        print("Using the saved overseas-site token.")
    return create_session(token)


def save_usrid(usrid):
    USRID_FILE.parent.mkdir(parents=True, exist_ok=True)
    USRID_FILE.write_text(
        json.dumps({"usrid": usrid, "site": API_BASE_URL}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def get_usrid():
    response = session.post(
        f"{API_BASE_URL}/icprophet/user/info",
        json={"user_id": ""},
        timeout=30
    )
    response.raise_for_status()
    data = response.json()
    result = data.get("result") or {}
    if data.get("code") != 0 or not isinstance(result, dict) or not result.get("eid"):
        print(f"Account validation failed: {data.get('message', 'Missing user ID')}")
        return None
    save_usrid(result["eid"])
    return result["eid"]


if __name__ == "__main__":
    while True:
        session = get_session()
        if get_usrid() is not None:
            break
        TOKEN_FILE.unlink(missing_ok=True)
        USRID_FILE.unlink(missing_ok=True)
        print("The token is invalid. Please log in again.")
else:
    token = load_token()
    if not token:
        raise RuntimeError("Run rfic_certify.py to authenticate with https://rfic-gpt.com first.")
    session = create_session(token)
    if get_usrid() is None:
        TOKEN_FILE.unlink(missing_ok=True)
        USRID_FILE.unlink(missing_ok=True)
        raise RuntimeError("Overseas authentication expired. Run rfic_certify.py again.")
