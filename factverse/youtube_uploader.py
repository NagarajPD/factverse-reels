"""YouTube Shorts uploader using YouTube Data API v3 + OAuth2 refresh token."""

import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


def upload_to_youtube_shorts(
    mp4_path: str,
    title: str,
    description: str,
    privacy_status: str = "public",
) -> str:
    """Upload an MP4 as a YouTube Short and return the video ID."""
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    youtube = build("youtube", "v3", credentials=creds)

    short_title = title if "#Shorts" in title else f"{title[:90]} #Shorts"
    body = {
        "snippet": {
            "title": short_title,
            "description": f"{description}\n\n#Shorts #Factverse #ScienceFacts",
            "categoryId": "27",  # Education
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(mp4_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    return response["id"]
