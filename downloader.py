# /home/workdir/spotify-downloader-advanced/main.py
import argparse
import os
import sys
import logging
import tempfile
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth
from tqdm import tqdm
import eyed3
import urllib.request
from yt_dlp import YoutubeDL

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

load_dotenv()

def get_spotify_client(public_only=True):
    """Get Spotify client, support public or authenticated."""
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI", "http://localhost:8888/callback")
    
    if public_only or not os.getenv("SPOTIFY_USERNAME"):
        auth_manager = SpotifyClientCredentials(client_id=client_id, client_secret=client_secret)
    else:
        scope = "playlist-read-private"
        auth_manager = SpotifyOAuth(client_id=client_id, client_secret=client_secret,
                                  redirect_uri=redirect_uri, scope=scope, username=os.getenv("SPOTIFY_USERNAME"))
    
    return spotipy.Spotify(auth_manager=auth_manager)

def sanitize_filename(name):
    """Sanitize filename."""
    bad_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
    for char in bad_chars:
        name = name.replace(char, '_')
    return name.strip()

def download_audio(url, output_path, duration=None):
    """Download audio using yt-dlp with best quality."""
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': str(output_path),
        'quiet': True,
        'no_warnings': True,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '320',
        }],
        'noplaylist': True,
    }
    
    if duration:
        ydl_opts['match_filter'] = f'duration < {duration + 30}'
    
    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return ydl.prepare_filename(info).replace('.webm', '.mp3').replace('.m4a', '.mp3')
    except Exception as e:
        logger.warning(f"Download failed for {url}: {e}")
        return None

def get_best_youtube_url(song):
    """Search YouTube for best match."""
    query = f"{song['track_name']} {song['artists']} official audio"
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': True,
        'default_search': 'ytsearch5',
    }
    
    try:
        with YoutubeDL(ydl_opts) as ydl:
            result = ydl.extract_info(query, download=False)
            if 'entries' in result:
                for entry in result['entries']:
                    if entry and abs(entry.get('duration', 0) - song.get('track_length', 0)) <= 10:
                        return f"https://youtube.com/watch?v={entry['id']}"
        return None
    except Exception:
        return None

def add_metadata(mp3_path, song, artwork_path):
    """Add metadata and artwork to MP3."""
    try:
        audiofile = eyed3.load(mp3_path)
        if audiofile is None:
            audiofile = eyed3.load(mp3_path) or eyed3.core.AudioFile()
        
        audiofile.tag.artist = song.get('artists')
        audiofile.tag.title = song.get('track_name')
        audiofile.tag.album = song.get('album_name')
        audiofile.tag.album_artist = song.get('album_artist')
        audiofile.tag.track_num = song.get('track_number')
        audiofile.tag.release_date = song.get('release_date')
        
        if artwork_path and os.path.exists(artwork_path):
            with open(artwork_path, 'rb') as img:
                audiofile.tag.images.set(3, img.read(), 'image/jpeg')
        
        audiofile.tag.save(version=eyed3.id3.ID3_V2_3)
        return True
    except Exception as e:
        logger.warning(f"Metadata error: {e}")
        return False

def process_song(song, output_dir, temp_dir):
    """Process a single song."""
    file_name = f"{sanitize_filename(song['artists'])} - {sanitize_filename(song['track_name'])}.mp3"
    mp3_path = output_dir / file_name
    
    if mp3_path.exists():
        logger.info(f"Already exists: {file_name}")
        return True
    
    # Get YouTube URL
    yt_url = get_best_youtube_url(song)
    if not yt_url:
        logger.warning(f"No YouTube match for: {song['track_name']}")
        return False
    
    # Download
    temp_mp3 = temp_dir / f"temp_{song['track_name']}.mp3"
    downloaded = download_audio(yt_url, temp_mp3, song.get('track_length'))
    
    if not downloaded or not os.path.exists(downloaded):
        return False
    
    # Download artwork
    artwork_path = None
    if song.get('img_url'):
        artwork_path = temp_dir / "artwork.jpg"
        try:
            urllib.request.urlretrieve(song['img_url'], artwork_path)
        except Exception:
            artwork_path = None
    
    # Add metadata
    shutil.move(downloaded, mp3_path)
    success = add_metadata(mp3_path, song, artwork_path)
    
    logger.info(f"Downloaded: {file_name}")
    return success

def get_songs(playlist_url, sp):
    """Fetch all songs from playlist."""
    playlist_id = playlist_url.split("/")[-1].split("?")[0]
    
    # Get playlist info
    playlist = sp.playlist(playlist_id, fields="name,tracks,total")
    playlist_name = sanitize_filename(playlist['name'])
    
    songs = []
    offset = 0
    limit = 100
    
    while True:
        results = sp.playlist_tracks(playlist_id, offset=offset, limit=limit, fields="items(track(name,artists,album,duration_ms,track_number,id))")
        
        for item in results['items']:
            track = item['track']
            if not track:
                continue
            song = {
                'track_name': track['name'],
                'artists': ', '.join([a['name'] for a in track['artists']]),
                'album_name': track['album']['name'],
                'album_artist': track['album']['artists'][0]['name'] if track['album']['artists'] else '',
                'track_length': track['duration_ms'] // 1000,
                'track_number': track.get('track_number'),
                'release_date': track['album'].get('release_date'),
                'img_url': track['album']['images'][0]['url'] if track['album']['images'] else None,
                'spotify_id': track['id']
            }
            songs.append(song)
        
        offset += limit
        if offset >= playlist['tracks']['total']:
            break
    
    return songs, playlist_name

def main():
    parser = argparse.ArgumentParser(description="Advanced Spotify Playlist Downloader")
    parser.add_argument("playlist_url", help="Spotify playlist URL")
    parser.add_argument("-o", "--output", default="~/Music/Spotify", help="Output directory")
    parser.add_argument("-w", "--workers", type=int, default=3, help="Number of parallel workers")
    parser.add_argument("--private", action="store_true", help="Use authenticated mode for private playlists")
    parser.add_argument("--skip-existing", action="store_true", default=True, help="Skip existing files")
    args = parser.parse_args()
    
    output_dir = Path(args.output).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)
    
    sp = get_spotify_client(not args.private)
    
    logger.info("Fetching playlist...")
    songs, playlist_name = get_songs(args.playlist_url, sp)
    
    playlist_dir = output_dir / playlist_name
    playlist_dir.mkdir(exist_ok=True)
    
    logger.info(f"Found {len(songs)} tracks. Downloading to: {playlist_dir}")
    
    with tempfile.TemporaryDirectory() as temp_base:
        temp_dir = Path(temp_base)
        
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {executor.submit(process_song, song, playlist_dir, temp_dir): song for song in songs}
            
            for future in tqdm(as_completed(futures), total=len(songs), desc="Downloading"):
                song = futures[future]
                try:
                    future.result()
                except Exception as e:
                    logger.error(f"Failed {song['track_name']}: {e}")
    
    logger.info("Download complete!")

if __name__ == "__main__":
    main()