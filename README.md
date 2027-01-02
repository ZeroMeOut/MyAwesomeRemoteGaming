## My Awesome Remote Gaming
A little remote gaming setup I made to play a certain gacha anime game, using mediamtx, ffmpeg, vigembus, and tailscale.

## Smol video showcase
[YouTube Link](https://youtu.be/vD1kf975plE)


## Prerequisites

**On the gaming PC**

| What | Why | Notes |
|---|---|---|
| Windows 11 or an up-to-date Windows 10 | Window capture, scheduled tasks, virtual controller | Everything here is Windows-only |
| Intel, NVIDIA or AMD GPU | Encodes the video | Pick yours with `encoder` in `config.toml`. **Only Intel has been tested**, and integrated Intel graphics is fine |
| Genshin Impact | The game | You need the full path to `GenshinImpact.exe` |
| [Git](https://git-scm.com/download/win) | To get this repo | |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | Installs Python 3.14 and the packages | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| [FFmpeg](https://www.gyan.dev/ffmpeg/builds/) **8.1 or newer**, full build | Captures and encodes the game | Needs `gfxcapture` and the encoder for your GPU (see the check below) |
| [MediaMTX](https://github.com/bluenviron/mediamtx/releases) | Sends the video to the browser | `mediamtx_vX.Y.Z_windows_amd64.zip`. Tested with v1.23.0 |
| [ViGEmBus](https://github.com/nefarius/ViGEmBus/releases) driver | The virtual Xbox controller | Install it before the setup below. It is no longer maintained |
| [Tailscale](https://tailscale.com/download) | Private network between the PC and your devices | Log in with the same account on every device |
| A "what you hear" recording device | Game audio | **Stereo Mix** (Sound settings → More sound settings → Recording → right-click → Show disabled devices → Enable), or a virtual cable such as VB-Cable |

**On the device you play from**

- Tailscale, logged in to the same tailnet.
- A recent Chromium-based browser (Chrome, Edge) is the safest bet for controller support.
- A controller, if you want to play rather than just watch.

**In the Tailscale admin console** ([DNS page](https://login.tailscale.com/admin/dns))

- **MagicDNS** turned on.
- **HTTPS Certificates** turned on. The login cookie is HTTPS-only, and browsers only allow controllers on HTTPS pages.

Check FFmpeg has what it needs:

```powershell
ffmpeg -hide_banner -filters  | findstr gfxcapture
ffmpeg -hide_banner -encoders | findstr h264_qsv
```

Both should print a line. For NVIDIA, look for `h264_nvenc` instead of `h264_qsv`,
and for AMD, `h264_amf`.

> **Account risk:** the controller and the title-screen click are simulated input.
> I don't know how HoYoverse treats that, and it could get an account banned. Use a
> spare account, or just watch.


## Setup

Run these in PowerShell from the folder you want the project in.

**1. Get the code and the Python packages**

```powershell
git clone https://github.com/ZeroMeOut/MyAwesomeRemoteGaming.git
cd MyAwesomeRemoteGaming
$env:VGAMEPAD_SKIP_VIGEMBUS_INSTALL = "true"
uv sync
```

The `$env:` line stops the `vgamepad` package from opening its own, older ViGEmBus
installer.

**2. Add MediaMTX**

Unzip the MediaMTX release and copy **only `mediamtx.exe`** into the `mediamtx\`
folder. Keep the repo's `mediamtx.yml`, not the one in the zip.

**3. Create your config**

```powershell
Copy-Item config.example.toml config.toml
ffmpeg -hide_banner -list_devices true -f dshow -i dummy   # find your audio device name
```

Edit `config.toml`:

- `pin`: what you'll type to log in.
- `ffmpeg`: the full path to `ffmpeg.exe`.
- `audio_device`: the exact name from the list above, for example `Stereo Mix (Realtek(R) Audio)`.
- `encoder`: `"intel"`, `"nvidia"` or `"amd"`.
- `tailscale_ip`: leave it out. The server asks Tailscale. Only set it if the
  terminal says it couldn't get the IP.

**If the PC has two GPUs** (most gaming laptops), tell Windows which one FFmpeg
should use. Go to Settings → System → Display → Graphics, add the same `ffmpeg.exe`,
and choose **Power saving** for `"intel"`, or **High performance** for `"nvidia"` or
`"amd"`.

**4. Create the scheduled tasks (once, as administrator)**

Open PowerShell **as administrator**, go to the project folder, and run:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -GamePath "C:\path\to\Genshin Impact game\GenshinImpact.exe"
```

This creates two tasks: `Genshin720` (starts the game at 720p, windowed, as
administrator) and `GenshinClick` (the title-screen click). It also compiles
`click.exe` into `C:\Program Files\MyAwesomeCloudGaming\`.

Run it again whenever `scripts\click.cs` changes or the game moves.

**5. Let the video through Windows Firewall**

The video goes straight from MediaMTX to your browser over UDP port 8189. Allow
it from the tailnet only (administrator PowerShell, once):

```powershell
New-NetFirewallRule -DisplayName "MediaMTX WebRTC (tailnet)" -Direction Inbound -Protocol UDP -LocalPort 8189 -RemoteAddress 100.64.0.0/10 -Action Allow
```

**6. Put the server on your tailnet with HTTPS (once)**

```powershell
tailscale serve --bg 8000
```

`tailscale serve status` shows the address, `https://<pc-name>.<tailnet>.ts.net`.
This stays on after reboots until you run `tailscale serve reset`.


## Running it

Start the server from the project folder (a normal PowerShell, not administrator):

```powershell
uv run uvicorn main:app --app-dir server --host 127.0.0.1 --port 8000
```

It only listens on `127.0.0.1`. Tailscale serve is the only way in, so it isn't
reachable from your local network or the internet.

The PC has to stay awake, signed in and unlocked while you play.

Then, on the device you play from:

1. Open `https://<pc-name>.<tailnet>.ts.net` and log in with your PIN.
2. **Game → Start**, and wait until it says *on*.
3. **Stream → Start**. Pick *High* on Wi-Fi, *Low* on mobile data.
4. **Watch**. Use **Tap to click** to get past the title screen.
5. To play, tick **Use controller**. If it says the controller needs setup,
   follow the link once. The setup is saved in that browser.

Press Ctrl+C in the server's terminal to stop. It stops the stream too.

## Structure
```
MyAwesomeRemoteGaming/
├── README.md
├── .gitignore
├── .python-version           Python version for uv
├── pyproject.toml            Python packages the project needs
├── uv.lock                   exact package versions
├── config.example.toml       placeholder settings, copy to config.toml
├── config.toml               your PIN, FFmpeg path and audio device (ignored)
│
├── server/
│   ├── main.py               web routes, video setup, controller WebSocket
│   ├── config.py             reads config.toml
│   ├── auth.py               PIN, login sessions, lockout
│   ├── processes.py          starts, watches and stops MediaMTX + FFmpeg
│   ├── game.py               starts, stops and clicks in Genshin
│   ├── gamepad.py            virtual Xbox controller
│   └── static/
│       ├── index.html        control page and video player
│       ├── controller.html   one-time controller setup
│       └── gamepad.js        turns any controller into one layout
│
├── mediamtx/
│   ├── mediamtx.yml          MediaMTX settings
│   └── mediamtx.exe          downloaded separately (ignored)
│
└── scripts/
    ├── setup.ps1             run once as administrator, creates the scheduled tasks
    └── click.cs              the title screen click, compiled by setup.ps1
```

## Random Ramblings
While I was chudding my life away I remembered this [tweet](https://x.com/lauriewired/status/2070898032762323262?s=20) talking about how efficient cloud gaming is compared to owning a GPU. While I think that's crazy, I thought to myself "Hmm I think I can make something like that", and that's what led me down this rabbit hole of cloud gaming, then remote gaming cause I am too broke atm to rent a GPU in the cloud. With a mix of some concepts I came up with and some concepts an LLM came up with (cause I have no one to talk to), it was possible to make this come to life. Learned a bunch, still learning a bunch (like whep, you should see a commit where I said I don't understand it as I am pretty new to that), but it was fun to make. Till next time adventurers :).
