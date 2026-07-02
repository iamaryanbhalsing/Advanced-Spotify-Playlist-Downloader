# Advanced Spotify Playlist Downloader

A powerful, modern, and reliable tool to download entire Spotify playlists (public or private) with high-quality audio, proper metadata, and album artwork.

**Inspired by** the original `Spotify-Playlist-Downloader` but significantly improved.

---

## ✨ Features

- **High-quality downloads** using **yt-dlp** (much more reliable than pytubefix)
- **Parallel downloading** (configurable number of workers)
- **Rich metadata** embedded:
  - Artist, Title, Album
  - Track number, Release date
  - Album artwork
- **Smart YouTube search** with duration matching
- **Private playlist support** (with Spotify OAuth)
- **Progress bar** + detailed logging
- **Cross-platform** (Windows, macOS, Linux)
- **Duplicate skipping**
- **Clean filename sanitization**
- **Temporary file management** (auto cleanup)

---

## 🧑‍💻 Installation

1. **Clone or download** this project:

```bash
mkdir spotify-downloader-advanced && cd spotify-downloader-advanced
```

Create virtual environment (recommended):

```Bashpython -m venv venv
source venv/bin/activate    # On Windows: venv\Scripts\activate
```
Install dependencies:

```Bashpip install -r requirements.txt

```
```Setup

Go to Spotify Developer Dashboard
Create a new app and copy Client ID and Client Secret
Rename .env.example to .env and fill in your credentials:

envSPOTIFY_CLIENT_ID=your_client_id_here
SPOTIFY_CLIENT_SECRET=your_client_secret_here

# Optional: For private playlists only
# SPOTIFY_USERNAME=your_spotify_username
# SPOTIFY_REDIRECT_URI=http://localhost:8888/callback
```
---
## Usage
Basic Usage
```
python3 main.py "https://open.spotify.com/playlist/YOUR_PLAYLIST_ID"
```

Advanced Options
Bashpython main.py <playlist_url> \
  --output ./MyMusic \
  --workers 4 \
  --private

---

Project Structure
```bashspotify-downloader-advanced/
├── main.py                 # Main CLI script
├── requirements.txt        # Dependencies
├── .env.example            # Environment template [After Cloning You should make this file By your own]
├── README.md               # This file
└── downloads/              # Auto-created output folder
```

.env file Content
``` .env/
SPOTIFY_CLIENT_ID=your_client_id
SPOTIFY_CLIENT_SECRET=your_client_secret
# For private playlists:
# SPOTIFY_USERNAME=your_username
# SPOTIFY_REDIRECT_URI=http://localhost:8888/callback
```



```
MIT License
Copyright (c) 2026 Aryan Bhalsing
```

---
Logic Breakdown
## 1. Initialization Phase

Parse command line arguments (argparse)
Load environment variables (.env)
Create Spotify client:
Public mode: SpotifyClientCredentials (no login)
Private mode: SpotifyOAuth (with browser login flow)


## 2. Playlist Fetching (get_songs)

Extract playlist ID from URL
Use pagination (offset + limit=100) to fetch all tracks
Enrich each song with:
Track name, artists (joined with comma)
Album name, artwork URL
Duration (in seconds)
Track number, release date


## 3. Download Logic (process_song)
For each song (in parallel):

Sanitize filename (remove illegal characters)
Check if file already exists → skip if yes
YouTube Search (using yt-dlp):
Query: "{track} {artists} official audio"
Filter results by duration match (±10 seconds)

## Download Best Audio:
Uses bestaudio/best
Auto converts to 320kbps MP3
Duration filter to avoid wrong videos

## Download Artwork
Embed Metadata using eyed3:
Artist, Title, Album
Track number, Release year
Album cover (front)

Move to final location + cleanup temp files
---

## 📫 Contact & Socials

<p align="center">
  <a href="mailto:aryanbhalsing7090@gmail.com">
    <img src="https://img.shields.io/badge/Email-aryanbhalsing7090%40gmail.com-red?style=for-the-badge&logo=gmail" />
  </a>
  <a href="https://www.linkedin.com/in/iamaryanbhalsing">
    <img src="https://img.shields.io/badge/LinkedIn-iamaryanbhalsing-blue?style=for-the-badge&logo=linkedin" />
  </a>
  <a href="https://github.com/iamaryanbhalsing">
    <img src="https://img.shields.io/badge/GitHub-iamaryanbhalsing-black?style=for-the-badge&logo=github" />
  </a>
  <a href="https://leetcode.com/iamaryanbhalsing">
    <img src="https://img.shields.io/badge/LeetCode-Profile-orange?style=for-the-badge&logo=leetcode" />
  </a>
</p>

---

<p align="center">
  <img src="https://komarev.com/ghpvc/?username=iamaryanbhalsing&label=Profile%20views&color=0e75b6&style=flat" alt="Profile views" />
</p>

