"""
youtube_uploader.py - Upload a video to YouTube Shorts via the Data API v3.

Uses OAuth2 with a client_secrets.json file. On first use the browser opens
for consent; subsequent runs reuse the saved token.json.
"""

import os
import logging
from typing import Dict, List

logger = logging.getLogger("ShortsUploader.youtube")

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
API_SERVICE_NAME = "youtube"
API_VERSION = "v3"
TOKEN_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "token.json"
)


def _get_authenticated_service(client_secrets_path: str):
    """Build an authenticated YouTube API service object."""
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        logger.debug("Loaded existing YouTube token")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            logger.info("Refreshing expired YouTube token")
            creds.refresh(Request())
        else:
            if not os.path.exists(client_secrets_path):
                raise FileNotFoundError(
                    f"client_secrets.json not found at: {client_secrets_path}"
                )
            logger.info("Starting OAuth flow for YouTube")
            flow = InstalledAppFlow.from_client_secrets_file(
                client_secrets_path, SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
        logger.info("YouTube token saved to %s", TOKEN_FILE)

    return build(API_SERVICE_NAME, API_VERSION, credentials=creds)


def upload_to_youtube(
    video_path: str,
    title: str,
    description: str,
    tags: List[str],
    credentials: dict,
) -> Dict:
    """Upload *video_path* as a YouTube Short.

    Returns a structured result dict.
    """
    from googleapiclient.http import MediaFileUpload

    platform = "YouTube Shorts"
    client_secrets = credentials.get("youtube_client_secrets", "")

    if not client_secrets:
        return {
            "platform": platform,
            "status": "failed",
            "message": "YouTube client_secrets.json path not configured",
            "url": "",
        }

    try:
        youtube = _get_authenticated_service(client_secrets)

        # Ensure #Shorts tag is in the title
        upload_title = title if "#Shorts" in title else f"{title} #Shorts"

        body = {
            "snippet": {
                "title": upload_title,
                "description": description,
                "tags": tags,
                "categoryId": "22",  # People & Blogs
            },
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False,
            },
        }

        media = MediaFileUpload(
            video_path, chunksize=10 * 1024 * 1024, resumable=True
        )

        logger.info("Initiating YouTube upload for '%s'", upload_title)
        request = youtube.videos().insert(
            part="snippet,status", body=body, media_body=media
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                logger.debug("YouTube upload progress: %d%%", int(status.progress() * 100))

        video_id = response.get("id", "")
        video_url = f"https://www.youtube.com/shorts/{video_id}"
        logger.info("YouTube upload complete: %s", video_url)

        return {
            "platform": platform,
            "status": "success",
            "message": "Uploaded successfully",
            "url": video_url,
        }

    except Exception as exc:
        logger.exception("YouTube upload failed")
        return {
            "platform": platform,
            "status": "failed",
            "message": str(exc),
            "url": "",
        }
