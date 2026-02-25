# ShortsUploader

A Python desktop application that uploads short videos (1-50 seconds) to **YouTube Shorts**, **Facebook Reels**, **Instagram Reels**, and **TikTok** — all in one click.

Credentials are stored locally in an AES-256 encrypted file. The GUI is built with Tkinter and uses a modern dark theme.

---

## Prerequisites

- **Python 3.10+** — [Download](https://www.python.org/downloads/)
- **pip** (included with Python)
- **ffprobe** (optional, for video duration detection) — comes with [FFmpeg](https://ffmpeg.org/download.html)

---

## Installation

```bash
# Clone or download this repository, then:
cd ShortsUploader
pip install -r requirements.txt
```

---

## Platform Setup

You need developer credentials for each platform you want to upload to.

### YouTube

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (or select an existing one).
3. Enable the **YouTube Data API v3** under *APIs & Services > Library*.
4. Go to *APIs & Services > Credentials* and create an **OAuth 2.0 Client ID** (Desktop application).
5. Download the JSON file and save it as `client_secrets.json`.
6. In the app, go to **Settings > Credentials** and browse to that file.

On first upload the app will open your browser for OAuth consent. After granting access, a `token.json` is saved locally for future runs.

### Facebook

1. Go to [Meta for Developers](https://developers.facebook.com/).
2. Create an app (type: **Business**).
3. Add the **Pages** and **Video** products.
4. Generate a **Page Access Token** with `pages_manage_posts`, `pages_read_engagement`, and `publish_video` permissions.
5. Copy your **Page ID** from your Facebook Page's *About* section.
6. Enter both in **Settings > Credentials**.

### Instagram

1. Instagram Reels use the same **Facebook Page Access Token** (see above).
2. Your Instagram account must be a **Professional** (Business or Creator) account linked to the Facebook Page.
3. Get your **Instagram Account ID**: in Graph API Explorer, call `GET /{page-id}?fields=instagram_business_account` — the `id` inside is your IG Account ID.
4. Enter the IG Account ID in **Settings > Credentials**.

### TikTok

1. Go to the [TikTok Developer Portal](https://developers.tiktok.com/).
2. Create an app and request **Content Posting API** access.
3. Once approved, note your **Client Key** and **Client Secret**.
4. Complete the OAuth flow to obtain an **Access Token** (scopes: `video.upload`, `video.publish`).
5. Enter all three values in **Settings > Credentials**.

---

## Running the App

```bash
python main.py
```

### Quick Start

1. Launch the app.
2. Go to **Settings > Credentials** and enter your platform credentials, then click **Save Credentials**.
3. On the main screen, click **Select Video** and choose a short video file.
4. Fill in the **Title**, **Description**, and **Tags**.
5. Check/uncheck the platforms you want to upload to.
6. Click **Upload to All** and watch the status panel update in real time.

---

## Building the .exe

On Windows, run the included build script:

```bat
build.bat
```

This uses PyInstaller to create a single-file executable at `dist/ShortsUploader.exe`. The exe includes the app icon and all hidden imports.

You can also run PyInstaller manually:

```bash
pyinstaller --onefile --windowed --icon=assets/icon.ico --name=ShortsUploader main.py
```

---

## Troubleshooting

### "client_secrets.json not found"
Make sure you downloaded the OAuth JSON from Google Cloud Console and set the correct path in Settings.

### YouTube OAuth window doesn't open
- Check that `google-auth-oauthlib` is installed (`pip install google-auth-oauthlib`).
- Delete `token.json` to force a fresh OAuth flow.

### Facebook/Instagram upload fails with "Invalid access token"
- Page Access Tokens can expire. Generate a long-lived token via the Graph API Explorer.
- Ensure the token has the required permissions.

### TikTok returns "Unauthorized"
- TikTok access tokens expire frequently. Re-authenticate and update the token in Settings.
- Verify your app has Content Posting API access approved.

### Video duration not detected
- Install FFmpeg and ensure `ffprobe` is on your system PATH.

### "Failed to decrypt credentials" warning
- This happens when `secret.key` was regenerated. Your old `credentials.enc` can no longer be read — re-enter your credentials in Settings.

### PyInstaller build fails
- Make sure all dependencies are installed: `pip install -r requirements.txt`.
- On Windows, run from a standard Command Prompt (not PowerShell ISE).

---

## File Structure

```
ShortsUploader/
├── main.py                   # Entry point
├── gui/
│   ├── main_window.py        # Main upload screen
│   └── settings_window.py    # Credentials settings
├── uploaders/
│   ├── youtube_uploader.py   # YouTube Shorts
│   ├── facebook_uploader.py  # Facebook Reels
│   ├── instagram_uploader.py # Instagram Reels
│   └── tiktok_uploader.py    # TikTok
├── core/
│   ├── credential_manager.py # AES-256 encryption
│   └── uploader_manager.py   # Thread orchestration
├── assets/
│   └── icon.ico              # App icon
├── requirements.txt
├── build.bat                 # PyInstaller build script
└── README.md
```

---

## License

This project is provided as-is for personal use.
