"""
facebook_uploader.py - Upload a video to Facebook Reels via the Graph API.

Uses a Page Access Token and Page ID.
"""

import logging
from typing import Dict, List

import requests

logger = logging.getLogger("ShortsUploader.facebook")

GRAPH_API_VERSION = "v18.0"
GRAPH_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


def upload_to_facebook(
    video_path: str,
    title: str,
    description: str,
    tags: List[str],
    credentials: dict,
) -> Dict:
    """Upload *video_path* as a Facebook Reel.

    Returns a structured result dict.
    """
    platform = "Facebook Reels"
    access_token = credentials.get("facebook_access_token", "")
    page_id = credentials.get("facebook_page_id", "")

    if not access_token or not page_id:
        return {
            "platform": platform,
            "status": "failed",
            "message": "Facebook credentials not configured (token or page ID missing)",
            "url": "",
        }

    try:
        url = f"{GRAPH_BASE}/{page_id}/videos"

        hashtag_str = " ".join(f"#{t.strip()}" for t in tags if t.strip())
        full_description = f"{description}\n\n{hashtag_str}".strip()

        with open(video_path, "rb") as video_file:
            files = {"source": (video_path.split("/")[-1].split("\\")[-1], video_file, "video/mp4")}
            data = {
                "access_token": access_token,
                "title": title,
                "description": full_description,
                "video_state": "PUBLISHED",
            }

            logger.info("Uploading to Facebook Reels (page %s)", page_id)
            response = requests.post(url, data=data, files=files, timeout=300)

        response.raise_for_status()
        result_json = response.json()
        video_id = result_json.get("id", "")
        post_url = f"https://www.facebook.com/{page_id}/videos/{video_id}" if video_id else ""

        logger.info("Facebook upload complete: %s", post_url)
        return {
            "platform": platform,
            "status": "success",
            "message": "Uploaded successfully",
            "url": post_url,
        }

    except requests.exceptions.HTTPError as exc:
        error_detail = ""
        try:
            error_detail = exc.response.json().get("error", {}).get("message", str(exc))
        except Exception:
            error_detail = str(exc)
        logger.exception("Facebook upload failed")
        return {
            "platform": platform,
            "status": "failed",
            "message": f"HTTP error: {error_detail}",
            "url": "",
        }
    except Exception as exc:
        logger.exception("Facebook upload failed")
        return {
            "platform": platform,
            "status": "failed",
            "message": str(exc),
            "url": "",
        }
