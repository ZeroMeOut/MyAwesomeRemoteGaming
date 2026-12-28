## My Lame Remote Gaming
A little remote gaming setup I made to play a certain gacha anime game, using mediamtx, ffmpeg, and tailscale.



## Structure
```
MyLameCloudGaming/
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
