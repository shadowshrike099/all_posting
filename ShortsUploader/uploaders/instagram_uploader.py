"""
instagram_uploader.py - Upload a video to Instagram Reels via the Graph API.

Two-step process:
  1. Create a media container (upload video URL).
  2. Publish the container.

NOTE: The Instagram Graph API requires the video to be hosted at a public URL.
For local files you must first upload to a publicly accessible host, or use
the Facebook-side upload endpoints.  This module handles both approaches.
"""

import time
import logging
from typing import Dict, List

import requests

logger = logging.getLogger("ShortsUploader.instagram")

GRAPH_API_VERSION = "v18.0"
GRAPH_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


def upload_to_instagram(
    video_path: str,
    title: str,
    description: str,
    tags: List[str],
    credentials: dict,
) -> Dict:
    """Upload *video_path* as an Instagram Reel.

    Returns a structured result dict.
    """
    platform = "Instagram Reels"
    access_token = credentials.get("facebook_access_token", "")
    ig_user_id = credentials.get("instagram_account_id", "")

    if not access_token or not ig_user_id:
        return {
            "platform": platform,
            "status": "failed",
            "message": "Instagram credentials not configured (token or account ID missing)",
            "url": "",
        }

    try:
        hashtag_str = " ".join(f"#{t.strip()}" for t in tags if t.strip())
        caption = f"{title}\n\n{description}\n\n{hashtag_str}".strip()

        # --- Step 1: Upload video to Facebook and get a hosted URL ---
        logger.info("Step 1 — uploading video to Facebook for hosting")
        fb_upload_url = f"{GRAPH_BASE}/{ig_user_id}/media"

        # For the IG Content Publishing API the video must be at a public URL.
        # We first upload via the resumable upload flow to get a URI.
        # Fallback: use the local-file approach via the ads video endpoint.
        video_url = _upload_video_for_hosting(video_path, access_token, ig_user_id)

        if video_url:
            # Use the public URL approach
            container_data = {
                "media_type": "REELS",
                "video_url": video_url,
                "caption": caption,
                "access_token": access_token,
            }
        else:
            return {
                "platform": platform,
                "status": "failed",
                "message": (
                    "Could not obtain a hosted video URL. "
                    "The Instagram API requires a publicly accessible video URL. "
                    "Please host the video and try again."
                ),
                "url": "",
            }

        logger.info("Step 1 — creating media container")
        resp = requests.post(fb_upload_url, data=container_data, timeout=120)
        resp.raise_for_status()
        container_id = resp.json().get("id")

        if not container_id:
            return {
                "platform": platform,
                "status": "failed",
                "message": "Failed to create Instagram media container",
                "url": "",
            }

        # --- Step 1b: Wait for container to be ready ---
        logger.info("Waiting for media container %s to finish processing", container_id)
        _wait_for_container(container_id, access_token)

        # --- Step 2: Publish ---
        logger.info("Step 2 — publishing media container %s", container_id)
        publish_url = f"{GRAPH_BASE}/{ig_user_id}/media_publish"
        pub_resp = requests.post(
            publish_url,
            data={"creation_id": container_id, "access_token": access_token},
            timeout=120,
        )
        pub_resp.raise_for_status()
        media_id = pub_resp.json().get("id", "")

        post_url = f"https://www.instagram.com/reel/{media_id}/" if media_id else ""
        logger.info("Instagram upload complete: %s", post_url)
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
        logger.exception("Instagram upload failed")
        return {
            "platform": platform,
            "status": "failed",
            "message": f"HTTP error: {error_detail}",
            "url": "",
        }
    except Exception as exc:
        logger.exception("Instagram upload failed")
        return {
            "platform": platform,
            "status": "failed",
            "message": str(exc),
            "url": "",
        }


def _upload_video_for_hosting(
    video_path: str, access_token: str, ig_user_id: str
) -> str:
    """Attempt to upload the local video so it gets a public URL.

    This uses the Facebook Ads-Video endpoint to upload and then returns
    the source URL.  Returns empty string on failure.
    """
    try:
        upload_url = f"{GRAPH_BASE}/{ig_user_id}/videos"
        with open(video_path, "rb") as f:
            files = {"source": f}
            data = {"access_token": access_token}
            resp = requests.post(upload_url, data=data, files=files, timeout=300)

        if resp.ok:
            video_id = resp.json().get("id", "")
            if video_id:
                detail = requests.get(
                    f"{GRAPH_BASE}/{video_id}",
                    params={"fields": "source", "access_token": access_token},
                    timeout=30,
                )
                if detail.ok:
                    return detail.json().get("source", "")
    except Exception as exc:
        logger.warning("Video hosting upload failed: %s", exc)
    return ""


def _wait_for_container(container_id: str, access_token: str, max_wait: int = 120):
    """Poll the container status until it is FINISHED or times out."""
    url = f"{GRAPH_BASE}/{container_id}"
    params = {"fields": "status_code", "access_token": access_token}
    waited = 0
    interval = 5
    while waited < max_wait:
        resp = requests.get(url, params=params, timeout=30)
        if resp.ok:
            status = resp.json().get("status_code", "")
            logger.debug("Container %s status: %s", container_id, status)
            if status == "FINISHED":
                return
            if status == "ERROR":
                raise RuntimeError(
                    f"Instagram container {container_id} entered ERROR state"
                )
        time.sleep(interval)
        waited += interval
    raise TimeoutError(
        f"Instagram container {container_id} did not finish within {max_wait}s"
    )
