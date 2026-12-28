## Honestly this is not really needed because everything is private, but just incase it's a shared tailnet or something idk
import time
import secrets
from config import PIN
from fastapi import Cookie, HTTPException


SESSION_SECONDS = 12 * 60 * 60
MAX_WRONG = 5
LOCK_SECONDS = 5 * 60

sessions = {}      # token -> time it expires
wrong = 0
locked_until = 0


def log_in(pin):
    global wrong, locked_until
    if time.time() < locked_until:
        raise HTTPException(429, "Too many tries. Wait a few minutes.")
    if not secrets.compare_digest(pin.encode(), PIN.encode()):
        wrong += 1
        if wrong >= MAX_WRONG:
            wrong = 0
            locked_until = time.time() + LOCK_SECONDS
        raise HTTPException(401, "Wrong PIN.")
    wrong = 0
    now = time.time()
    # Forget logins that have run out, so the list doesn't grow forever.
    for old, expires in list(sessions.items()):
        if expires < now:
            del sessions[old]
    token = secrets.token_urlsafe(32)
    sessions[token] = now + SESSION_SECONDS
    return token


def require_session(session: str | None = Cookie(default=None)):
    if sessions.get(session, 0) < time.time():
        raise HTTPException(401, "Please log in.")
