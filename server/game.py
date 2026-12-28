import os
import time
import subprocess
from pathlib import Path

# Where click.exe looks for the spot to click, and where it writes how it went.
# See scripts/click.cs.
CLICK_FILE = Path(os.environ["LOCALAPPDATA"]) / "MyLameCloudGaming" / "click.txt"
RESULT_FILE = CLICK_FILE.with_name("click-result.txt")
RESULT_WAIT_SECONDS = 5

# click.exe exit code -> what to tell the player (None means it clicked)
CLICK_RESULTS = {
    0: None,
    1: "The click request got lost. Try again.",
    2: "Genshin's window wasn't found, or it's minimised.",
    3: "Something is covering Genshin on the PC.",
    4: "Windows refused the click.",
}


def genshin_running():
    result = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq GenshinImpact.exe"],
        capture_output=True, text=True,
    )
    return "GenshinImpact.exe" in result.stdout


def start_genshin():
    if genshin_running():
        return True
    subprocess.run(["schtasks", "/run", "/tn", "Genshin720"], check=True)
    for _ in range(30):
        if genshin_running():
            return True
        time.sleep(1)
    return False

def click_genshin(x, y):
    """Click once in the game. x and y go from 0 (left, top) to 1 (right, bottom).

    Returns None if it clicked, or a short reason why it didn't.
    """
    CLICK_FILE.parent.mkdir(parents=True, exist_ok=True)
    asked = time.time()
    CLICK_FILE.write_text(f"{x:.4f} {y:.4f}")
    # click.exe runs as administrator, which Genshin needs. This server doesn't.
    result = subprocess.run(["schtasks", "/run", "/tn", "GenshinClick"], capture_output=True)
    if result.returncode != 0:
        return "The click task is missing. Run setup.ps1 again."

    # schtasks only starts the task, so wait for click.exe to say how it went.
    deadline = asked + RESULT_WAIT_SECONDS
    while time.time() < deadline:
        time.sleep(0.1)
        try:
            if RESULT_FILE.stat().st_mtime < asked:
                continue  # an answer to an older click
            code = int(RESULT_FILE.read_text())
        except (OSError, ValueError):
            continue  # not written yet, or being written right now
        return CLICK_RESULTS.get(code, f"click.exe failed with code {code}.")
    return "click.exe didn't answer. If this keeps happening, run setup.ps1 again."

def stop_genshin():
    if not genshin_running():
        return True
    subprocess.run(["schtasks", "/end", "/tn", "Genshin720"])
    for _ in range(10):
        if not genshin_running():
            return True
        time.sleep(1)
    return False
