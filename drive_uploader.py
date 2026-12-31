#!/usr/bin/env python3
"""
Google Drive Uploader for hosting videos for Instagram/Facebook.
Uses Composio's Google Drive integration or direct API.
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

SCOPES = ['https://www.googleapis.com/auth/drive.file']

CREDENTIALS_FILE = Path(__file__).parent / 'google_drive_credentials.json'
TOKEN_FILE = Path(__file__).parent / 'google_drive_token.pickle'

def get_drive_service():
    """Get authenticated Google Drive service."""
    creds = None
    
    if TOKEN_FILE.exists():
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_FILE.exists():
                # Try to use YouTube credentials if they exist (same Google account)
                yt_creds = Path(__file__).parent / 'youtube_credentials.json'
                if yt_creds.exists():
                    import shutil
                    shutil.copy(yt_creds, CREDENTIALS_FILE)
                else:
                    raise FileNotFoundError(
                        f"Google Drive credentials not found at {CREDENTIALS_FILE}. "
                        "Create OAuth 2.0 client in Google Cloud Console "
                        "and save as google_drive_credentials.json"
                    )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
    
    return build('drive', 'v3', credentials=creds)

def upload_video_to_drive(video_file, title=None):
    """
    Upload video to Google Drive and return shareable link.
    
    Returns:
        Dict with file_id, web_view_link, web_content_link
    """
    drive = get_drive_service()
    
    file_metadata = {
        'name': title or Path(video_file).name,
        'mimeType': 'video/mp4'
    }
    
    media = MediaFileUpload(
        str(video_file),
        mimetype='video/mp4',
        resumable=True,
        chunksize=1024*1024*10  # 10MB chunks
    )
    
    print(f"Uploading to Google Drive: {Path(video_file).name}...")
    
    file = drive.files().create(
        body=file_metadata,
        media_body=media,
        fields='id,webViewLink,webContentLink'
    ).execute()
    
    # Make file publicly accessible (anyone with link can view)
    drive.permissions().create(
        fileId=file.get('id'),
        body={'type': 'anyone', 'role': 'reader'}
    ).execute()
    
    # Get direct download link for Instagram/Facebook
    file_id = file.get('id')
    direct_link = f"https://drive.google.com/uc?export=download&id={file_id}"
    view_link = f"https://drive.google.com/file/d/{file_id}/view"
    
    print(f"✅ Uploaded to Google Drive!")
    print(f"   View: {view_link}")
    print(f"   Direct: {direct_link}")
    
    return {
        'file_id': file_id,
        'web_view_link': view_link,
        'web_content_link': direct_link,
        'direct_download': direct_link
    }

def upload_thumbnail_to_drive(thumb_file):
    """Upload thumbnail to Google Drive."""
    drive = get_drive_service()
    
    file_metadata = {
        'name': Path(thumb_file).name,
        'mimeType': 'image/png'
    }
    
    media = MediaFileUpload(str(thumb_file), mimetype='image/png')
    
    file = drive.files().create(
        body=file_metadata,
        media_body=media,
        fields='id,webViewLink'
    ).execute()
    
    drive.permissions().create(
        fileId=file.get('id'),
        body={'type': 'anyone', 'role': 'reader'}
    ).execute()
    
    return f"https://drive.google.com/uc?export=view&id={file.get('id')}"

if __name__ == '__main__':
    # Test
    try:
        service = get_drive_service()
        print("[OK] Google Drive authentication successful!")
    except Exception as e:
        print(f"[FAIL] Error: {e}")