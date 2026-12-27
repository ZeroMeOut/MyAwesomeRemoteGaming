import fastapi 
import threading
from processes import run
from game import start_genshin, stop_genshin

app = fastapi.FastAPI()
stop_event = threading.Event()
thread = None

def stream_running():
    return thread is not None and thread.is_alive()

@app.get("/")
def ping():
    return {"message": "pong"}

@app.post("/stream/start")
def start_stream():
    global thread
    if stream_running():
        return {'message': 'Stream already running'}
    stop_event.clear()
    thread = threading.Thread(target=run, args=(stop_event,))
    thread.start()
    return {"message": "Stream started."}

@app.post("/stream/stop")
def stop_stream():
    if not stream_running():
        return {"message": "Stream is not running."}
    stop_event.set()
    thread.join(timeout=15) ## Dw about the error here
    if thread.is_alive():
        return {"message": "Still stopping, try again in a moment."}
    return {"message": "Stream stopped."}

@app.post("/game/start")
def start_game():
    if start_genshin():
        return {"message": "Genshin Impact started."}
    else:
        return {"message": "Failed to start Genshin Impact."}

@app.post("/game/stop")
def stop_game():
    if stop_genshin():
        return {"message": "Genshin is closed."}
    return {"message": "Genshin is still running."}
