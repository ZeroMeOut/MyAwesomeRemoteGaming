## My Lame Cloud Gaming
I am bored and tired of life


## Structure
```
MyLameCloudGaming/
├── README.md                 setup steps and versions needed
├── .gitignore
├── config.example.toml       placeholder values, committed
├── config.toml               your real paths and PIN, ignored
│
├── server/
│   ├── main.py               starts everything, web routes
│   ├── config.py             reads config.toml
│   ├── auth.py               PIN, sessions, MediaMTX auth check
│   ├── processes.py          starts, watches and stops MediaMTX + FFmpeg
│   ├── game.py               runs the Genshin task, checks if it's open
│   └── static/               viewer page: HTML, CSS, JavaScript
│
├── input_helper/             later: virtual controller, tap-to-click
│
├── mediamtx/
│   ├── mediamtx.yml          committed
│   └── mediamtx.exe          ignored
│
└── scripts/
    └── setup.ps1             creates the scheduled task, run once
```
