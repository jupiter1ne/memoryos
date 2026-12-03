# Jupiter Studio — Manifest V3 Browser Extension

Replaces cloud Copilot sidebars: highlight text or grab the current page / YouTube video and send it straight to your local Jupiter Studio (`http://127.0.0.1:7860` or `http://127.0.0.1:7861`).

## Load in Chrome / Microsoft Edge (30 seconds)
1. Start Jupiter Studio:
   ```powershell
   cd C:\Dev\memoryos-v2
   python -B apps\jupiter_studio.py --port 7860
   ```
2. Open `chrome://extensions` (or `edge://extensions`).
3. Enable **Developer mode**.
4. Click **Load unpacked** and select `C:\Dev\memoryos-v2\extension`.
5. Pin **Jupiter Studio — Local AI Companion** or right-click any selection/page -> **Ask Jupiter Studio about selection**.

## Load in Firefox
1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on...** and select `C:\Dev\memoryos-v2\extension\manifest.json`.
