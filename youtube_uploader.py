#!/usr/bin/env python3
"""
Direct YouTube Data API v3 Uploader
More reliable than Composio for video uploads.
Requires: Google Cloud project with YouTube Data API v3 enabled,
OAuth 2.0 credentials (client_id, client_secret) for a desktop app.
"""
import os
import json
import pickle
from pathlib import Path
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

SCOPES = ['https://www.googleapis.com/auth/youtube.upload',
          'https://www.googleapis.com/auth/youtube',
          'https://www.googleapis.com/auth/youtube.force-ssl']

CREDENTIALS_FILE = Path(__file__).parent / 'youtube_credentials.json'
TOKEN_FILE = Path(__file__).parent / 'youtube_token.pickle'

def get_authenticated_service():
    """Get authenticated YouTube service using OAuth 2.0."""
    creds = None
    
    # Load existing token
    if TOKEN_FILE.exists():
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
    
    # Refresh or get new credentials
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    f"OAuth credentials not found at {CREDENTIALS_FILE}. "
                    "Create a desktop app OAuth 2.0 client in Google Cloud Console "
                    "and save as youtube_credentials.json"
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save token for next run
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
    
    return build('youtube', 'v3', credentials=creds)

def upload_captions(youtube, video_id, captions_file, language='en', name='English'):
    """Upload an SRT captions track for a video."""
    body = {
        'snippet': {
            'videoId': video_id,
            'language': language,
            'name': name,
            'isDraft': False,
        }
    }
    media = MediaFileUpload(
        str(captions_file), mimetype='application/octet-stream', resumable=False
    )
    response = youtube.captions().insert(
        part='snippet', body=body, media_body=media
    ).execute()
    return response.get('id')


def build_video_body(metadata):
    """Build the videos.insert body; publishAt schedules a private upload to go public."""
    body = {
        'snippet': {
            'title': metadata.get('title', 'Untitled'),
            'description': metadata.get('description', ''),
            'tags': metadata.get('tags', []),
            'categoryId': metadata.get('categoryId', '28')
        },
        'status': {
            'privacyStatus': metadata.get('privacyStatus', 'private'),
            'selfDeclaredMadeForKids': False
        }
    }
    if metadata.get('publishAt'):
        # YouTube scheduled publishing requires privacyStatus=private + publishAt.
        body['status']['privacyStatus'] = 'private'
        body['status']['publishAt'] = metadata['publishAt']
    return body


def upload_video(video_file, metadata, thumbnail_file=None, captions_file=None):
    """
    Upload video to YouTube using Data API v3.
    
    Args:
        video_file: Path to video file (MP4)
        metadata: Dict with title, description, tags, categoryId, privacyStatus
        thumbnail_file: Optional path to thumbnail image
        captions_file: Optional path to SRT captions file
    
    Returns:
        Dict with video_id, status, url, captions_uploaded
    """
    youtube = get_authenticated_service()
    
    body = build_video_body(metadata)
    
    # Upload video
    print(f"Uploading video: {metadata.get('title', 'Untitled')[:60]}...")
    
    media = MediaFileUpload(
        str(video_file),
        chunksize=1024*1024*5,  # 5MB chunks
        resumable=True,
        mimetype='video/mp4'
    )
    
    request = youtube.videos().insert(
        part=','.join(body.keys()),
        body=body,
        media_body=media
    )
    
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  Uploaded {int(status.progress() * 100)}%")
    
    video_id = response.get('id')
    print(f"✅ Video uploaded! ID: {video_id}")
    print(f"   URL: https://www.youtube.com/watch?v={video_id}")
    if metadata.get('publishAt'):
        print(f"   Scheduled to publish at: {metadata['publishAt']}")
    
    # Upload thumbnail if provided
    if thumbnail_file and Path(thumbnail_file).exists():
        try:
            print(f"Uploading thumbnail...")
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_file), mimetype='image/png')
            ).execute()
            print("✅ Thumbnail uploaded!")
        except HttpError as e:
            print(f"⚠️ Thumbnail upload failed: {e}")
    
    captions_uploaded = False
    if captions_file and Path(captions_file).exists():
        try:
            print("Uploading captions...")
            upload_captions(youtube, video_id, captions_file)
            captions_uploaded = True
            print("✅ Captions uploaded!")
        except Exception as e:
            print(f"⚠️ Captions upload failed: {e}")
    
    return {
        'video_id': video_id,
        'url': f'https://www.youtube.com/watch?v={video_id}',
        'status': 'scheduled' if metadata.get('publishAt') else 'uploaded',
        'publish_at': metadata.get('publishAt'),
        'captions_uploaded': captions_uploaded,
    }

def list_my_videos(max_results=10):
    """List recently uploaded videos."""
    youtube = get_authenticated_service()
    request = youtube.search().list(
        part='snippet',
        forMine=True,
        type='video',
        order='date',
        maxResults=max_results
    )
    response = request.execute()
    return response.get('items', [])

if __name__ == '__main__':
    # Test authentication
    try:
        service = get_authenticated_service()
        print("[OK] Authentication successful!")
        videos = list_my_videos(5)
        print(f"Recent videos: {len(videos)}")
        for v in videos:
            print(f"  - {v['snippet']['title']} ({v['id']['videoId']})")
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        print("\nTo set up:")
        print("1. Go to Google Cloud Console")
        print("2. Enable YouTube Data API v3")
        print("3. Create OAuth 2.0 Client ID (Desktop app)")
        print("4. Download JSON and save as youtube_credentials.json")