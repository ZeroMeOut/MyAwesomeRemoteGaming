"""Starts, watches and stops MediaMTX and FFmpeg."""

import os
import time
import shutil
import socket
import threading
import subprocess
from game import genshin_running
from config import AUDIO_DEVICE, ENCODER, FFMPEG, ROOT, TAILSCALE_IP

MEDIAMTX_DIR = ROOT / "mediamtx"
# Where the Windows installer puts it, in case it isn't on PATH.
TAILSCALE_EXE = r"C:\Program Files\Tailscale\tailscale.exe"

RTSP_PORT = 8554
STREAM_URL = f"rtsp://127.0.0.1:{RTSP_PORT}/desktop"
CHECK_SECONDS = 3

# name -> (bitrate, how far it may burst)
QUALITIES = {
    "high": ("8M", "2M"),
    "low": ("4M", "1M"),
}

# name -> (extra filters after the capture, encoder options)
ENCODERS = {
    "intel": (
        ",hwmap=derive_device=qsv,format=qsv,"
        "vpp_qsv=w=trunc(iw*720/ih/2)*2:h=720:format=nv12",
        ["-c:v", "h264_qsv", "-preset", "veryfast", "-async_depth", "1"],
    ),
    # Untested. No resizing, because the game already runs at 720p.
    "nvidia": ("", ["-c:v", "h264_nvenc", "-preset", "p1", "-tune", "ull", "-rc", "cbr"]),
    "amd": ("", ["-c:v", "h264_amf", "-usage", "ultralowlatency", "-rc", "cbr"]),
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
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def tailscale_ip():
    """This PC's Tailscale IP, from config.toml or from Tailscale itself."""
    if TAILSCALE_IP:
        return TAILSCALE_IP
    exe = shutil.which("tailscale") or TAILSCALE_EXE
    try:
        result = subprocess.run([exe, "ip", "-4"], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    lines = result.stdout.split()
    return lines[0] if result.returncode == 0 and lines else None


def start_mediamtx():
    if port_open(RTSP_PORT):
        raise RuntimeError(f"Port {RTSP_PORT} is in use. Is MediaMTX already running?")

    # MediaMTX reads MTX_<SETTING> variables over mediamtx.yml, so the IP
    # doesn't have to be written into the file.
    env = os.environ.copy()
    ip = tailscale_ip()
    if ip:
        env["MTX_WEBRTCADDITIONALHOSTS"] = ip
    else:
        print("Couldn't get the Tailscale IP. Is Tailscale running? "
              "Devices on the tailnet may not get video.")

    process = subprocess.Popen(
        [str(MEDIAMTX_DIR / "mediamtx.exe"), str(MEDIAMTX_DIR / "mediamtx.yml")],
        cwd=MEDIAMTX_DIR, env=env,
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
    extra, encoder = ENCODERS[ENCODER]
    filters = "gfxcapture=window_title='^Genshin Impact':max_framerate=60" + extra + "[v]"
    return subprocess.Popen([
        FFMPEG, "-hide_banner", "-loglevel", "warning", "-nostdin",
        "-f", "dshow", "-audio_buffer_size", "20",
        "-i", f"audio={AUDIO_DEVICE}",
        "-map", "[v]", "-map", "0:a", 
        "-filter_complex", filters,
        "-fps_mode", "vfr",
        *encoder,
        "-b:v", bitrate, "-maxrate", bitrate, "-bufsize", burst,
        "-bf", "0", "-g", "120",
        "-c:a", "libopus", "-ar", "48000", "-b:a", "128k",
        "-application", "lowdelay", "-frame_duration", "10",
        "-f", "rtsp", "-rtsp_transport", "tcp", STREAM_URL,
    ])


def run(stop_event: threading.Event, quality="high", mediamtx=None):
    """Keep the stream going while Genshin is open. Ctrl+C stops everything.

    Pass a MediaMTX that is already started, or leave it out to start one here.
    Raises RuntimeError if MediaMTX stops without being asked to.
    """
    if mediamtx is None:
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
            raise RuntimeError("MediaMTX stopped unexpectedly. See the terminal on the PC.")
    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        # FFmpeg first, so it doesn't complain about losing MediaMTX.
        stop(ffmpeg)
        stop(mediamtx)


if __name__ == "__main__":
    run(threading.Event())
