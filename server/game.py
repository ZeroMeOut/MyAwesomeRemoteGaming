import time
import subprocess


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

def stop_genshin():
    if not genshin_running():
        return True
    subprocess.run(["schtasks", "/end", "/tn", "Genshin720"])
    for _ in range(10):
        if not genshin_running():
            return True
        time.sleep(1)
    return False
