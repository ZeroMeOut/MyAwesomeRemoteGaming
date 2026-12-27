"""Starts, watches and stops MediaMTX and FFmpeg."""

import time
import socket
import threading
import subprocess
from game import genshin_running
from config import AUDIO_DEVICE, FFMPEG, ROOT

MEDIAMTX_DIR = ROOT / "mediamtx"

RTSP_PORT = 8554
STREAM_URL = f"rtsp://127.0.0.1:{RTSP_PORT}/desktop"
CHECK_SECONDS = 3

# name -> (bitrate, how far it may burst)
QUALITIES = {
    "high": ("8M", "2M"),
    "low": ("4M", "1M"),
}


def port_open(port):
    """True if something on this PC is listening on the port."""
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def is_running(process):
    return process is not None and process.poll() is None


def stop(process):
    if is_running(process):
        process.terminate()
        process.wait(timeout=5)


def start_mediamtx():
    if port_open(RTSP_PORT):
        raise RuntimeError(f"Port {RTSP_PORT} is in use. Is MediaMTX already running?")

    process = subprocess.Popen(
        [str(MEDIAMTX_DIR / "mediamtx.exe"), str(MEDIAMTX_DIR / "mediamtx.yml")],
        cwd=MEDIAMTX_DIR,
    )

    # Wait until it accepts connections, or FFmpeg would fail to connect.
    for _ in range(20):
        if not is_running(process):
            raise RuntimeError("MediaMTX closed while starting. See its output above.")
        if port_open(RTSP_PORT):
            return process
        time.sleep(0.5)

    stop(process)
    raise RuntimeError("MediaMTX did not start listening in time.")


def start_ffmpeg(quality):
    bitrate, burst = QUALITIES[quality]
    filters = (
        "gfxcapture=window_title='^Genshin Impact':max_framerate=60,"
        "hwmap=derive_device=qsv,format=qsv,"
        "vpp_qsv=w=trunc(iw*720/ih/2)*2:h=720:format=nv12[v]"
    )
    return subprocess.Popen([
        FFMPEG, "-hide_banner", "-loglevel", "warning", "-nostdin",
        "-f", "dshow", "-audio_buffer_size", "20",
        "-i", f"audio={AUDIO_DEVICE}",
        "-map", "[v]", "-map", "0:a", 
        "-filter_complex", filters,
        "-fps_mode", "vfr",
        "-c:v", "h264_qsv", "-preset", "veryfast", "-async_depth", "1",
        "-b:v", bitrate, "-maxrate", bitrate, "-bufsize", burst,
        "-bf", "0", "-g", "120",
        "-c:a", "libopus", "-ar", "48000", "-b:a", "128k",
        "-application", "lowdelay", "-frame_duration", "10",
        "-f", "rtsp", "-rtsp_transport", "tcp", STREAM_URL,
    ])


def run(stop_event: threading.Event, quality="high"):
    """Keep the stream going while Genshin is open. Ctrl+C stops everything."""
    mediamtx = start_mediamtx()
    ffmpeg = None
    print("MediaMTX is ready. Waiting for Genshin...")
    try:
        while is_running(mediamtx) and not stop_event.is_set():
            if not is_running(ffmpeg) and genshin_running():
                print("Starting FFmpeg")
                ffmpeg = start_ffmpeg(quality)
            stop_event.wait(CHECK_SECONDS)
            
        if not stop_event.is_set():
            print("MediaMTX stopped unexpectedly.")
    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        # FFmpeg first, so it doesn't complain about losing MediaMTX.
        stop(ffmpeg)
        stop(mediamtx)


if __name__ == "__main__":
    run(threading.Event())
