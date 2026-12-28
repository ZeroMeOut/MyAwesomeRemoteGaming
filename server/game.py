import os
import time
import subprocess
from pathlib import Path

# Where click.exe looks for the spot to click. See scripts/click.cs.
CLICK_FILE = Path(os.environ["LOCALAPPDATA"]) / "MyLameCloudGaming" / "click.txt"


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
    """Click once in the game. x and y go from 0 (left, top) to 1 (right, bottom)."""
    CLICK_FILE.parent.mkdir(exist_ok=True)
    CLICK_FILE.write_text(f"{x:.4f} {y:.4f}")
    # click.exe runs as administrator, which Genshin needs. This server doesn't.
    result = subprocess.run(["schtasks", "/run", "/tn", "GenshinClick"])
    return result.returncode == 0

def stop_genshin():
    if not genshin_running():
        return True
    subprocess.run(["schtasks", "/end", "/tn", "Genshin720"])
    for _ in range(10):
        if not genshin_running():
            return True
        time.sleep(1)
    return False
