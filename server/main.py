import uuid
import httpx
import asyncio
import fastapi 
import gamepad
import threading
from pathlib import Path
from processes import run
from typing import Literal
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from auth import SESSION_SECONDS, log_in, require_session
from game import click_genshin, genshin_running, start_genshin, stop_genshin
from fastapi import Depends, HTTPException, Request, Response, WebSocket, WebSocketDisconnect

STATIC = Path(__file__).resolve().parent / "static"
WHEP_URL = "http://127.0.0.1:8889/desktop/whep"
stop_event = threading.Event()
thread = None
stream_quality = None
input_socket = None      # the phone that controls the gamepad right now
INPUT_TIMEOUT = 0.3      # let go of everything after this many silent seconds

@asynccontextmanager
async def lifespan(app):
    # before yield: runs once at startup
    yield
    # after yield: runs once at shutdown
    stop_stream()

def stream_running():
    return thread is not None and thread.is_alive()

class LoginRequest(BaseModel):
    pin: str

class ClickRequest(BaseModel):
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)

app = fastapi.FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")

@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")

@app.post("/login")
def login(body: LoginRequest, response: Response):
    token = log_in(body.pin)
    response.set_cookie("session", token, max_age=SESSION_SECONDS,
                        httponly=True, samesite="strict", secure=True)
    return {"message": "Logged in."}

@app.post("/stream/start/{quality}", dependencies=[Depends(require_session)])
def start_stream(quality: Literal["high", "low"]):
    global thread, stream_quality
    if stream_running():
        if quality == stream_quality:
            return {"message": "Stream already running."}
        # FFmpeg can't change quality while it runs, so restart it.
        stop_stream()
        if stream_running():
            return {"message": "Still stopping, try again in a moment."}
    stop_event.clear()
    stream_quality = quality
    thread = threading.Thread(target=run, args=(stop_event, quality))
    thread.start()
    return {"message": f"Stream started in {quality} quality."}

@app.post("/stream/stop", dependencies=[Depends(require_session)])
def stop_stream():
    if not stream_running():
        return {"message": "Stream is not running."}
    stop_event.set()
    thread.join(timeout=15) ## Dw about the error here
    if thread.is_alive():
        return {"message": "Still stopping, try again in a moment."}
    return {"message": "Stream stopped."}

@app.post("/game/start", dependencies=[Depends(require_session)])
def start_game():
    if start_genshin():
        return {"message": "Genshin Impact started."}
    else:
        return {"message": "Failed to start Genshin Impact."}

@app.post("/game/stop", dependencies=[Depends(require_session)])
def stop_game():
    if stop_genshin():
        return {"message": "Genshin is closed."}
    return {"message": "Genshin is still running."}

@app.post("/game/click", dependencies=[Depends(require_session)])
def click_game(spot: ClickRequest):
    if not genshin_running():
        raise HTTPException(409, "Genshin isn't running.")
    if not click_genshin(spot.x, spot.y):
        raise HTTPException(500, "Run setup.ps1 again.")
    return {"message": "Clicked."}

@app.get("/status", dependencies=[Depends(require_session)])
def status():
    return {
        "stream_running": stream_running(),
        "stream_quality": stream_quality,
        "genshin_running": genshin_running(),
    }

@app.post("/whep", dependencies=[Depends(require_session)])
async def watch_start(request: Request):
    offer = await request.body()
    try:
        async with httpx.AsyncClient() as client:
            reply = await client.post(
                WHEP_URL, content=offer,
                headers={"Content-Type": "application/sdp"},
            )
    except httpx.ConnectError:
        raise HTTPException(503, "The stream is off.")
    if reply.status_code != 201:
        raise HTTPException(502, "No video right now. Is Genshin open?")

    # MediaMTX says where this viewing session lives: /desktop/whep/<id>
    session_id = reply.headers["Location"].split("/")[-1]
    return Response(
        reply.content, status_code=201, media_type="application/sdp",
        headers={"Location": f"/whep/{session_id}"},
    )

@app.delete("/whep/{session_id}", dependencies=[Depends(require_session)])
async def watch_stop(session_id: uuid.UUID):
    async with httpx.AsyncClient() as client:
        await client.delete(f"{WHEP_URL}/{session_id}")
    return {"message": "Stopped watching."}

@app.websocket("/input")
async def controller_input(ws: WebSocket):
    global input_socket
    try:
        require_session(ws.cookies.get("session"))
    except HTTPException:
        await ws.close()  # not logged in, so refuse the connection
        return
    await ws.accept()

    try:
        gamepad.init_gamepad()
    except Exception as error:
        print("Could not create the virtual controller:", error)
        await ws.close(1011, "No virtual controller. Is ViGEmBus installed?")
        return

    input_socket = ws  # the newest phone takes over from any older one
    try:
        while input_socket is ws:
            try:
                state = await asyncio.wait_for(ws.receive_json(), INPUT_TIMEOUT)
            except TimeoutError:
                gamepad.release()
                continue
            if input_socket is ws:
                gamepad.apply(state)
        await ws.close(4000, "Another device took over.")
    except WebSocketDisconnect:
        pass
    except (AttributeError, KeyError, TypeError, ValueError):
        await ws.close(1003, "That message wasn't a controller state.")
    finally:
        if input_socket is ws:
            input_socket = None
            gamepad.release()
