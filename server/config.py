"""Reads config.toml, so paths and secrets stay out of the code."""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

try:
    with open(ROOT / "config.toml", "rb") as f:
        settings = tomllib.load(f)
    PIN = settings["pin"]
    FFMPEG = settings["ffmpeg"]
    AUDIO_DEVICE = settings["audio_device"]
    # Optional. Leave it out and the server asks Tailscale instead.
    TAILSCALE_IP = settings.get("tailscale_ip", "")
    ENCODER = settings.get("encoder", "intel")
except FileNotFoundError:
    raise SystemExit("config.toml is missing. Copy config.example.toml to config.toml and fill it in.")
except KeyError as missing:
    raise SystemExit(f"config.toml has no {missing} setting. See config.example.toml.")

if not isinstance(PIN, str):
    raise SystemExit('The PIN in config.toml needs quotes, like pin = "123456".')
if ENCODER not in ("intel", "nvidia", "amd"):
    raise SystemExit('encoder in config.toml must be "intel", "nvidia" or "amd".')
